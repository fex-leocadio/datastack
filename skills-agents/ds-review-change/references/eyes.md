<!-- datastack eyes e228ec0f2a55 -->
# The eyes: evidence protocol shared by every dataStack skill

Read this once per session, before the first probe. The id on the first line is the content hash; a skill that finds a read headed by this id in its context does not read it again. The short rules that can never be missing are inline in every skill (the core); this file holds the detail.

## 1. Probe catalog

The questions a senior asks before deciding, independent of stack.

| Probe | Question |
|---|---|
| `schema` | Which objects and columns really exist, in which dialect? No invented column. |
| `volume` | How many rows per day or partition in the window? Is a day missing? |
| `grain-key` | Is the key assumed unique really unique? Duplicate rate and pattern (resend, time of day)? |
| `fanout` | Does the join multiply rows? Real cardinality on each side? |
| `nulls-orphans` | Null keys? Foreign keys without a parent? |
| `freshness` | When did the last data arrive? Late-arriving rows? |
| `distribution-time` | Timezone shift, unit (cents vs units), outliers? |
| `reconciliation` | Does the number match a value computed by another path (a ledger, the ticket's own number)? |
| `format` | File routes only, before any sum: delimiter, quote, encoding, decimal and thousands separators, date format (D23). Ambiguous = `NEEDS_CONTEXT`. |

Aggregates over the full window answer counting, uniqueness, missing partition, orphans and reconciliation. A sample is only for looking at rows. A "nothing material" never rests on sample evidence.

## 2. Probe template with the sentinel (D19, D37)

Every probe returns its own proof of completeness. The detection reads a number; it never counts lines.

```sql
WITH _w AS (
  SELECT count(*) AS _n_window FROM <object> WHERE <window>
),
_r AS (
  <probe body over <object> WHERE <window>>
)
SELECT _w._n_window, count(*) OVER () AS _n_rows, _r.*
FROM _w LEFT JOIN _r ON TRUE
LIMIT 50
```

- One row with `_n_window = 0`: empty window, `NEEDS_EVIDENCE`.
- `_n_window > 0` and null probe columns: the filter matched nothing; say so with the id.
- `_n_rows > 50`: partial result, recorded as `coverage: sample:<fraction>`, never the basis of "nothing material".
- Postgres routes add two sentinel columns to every probe: `current_user AS _role, current_setting('transaction_read_only') AS _ro`. `_role` other than the registered role (`mode.role` of the connection registry), or `_ro` not `on`, is `NEEDS_EVIDENCE` (D62; checked after the statement ran). This is how every run reconfirms the mode (D25); `postgres_verify` itself runs only inside the `connect` section.
- No row at all: route failure, `NEEDS_EVIDENCE`.
- `count(*) OVER ()` runs before `LIMIT`; gate 2 estimates with that in mind.
- File routes carry `_src_sha256` from `_ds_sources` as the data marker (D40).

## 3. Gate 1 in detail: what the call does

The core carries the allowlist and the eight categories. Here is how to apply them.

- Compare the route recipe by text with the one registered in `.datastack/local/connections.md`. Anything before the single statement that is not the exact recipe is a write.
- One statement means one. A second statement, a `SET`, a dot command (`.open`, `.shell`, `.read`, `.output`, `.import`), a psql meta-command (`\!`, `\copy`, `\o |`, `\i`), the DuckDB flags `-f FILE`, `-cmd`, `-init`, `-unsigned`, `-unredacted`, `-serve`, `-connect`, `-ui` (with one or two dashes) and `COPY ... TO PROGRAM` never pass.
- `EXPLAIN` passes; `EXPLAIN ANALYZE` and any EXPLAIN form that executes do not.
- Subcommands of a stack CLI that execute SQL (`dbt show`, `bq query` without `--dry_run`, `psql -c`, `duckdb -c`) are judged on the SQL they run. Subcommands that only read metadata without the warehouse (`dbt ls`, `dbt parse`, `bq show`, `bq ls`, `bq query --dry_run`, MCP list and describe tools) pass. `dbt compile` and `dbt debug` connect and pass the gates; with `on-run-start` or `on-run-end` hooks in the project they are `NEEDS_APPROVAL`.
- Everything outside the allowlist (`dbt run/build/seed/snapshot`, `supabase db push`, `databricks jobs run-now`, `bq rm/load`, `apply_migration`, any MCP tool that writes) is `NEEDS_APPROVAL`.
- In doubt, it is a write.

## 4. Gate 2: what it costs

Measure in the unit the engine offers, before running:

| Engine | Estimate | Default limit [estimated] |
|---|---|---|
| BigQuery | bytes, dry run | 10 GB per query |
| Postgres, DuckDB | sum of estimated rows on the scan nodes of `EXPLAIN` (never the root node: `count(*)` shows 1 at the root and 50 million at the scan) | 10 million rows |
| Snowflake | `bytesAssigned`, `partitionsAssigned` from `EXPLAIN` | window filter required; above 10 GB, `NEEDS_APPROVAL` |
| Databricks | `EXPLAIN COST` when statistics exist | window filter required; without statistics, "no estimate" |
| Lab, local DuckDB | none | none |

Rules: a probe over a partitioned or large table carries a window or partition filter and explicit columns; `LIMIT` is not a cost guard (gate 3); without an estimate, an unfiltered scan is `NEEDS_APPROVAL`; above the connection limit, `NEEDS_APPROVAL`; a route with `timeout=none` uses a smaller limit. The query profile exists only after running and is recorded as a post-execution measure, never as the estimate.

## 5. Gate 3: what it returns

- Aggregate before rows. `LIMIT` and `TABLESAMPLE` only to inspect rows, at most 50 per probe.
- A sensitive column (by name, type and pattern: email, phone, document ids, names, addresses, IPs, tokens, secrets; plus columns the person marked in the connection registry) never leaves raw. Mask inside the query: count, nulls, length, range, distinct count. No hash (a short value is reversible by brute force and goes to the provider).
- Probes return the real count (D50). Disclosure protection lives in `findings.md`: business numbers in relative terms, absolutes only with authorization.
- Aggregates are not anonymization: `MIN`, `MAX`, top-N and small groups can show real values. Say so when they do.

## 6. Route recipes (D20, D29, D37, D40)

The recipe is the part of the command that gives safety. It is fixed per route, chosen and smoke-tested by the `connect` section, stored as text in `.datastack/local/connections.md`, and compared by text at every probe. Only the statement varies.

| Route | Recipe | Label | Timeout |
|---|---|---|---|
| DuckDB, local copy or lab | `duckdb -safe -readonly -no-init -csv .datastack/local/<db>.duckdb` then one statement | `locked` (the lock is in the flags and cannot be undone in the session; the engine guarantees it only on the minimum CLI version; not an OS sandbox) | `none`, declared |
| Postgres, direct | `PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=<n>s' psql service=<registered> -X -q -v ON_ERROR_STOP=1 --csv -c '<statement>'` | `guard` (the same session can undo it; catches accidental writes, not a statement written to escape) | `<n>` fixed by the `connect` section |
| Postgres, pooler | `psql service=<registered> -X -q -v ON_ERROR_STOP=1 --csv -c "BEGIN READ ONLY; SET LOCAL statement_timeout='<n>s'; SHOW transaction_read_only; <statement>; COMMIT;"` | `guard` | `<n>` inside the recipe text; the mode (`verified-read-only` or not) comes from recipe `postgres_verify` (D62) |
| MCP tool | the registered server's SQL tool, one statement; on a Postgres server every probe goes as `SET TRANSACTION READ ONLY;` and then the statement, in one call, so `_ro` is `on` here too (D93; `postgres_verify` runs without it; a server that refuses the two statements fails closed, `NEEDS_EVIDENCE`) | `none`; the mode (`verified-read-only` or not) comes from recipe `postgres_verify` run through the tool (D62); the `ask` rule `mcp__<server>__*` on every tool of the server stays in every mode (D65, D68) | read from the tool, else `none` with a smaller gate 2 limit |
| Databricks, CLI | `databricks experimental aitools tools query --profile <registered> --warehouse <registered> --output csv <<'DS_SQL'`, one statement on the next lines, then `DS_SQL` (`references/stacks/databricks.md`) | `none`; the mode is `unverified` unless the login passed the read-only proof of that guide; the `ask` rule on every command of the CLI stays in every mode. An MCP server on Databricks never gets the Postgres prefix | `none` |
| File (CSV, Parquet, Excel) | imported once by the `connect` section with `duckdb -no-init` into `.datastack/local/<name>.duckdb` (`all_varchar`, explicit dialect and encoding, sha256 in `_ds_sources`); every probe runs the DuckDB locked recipe over the copy | `locked` over the copy | `none` |

- The DuckDB CLI below the minimum version (see `cases.yaml`, `recipes.duckdb_locked.min_cli_version`) or the PyPI `duckdb-cli` wrapper (breaks `-safe`) makes the route `none`; the `connect` section says how to install the official binary.
- PgBouncer with `ignore_startup_parameters=options` makes the direct recipe `none`; use the pooler recipe.
- A derived number between evidences runs with the locked recipe over the local copy or over an empty `.datastack/local/calc.duckdb`, and is recorded as `kind: derived` with its inputs (D24, D40).
- Changing the file of a file route: `stat` differs from `_ds_sources`, so the `connect` section reimports (one approval). Evidence whose `_src_sha256` differs from the current one has expired.

## 7. Evidence record (D18)

One line per execution in `.datastack/cases/<id>/evidence.jsonl` (`datastack.evidence/1`): `id` (`E-<YYYYMMDD>T<HHMMSS>Z-<4 hex>`), `case`, `skill`, `kind` (`probe`, `derived`, `metadata`, `revalidation`), `probe`, `question`, `route`, `connection`, `object`, `query` (sensitive literals masked; longer SQL in `probes/<probe_id>.sql`), `query_sha256`, `code_files`, `window`, `data_marker {kind, value, strength}`, `gate2 {estimate, unit, limit, decision}`, `executed_at`, `read {value, unit, source}`, `result` (aggregates only), `rows_in_window`, `coverage`, `completeness {status, detail}`, `state` (`planned`, `observed`, `incomplete`), `inputs`, `of`, `verdict`.

`query_sha256` has one definition: the sha256 of the text sent to the database in that execution, whole (on an MCP route the tool's argument, with the read-only prefix; on a `psql` or DuckDB route the value of `-c`, with the recipe's statements), as UTF-8, with the line breaks at its end left out and nothing else changed. `probes/<probe_id>.sql` holds that same text, and the hash is taken from the file without the line breaks at its end, so a final line break in the file changes nothing: `printf '%s' "$(cat <file>)" | shasum -a 256`. The hash belongs to the execution: the same statement sent with its line breaks joined is another text and another hash.

The case directory holds three committed files beside it:

- `case.md`: frontmatter `schema: datastack.case/1`, `id` (`<YYYYMMDD>-<slug>-<4 hex>`, the directory's name), `title`, `door` (the entry skill, without a slash), `journey` (`discovery`, `investigate`, `add-source`, `evolve`, `migrate`, `platform` or `dashboard`), `status` (`open` or the stop code), `rev`, `created`, `updated`, `git {head, dirty}`, `connections` (aliases only) and `scope {objects, window {from, to, tz}}`; then the sections `## Request`, `## Scope`, `## Assets`, `## Consumers`, `## Hypotheses`, `## Pending`, `## Steps` and `## Next action`, each kept even when it has nothing to say.
- `findings.md`: frontmatter `schema: datastack.case/1`, `case`, `rev`, `updated`; one `### F-<n>` heading per finding, each citing evidence ids; business numbers in relative terms (D50).
- `decisions.md`: one entry per approval asked; a case that asked for none keeps the file with its title only.

Append only, one line per entry, up to 8 KB, with `cat >> ... <<'EOF'`. The file stays out of git (`.datastack/.gitignore`, written by the `connect` section). `findings.md` is committed and cites ids. A "nothing material" lists the probes run and their ids, all with full coverage.

## 8. Validity and data markers (D25, D34)

Every evidence carries a data marker. The restore checks it with a cheap metadata query before any conclusion.

| Engine | Marker | Strength |
|---|---|---|
| Databricks | Delta version (`DESCRIBE HISTORY`) | strong |
| Snowflake, BigQuery | `last_altered` or the modification metadata | strong |
| Postgres | `pg_stat_user_tables` counters (`n_tup_ins`, `n_tup_upd`, `n_tup_del`) plus `oid` and `relfilenode`: only inserts moved and the window is unchanged, still valid; any update, delete or `TRUNCATE`, expired; counters reset, `weak` | strong, or `weak` on reset |
| Postgres without counters | `count(*)` and `max(ingested_at or updated_at)` of the window (misses in-place updates) | weak |
| Files, DuckDB | sha256 of the source in `_ds_sources` | strong |

Rules: the git comparison uses the hash of the files the evidence used, not HEAD; evidence expires when the marker changes; windows that include the last 3 days also expire after 24 hours; a weak marker always comes back as `NEEDS_EVIDENCE` with the probe rerun.

## 9. Route labels and swaps (D26, D39)

Three axes, each with an order: mode `verified-read-only` > `read-write` = `unverified`; lock `locked` > `guard` > `none`; host net `ask` (an explicit ask or deny rule matches the route's tool; valid in every permission mode) > `no-ask`. A route that fails mid-work is swapped automatically only to a route equal or better on all three axes; otherwise `NEEDS_APPROVAL` or `BLOCKED`. "Bypass detected" and "not verifiable" are global warnings of the `connect` section, not axis values. A tool that reads and writes through the same call belongs to the host-net axis and does not lower the mode.
