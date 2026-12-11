# Stack guide: files (CSV, Parquet, Excel) through a local DuckDB copy

Method first, tooling second. This guide holds the file-route detail the skills do not carry: how the `connect` section imports a file once into a local DuckDB copy (D40), what the copy records, when it is reimported, and how every later probe runs locked over the copy. Host-specific commands live in the host guide. Every command below was run on the official DuckDB CLI 2.0.0 (2026-11-10).

## Why a copy

With `-safe` the DuckDB CLI cannot read an external file, and `allowed_paths` cannot be set in safe mode (F24). So a file is imported once, without `-safe`, into `.datastack/local/<name>.duckdb`, and every probe opens that copy with the locked recipe `duckdb -safe -readonly -no-init -csv .datastack/local/<name>.duckdb` (D29, D37). The import is a write under `.datastack/local/`, so the host asks once per import (rule `Bash(duckdb -no-init *)`, A3) and zero times per probe (allow on the exact locked recipe, D30 item 1).

## Requirements

- The official DuckDB CLI at or above `recipes.duckdb_locked.min_cli_version` in `src/gates/cases.yaml` (1.5.6; 2.0.0 verified). Install: `curl https://install.duckdb.org | bash` or `brew install duckdb`. Below the minimum, or with the PyPI `duckdb-cli` wrapper (a Python script named `duckdb` on PATH, which breaks `-safe`, F23), the route is `none`: the `connect` section shows the install line and stops.
- Version without `awk` and without a database: `duckdb --version 2>/dev/null | cut -d' ' -f1` prints `v2.0.0`.
- `.datastack/local/` exists before the import (the `connect` section copies the fragment there first).
- Excel needs the `excel` extension, installed during the import step with its own `NEEDS_APPROVAL` (D23); never inside `-safe`.

## The path

The file is named by the person; the agent never opens it with its own tools. Use the absolute path (`read_blob` records the path exactly as given, and the registry must not depend on the working directory). A path containing a single quote, a double quote, `$`, a backslash, a backtick or a newline is refused: four of them break the shell or the SQL, two break conditionally, and a newline defeats the host's command-text rules. The person renames or copies the file first.

## Import: one command, one approval

One `duckdb -no-init .datastack/local/<name>.duckdb -c "<sql>"` command does everything (D40: one approval per import); `<ABS_PATH>` is the absolute path. In this order, inside one transaction:

1. The encoding comes from the file's bytes, never from a trial read: a CSV parse error in DuckDB 2.0 prints the offending line of the file raw (`Original Line: ...`), in normal and in agent mode alike, while `try(decode(content))` reads the bytes and echoes nothing. `NULL` means `latin-1`, otherwise `utf-8`.
2. The dialect comes from `sniff_csv` with that encoding; it reports a missing quote or escape as the literal text `(empty)`, which the `CASE` turns into the empty string `read_csv` expects.
3. `_ds_sources` and `data` are created inside `BEGIN; ... COMMIT;`: a failure anywhere (a file that is neither UTF-8 nor Latin-1, a dialect the reader rejects) rolls both back, so the previous copy and its `sha256` stay as they were and no `_ds_sources` row ever points at data that was not imported (verified: without the transaction, `_ds_sources` kept the new hash after `data` failed).
4. After the commit, `ATTACH`/`DETACH` create the empty `.datastack/local/calc.duckdb` for derived numbers (D24, D40) in the same approval.

```sql
BEGIN;
SET VARIABLE src = '<ABS_PATH>';
SET VARIABLE enc = (SELECT CASE WHEN try(decode(content)) IS NULL THEN 'latin-1' ELSE 'utf-8' END FROM read_blob(getvariable('src')));
CREATE TEMP TABLE _sniff AS SELECT * FROM sniff_csv(getvariable('src'), encoding=getvariable('enc'));
SET VARIABLE d = (SELECT Delimiter FROM _sniff);
SET VARIABLE q = (SELECT CASE WHEN Quote = '(empty)' THEN '' ELSE Quote END FROM _sniff);
SET VARIABLE e = (SELECT CASE WHEN Escape = '(empty)' THEN '' ELSE Escape END FROM _sniff);
SET VARIABLE h = (SELECT HasHeader FROM _sniff);
SET VARIABLE s = (SELECT SkipRows FROM _sniff);
CREATE OR REPLACE TABLE _ds_sources AS
  SELECT filename AS source_path, size AS size_bytes, epoch_ns(last_modified) AS mtime_ns, sha256(content) AS sha256,
         now()::TIMESTAMP AS imported_at,
         json_object('delim', getvariable('d'), 'quote', getvariable('q'), 'escape', getvariable('e'), 'header', getvariable('h'), 'skip', getvariable('s'), 'encoding', getvariable('enc')) AS dialect_json
  FROM read_blob(getvariable('src'));
CREATE OR REPLACE TABLE data AS
  SELECT * FROM read_csv(getvariable('src'), all_varchar=true, delim=getvariable('d'), quote=getvariable('q'), escape=getvariable('e'), header=getvariable('h'), skip=getvariable('s'), encoding=getvariable('enc'));
COMMIT;
ATTACH '.datastack/local/calc.duckdb' AS calc; DETACH calc;
```

`all_varchar=true` keeps every column as text so no cast happens before the `format` probe (D23). `sha256(content)` equals `shasum -a 256` of the file; `size` and `epoch_ns(last_modified)` equal the file's `stat`, computed by DuckDB so the command is the same on macOS and Linux. Parquet: `read_parquet(getvariable('src'))` with no options in place of the `read_csv` line, no `_sniff` and no `enc`. Excel: `INSTALL excel; LOAD excel;` before `BEGIN;` and `read_xlsx(getvariable('src'), all_varchar=true)` in place of `read_csv`; the `INSTALL` downloads the extension from DuckDB's repository, which is why it is listed in the batch with its own `NEEDS_APPROVAL` (D40).

## The `format` probe, over the copy

Before any sum, the `format` probe (eyes §1) runs with the locked recipe over the copy: decimal and thousands separators, date order, empty strings. `1.234` can be one thousand two hundred thirty-four or one point two three four; `09/11/2026` parses as both `%d/%m/%Y` and `%m/%d/%Y` when no day exceeds 12. Ambiguous means `NEEDS_CONTEXT` with the exact question; the answer goes to the `format` field of the connection registry and to the case. A quote that opens a field and never closes does not error: the sniffer picks "no quote" and keeps the text, so the probe also checks the first and last characters of text columns.

## Validity and reimport (D25, D40)

`_ds_sources.sha256` is the data marker of every evidence over this route (`_src_sha256` in the sentinel). To check whether the file changed without a database write: `shasum -a 256 <ABS_PATH>` (macOS and Linux) against `_ds_sources.sha256`; different = the file changed, the `connect` section reimports (one approval), and every evidence with the old hash has expired. Size alone (`wc -c < <ABS_PATH>`) is a cheaper first check; equal size does not prove equality.

## Derived numbers (D24, D40)

A number computed between two evidences runs with the locked recipe over the copy, or over the empty `.datastack/local/calc.duckdb` the import created, and is recorded as `kind: derived` with its inputs.

## What the person sees

- One host prompt per import or reimport; zero per probe (`locked` over the copy; the allow covers only the exact recipe and the `.datastack/local/` path).
- The copy and `calc.duckdb` live in `.datastack/local/`, out of git. Deleting `.datastack/local/` forgets the copies; the source file is never touched.
