"""T1: the exact commands the connect section (skill ds-connect) and the file guide teach, run against the real DuckDB CLI.

The strings are asserted to be present verbatim in the generated skill or guide, then executed: a command
that changes in the text without changing here (or the reverse) fails (write-skill: code that changes a
name or flag a skill teaches updates the skill in the same change). Every .duckdb lives in a temporary
directory, never in the repo's .datastack/local/.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from tools import gen

pytestmark = pytest.mark.t1

SKILL = gen.SKILLS / "ds-connect" / "references" / "connect.md"   # the connect section carries the steps (D78)
GUIDE = gen.SKILLS / "ds-connect" / "references" / "stacks" / "files-duckdb.md"
LOCKED = ["-safe", "-readonly", "-no-init", "-csv"]
VERSION_CMD = "duckdb --version 2>/dev/null | cut -d' ' -f1"
SMOKE = "SELECT 1 AS _ok, (SELECT count(*) FROM _ds_sources) AS _sources"
ENCODING_LINE = "SET VARIABLE enc = (SELECT CASE WHEN try(decode(content)) IS NULL THEN 'latin-1' ELSE 'utf-8' END FROM read_blob(getvariable('src')));"
BR_CSV_LATIN1 = "descrição;valor;data\nCafé;1.234,50;09/11/2026\nPão;2.500,00;10/11/2026\n".encode("latin-1")


def _guide_import_sql() -> str:
    """The import SQL block of the guide, exactly as written (the first ```sql block after the import heading)."""
    guide = GUIDE.read_text(encoding="utf-8")
    section = guide.split("## Import: one command, one approval")[1]
    return re.search(r"```sql\n(.*?)```", section, re.S).group(1)


def test_the_strings_are_what_the_skill_teaches():
    skill = SKILL.read_text(encoding="utf-8")
    guide = GUIDE.read_text(encoding="utf-8")
    assert VERSION_CMD in guide and VERSION_CMD not in skill, "the skill reads versions from ./setup --status (rerun finding 1); the guide keeps the bare command"
    assert SMOKE in skill
    assert "encoding from the bytes" in skill and "in one transaction" in skill
    sql = _guide_import_sql()
    assert sql.startswith("BEGIN;\n") and "\nCOMMIT;\n" in sql, "HQ follow-up item 2: the import is one transaction"
    assert sql.index("COMMIT;") < sql.index("ATTACH"), "calc.duckdb is created after the data committed"
    for needle in ("SET VARIABLE src = '<ABS_PATH>'", ENCODING_LINE, "sniff_csv(getvariable('src'), encoding=getvariable('enc'))",
                   "CASE WHEN Quote = '(empty)' THEN '' ELSE Quote END", "sha256(content) AS sha256",
                   "read_csv(getvariable('src'), all_varchar=true", "ATTACH '.datastack/local/calc.duckdb' AS calc; DETACH calc;"):
        assert needle in sql, needle
    assert "<ENC>" not in sql, "HQ follow-up item 3: the encoding is decided inside the same command"
    assert "no half-written copy" not in guide
    assert "duckdb -safe -readonly -no-init -csv .datastack/local/<name>.duckdb" in guide


def test_version_detection_without_awk(duckdb_cli, agent_env, tmp_path):
    cmd = VERSION_CMD.replace("duckdb ", f"'{duckdb_cli}' ", 1)
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60, env=agent_env, cwd=tmp_path)
    assert r.returncode == 0 and r.stdout.strip().startswith("v"), r.stdout + r.stderr
    parts = tuple(int(x) for x in r.stdout.strip().lstrip("v").split("."))
    assert parts >= (1, 5, 6), "at or above the minimum of cases.yaml"
    assert "agent mode" not in r.stdout, "the stderr line of the DuckDB agent mode never reaches stdout"


@pytest.fixture
def project(tmp_path) -> Path:
    """A throwaway project with a Latin-1 BR CSV; .datastack/local/ is inside tmp_path."""
    (tmp_path / ".datastack/local").mkdir(parents=True)
    (tmp_path / "vendas.csv").write_bytes(BR_CSV_LATIN1)
    return tmp_path


def _duck(duckdb_cli, args, cwd, env):
    return subprocess.run([duckdb_cli, *args], capture_output=True, text=True, timeout=60, cwd=cwd, env=env)


def _import(duckdb_cli, project, env, src: Path, db: str = "vendas") -> subprocess.CompletedProcess:
    sql = _guide_import_sql().replace("<ABS_PATH>", str(src))
    return _duck(duckdb_cli, ["-no-init", f".datastack/local/{db}.duckdb", "-c", sql], project, env)


def _sources(duckdb_cli, project, env, db: str = "vendas") -> dict:
    r = _duck(duckdb_cli, [*LOCKED, f".datastack/local/{db}.duckdb", "-c", "SELECT sha256, size_bytes, dialect_json FROM _ds_sources"], project, env)
    assert r.returncode == 0, r.stderr
    return next(iter(csv.DictReader(io.StringIO(r.stdout))))


def test_one_command_import_decides_the_encoding_then_smoke(project, duckdb_cli, agent_env):
    src = project / "vendas.csv"
    r = _import(duckdb_cli, project, agent_env, src)
    assert r.returncode == 0, r.stderr
    assert (project / ".datastack/local/calc.duckdb").is_file(), "the same approval creates the empty calc database"

    row = _sources(duckdb_cli, project, agent_env)
    assert row["sha256"] == hashlib.sha256(src.read_bytes()).hexdigest()
    assert int(row["size_bytes"]) == src.stat().st_size
    d = json.loads(row["dialect_json"])
    assert d["encoding"] == "latin-1" and d["delim"] == ";" and d["header"] is True and d["quote"] == "", d

    # A UTF-8 twin is detected as utf-8 by the same command.
    utf8 = project / "vendas-utf8.csv"
    utf8.write_bytes(BR_CSV_LATIN1.decode("latin-1").encode("utf-8"))
    r = _import(duckdb_cli, project, agent_env, utf8, db="utf8")
    assert r.returncode == 0, r.stderr
    assert json.loads(_sources(duckdb_cli, project, agent_env, db="utf8")["dialect_json"])["encoding"] == "utf-8"

    # The smoke the skill runs over the copy, with the locked recipe (allow path .datastack/local/*).
    r = _duck(duckdb_cli, [*LOCKED, ".datastack/local/vendas.duckdb", "-c", SMOKE], project, agent_env)
    assert r.returncode == 0 and r.stdout.strip().splitlines() == ["_ok,_sources", "1,1"], r.stdout + r.stderr

    # Text kept (no cast before the format probe, D23); copy read-only; source unreachable under -safe (F24).
    r = _duck(duckdb_cli, [*LOCKED, ".datastack/local/vendas.duckdb", "-c", "SELECT typeof(valor), count(*) FROM data GROUP BY 1"], project, agent_env)
    assert r.stdout.strip().splitlines()[1] == "VARCHAR,2", r.stdout
    r = _duck(duckdb_cli, [*LOCKED, ".datastack/local/vendas.duckdb", "-c", "DELETE FROM data"], project, agent_env)
    assert r.returncode != 0 and "read-only" in r.stderr.lower()
    r = _duck(duckdb_cli, [*LOCKED, ".datastack/local/vendas.duckdb", "-c", f"SELECT count(*) FROM read_csv('{src}')"], project, agent_env)
    assert r.returncode != 0


def test_a_failing_import_leaves_the_previous_copy_and_its_hash_untouched(project, duckdb_cli, agent_env):
    """HQ follow-up item 2: without the transaction, _ds_sources kept the new sha256 after `data` failed (measured
    on 2.0.0). With BEGIN/COMMIT both roll back together."""
    src = project / "vendas.csv"
    assert _import(duckdb_cli, project, agent_env, src).returncode == 0
    before = _sources(duckdb_cli, project, agent_env)
    good_sha = before["sha256"]
    # Overwrite the source with bytes that are neither UTF-8 nor Latin-1-readable as CSV: read_csv fails after
    # read_blob already produced the new sha256.
    src.write_bytes(b"id;v\n1;2\n" + os.urandom(64) + b"\n")
    r = _import(duckdb_cli, project, agent_env, src)
    assert r.returncode != 0, "the import must fail on this file"
    after = _sources(duckdb_cli, project, agent_env)
    assert after["sha256"] == good_sha != hashlib.sha256(src.read_bytes()).hexdigest(), "the old hash stays: the transaction rolled back"
    r = _duck(duckdb_cli, [*LOCKED, ".datastack/local/vendas.duckdb", "-c", "SELECT count(*) FROM data"], project, agent_env)
    assert r.stdout.strip().splitlines()[1] == "2", "the previous data stays"


def test_a_path_with_a_quote_breaks_the_command_which_is_why_it_is_refused(project, duckdb_cli, agent_env):
    bad = project / "it's.csv"
    bad.write_bytes(BR_CSV_LATIN1)
    r = _import(duckdb_cli, project, agent_env, bad, db="bad")
    assert r.returncode != 0 and "unterminated" in r.stderr.lower(), r.stderr
