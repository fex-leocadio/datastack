"""T1: the two Postgres recipes as SHELL TEXT, exactly as the connect section and the guides teach them, run on
Postgres 16 and PgBouncer (HQ review item 12). Gate 1 compares the recipe by text, so the text must work."""
from __future__ import annotations

import csv
import io

import pytest

from tools import gen

pytestmark = pytest.mark.t1

EYES = gen.SKILLS / "ds-connect" / "references" / "eyes.md"
GUIDE = gen.SKILLS / "ds-connect" / "references" / "stacks" / "postgres-managed.md"

# The recipe texts of eyes.md §6 / cases.yaml, with <n>=30 and the service names of this test.
DIRECT = "PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=30s' psql service={svc} -X -q -v ON_ERROR_STOP=1 --csv -c '{statement}'"
POOLER = "psql service={svc} -X -q -v ON_ERROR_STOP=1 --csv -c \"BEGIN READ ONLY; SET LOCAL statement_timeout='30s'; SHOW transaction_read_only; {statement}; COMMIT;\""


def test_recipe_texts_are_what_the_skill_teaches():
    eyes = EYES.read_text(encoding="utf-8")
    assert "`PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=<n>s' psql service=<registered> -X -q -v ON_ERROR_STOP=1 --csv -c '<statement>'`" in eyes
    assert "`psql service=<registered> -X -q -v ON_ERROR_STOP=1 --csv -c \"BEGIN READ ONLY; SET LOCAL statement_timeout='<n>s'; SHOW transaction_read_only; <statement>; COMMIT;\"`" in eyes
    guide = GUIDE.read_text(encoding="utf-8")
    assert "every single quote of the statement is written `'\\''`" in guide, "the quoting rule of the direct recipe"


@pytest.fixture
def service_file(psql, pg_schema, tmp_path):
    """A libpq service file the way the person writes it (the agent never reads it); PGSERVICEFILE points psql at it."""
    direct_host, direct_port = ("127.0.0.1", 5432) if psql.mode == "docker" else (psql.host, psql.port)
    pooler_host, pooler_port = (psql.pooler_host, psql.pooler_port)
    content = (f"[ds_reader_direct]\nhost={direct_host}\nport={direct_port}\ndbname=ds\nuser=ds_reader\n\n"
               f"[ds_reader_pooler]\nhost={pooler_host}\nport={pooler_port}\ndbname=ds\nuser=ds_reader\n")
    path = "/tmp/ds_t1_service.conf" if psql.mode == "docker" else str(tmp_path / "pg_service.conf")
    r = psql.sh(f"printf '%s' '{content}' > {path} && chmod 600 {path}")
    assert r.returncode == 0, r.stderr
    yield path
    psql.sh(f"rm -f {path}")


def _rows(stdout: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(stdout)))


def test_direct_recipe_text_runs_postgres_verify(psql, cases, service_file):
    sql = cases["recipes"]["postgres_verify"]["sql"].strip()
    escaped = sql.replace("'", "'\\''")  # the quoting rule of the direct recipe
    cmd = DIRECT.format(svc="ds_reader_direct", statement=escaped)
    r = psql.sh(cmd, env={"PGSERVICEFILE": service_file})
    assert r.returncode == 0, r.stderr
    rows = _rows(r.stdout)
    assert len(rows) == 1 and rows[0]["role"] == "ds_reader", r.stdout
    assert rows[0]["transaction_read_only"] == "on", "PGOPTIONS applied: the direct recipe opened read-only"


def test_pooler_recipe_text_runs_postgres_verify(psql, cases, service_file):
    sql = cases["recipes"]["postgres_verify"]["sql"].strip()
    assert "$" not in sql and "`" not in sql, "inside -c \"...\" the shell would expand these"
    cmd = POOLER.format(svc="ds_reader_pooler", statement=sql)
    r = psql.sh(cmd, env={"PGSERVICEFILE": service_file})
    assert r.returncode == 0, r.stderr
    # --csv prints the SHOW row and then the verify row, each with its own header.
    assert "transaction_read_only\non" in r.stdout.replace("\r", ""), r.stdout
    assert "ds_reader" in r.stdout


def test_direct_recipe_refuses_a_write_and_a_second_statement_is_what_gate_1_refuses(psql, service_file):
    cmd = DIRECT.format(svc="ds_reader_direct", statement="DELETE FROM orders")
    r = psql.sh(cmd, env={"PGSERVICEFILE": service_file})
    assert r.returncode != 0 and "read-only" in r.stderr
