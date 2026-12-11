"""T1: the pooler recipe through PgBouncer in transaction mode (D37, F25)."""
import time

import pytest

pytestmark = pytest.mark.t1

PREFIX = "BEGIN READ ONLY; SET LOCAL statement_timeout='1s'; SHOW transaction_read_only;"


@pytest.fixture(autouse=True)
def _schema(pg_schema):
    return pg_schema


def test_pooler_answers(psql):
    assert psql.q("SELECT 1", pooler=True) == "1"


def test_recipe_is_read_only_inside_the_pooled_transaction(psql):
    r = psql.run(f"{PREFIX} DELETE FROM orders WHERE id = 2; COMMIT;", pooler=True)
    assert r.returncode != 0 and "read-only" in r.stderr
    out = psql.q(f"{PREFIX} SELECT count(*) FROM orders; COMMIT;", pooler=True)
    assert out.splitlines()[0] == "on", "SHOW transaction_read_only inside the recipe says on"


def test_timeout_cancels_and_does_not_leak_to_the_next_pooled_connection(psql):
    t0 = time.time()
    r = psql.run(f"{PREFIX} SELECT pg_sleep(5); COMMIT;", pooler=True)
    assert r.returncode != 0 and "statement timeout" in r.stderr
    assert time.time() - t0 < 4
    # The next connections through the pooler see the server defaults again (SET LOCAL scope).
    for _ in range(5):
        assert psql.q("SHOW statement_timeout", pooler=True) == "0", "F25: no leak of the timeout into the pool"
        assert psql.q("SHOW transaction_read_only", pooler=True) == "off"


def test_exact_prefix_text_matches_cases_yaml(cases):
    assert cases["recipes"]["postgres_pooler"]["sql_prefix"].replace("<n>", "1") == PREFIX
