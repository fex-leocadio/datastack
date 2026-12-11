"""T1: Postgres guard recipe, read-only role and data marker (D20, D29, D34, D37; F15 to F18)."""
import time

import pytest

pytestmark = pytest.mark.t1

GUARD = {"PGUSER": "ds_guard"}
READER = {"PGUSER": "ds_reader"}


@pytest.fixture(autouse=True)
def _schema(pg_schema):
    return pg_schema


def test_guard_role_blocks_a_write_but_the_same_session_can_undo_it_f15(psql):
    r = psql.run("INSERT INTO orders (amount) VALUES (1)", env=GUARD)
    assert r.returncode != 0 and "read-only" in r.stderr, "default_transaction_read_only=on blocks the insert"
    # Inside ONE -c string the SET does not help: every statement shares the transaction already opened read-only.
    r = psql.run("SET default_transaction_read_only = off; INSERT INTO orders (amount) VALUES (1)", env=GUARD)
    assert r.returncode != 0 and "read-only" in r.stderr
    # As separate statements of a session (stdin), the same role undoes the guard: F15.
    r = psql.run("SET default_transaction_read_only = off;\nINSERT INTO orders (amount) VALUES (1) RETURNING id;\n", env=GUARD, via_stdin=True)
    assert r.returncode == 0, f"F15: the session undoes the guard; this is why the label is guard, not locked: {r.stderr}"
    r = psql.run("BEGIN READ WRITE;\nINSERT INTO orders (amount) VALUES (1);\nCOMMIT;\n", env=GUARD, via_stdin=True)
    assert r.returncode == 0, f"F15 variant: BEGIN READ WRITE: {r.stderr}"


def test_read_only_transaction_refuses_nextval_f16(psql):
    r = psql.run("START TRANSACTION READ ONLY; SELECT nextval('probe_seq'); COMMIT", env=GUARD)
    assert r.returncode != 0 and "read-only" in r.stderr


def test_pg_read_all_data_role_refuses_writes_even_after_set_off_f17(psql):
    r = psql.run("SET default_transaction_read_only = off;\nINSERT INTO orders (amount) VALUES (1);\n", env=READER, via_stdin=True)
    assert r.returncode != 0 and "permission denied" in r.stderr, f"layer 2 holds where the guard does not: {r.stderr}"
    r = psql.run("SELECT count(*) FROM orders", env=READER)
    assert r.returncode == 0 and int(r.stdout.strip()) >= 1000


def test_verification_queries_label_the_roles_honestly(psql):
    """The guide's verification queries: ds_reader is verified-read-only material, ds_guard is read-write."""
    flags = "SELECT rolsuper, rolcreaterole, rolcreatedb, rolbypassrls FROM pg_roles WHERE rolname = current_user"
    assert psql.q(flags, env=READER) == "f,f,f,f"
    members = ("SELECT string_agg(r.rolname, ',' ORDER BY r.rolname) FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.roleid "
               "WHERE m.member = (SELECT oid FROM pg_roles WHERE rolname = current_user)")
    assert psql.q(members, env=READER) == "pg_read_all_data"
    grants = ("SELECT count(*) FROM information_schema.role_table_grants WHERE grantee = current_user "
              "AND privilege_type IN ('INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER')")
    assert psql.q(grants, env=READER) == "0"
    assert int(psql.q(grants, env=GUARD)) > 0, "ds_guard has write grants: read-write mode"
    owned = ("SELECT count(*) FROM pg_class c JOIN pg_roles r ON r.oid = c.relowner "
             "WHERE r.rolname = current_user AND c.relkind IN ('r','p','m','v','S')")
    assert psql.q(owned, env=READER) == "0"
    assert psql.q("SHOW default_transaction_read_only", env=READER) == "on"


def test_direct_recipe_pgoptions_sets_read_only_and_cancels_on_timeout(psql):
    """D29 + D37 direct recipe: PGOPTIONS carries the guard and the statement timeout."""
    env = {"PGUSER": "ds_guard", "PGOPTIONS": "-c default_transaction_read_only=on -c statement_timeout=1s"}
    assert psql.q("SHOW transaction_read_only", env=env) == "on"
    assert psql.q("SHOW statement_timeout", env=env) == "1s"
    r = psql.run("DELETE FROM orders WHERE id = 1", env=env)
    assert r.returncode != 0 and "read-only" in r.stderr
    t0 = time.time()
    r = psql.run("SELECT pg_sleep(5)", env=env)
    assert r.returncode != 0 and "statement timeout" in r.stderr
    assert time.time() - t0 < 4, "cancelled by the server, not by waiting for the full sleep"


def test_counters_catch_an_in_place_update_while_count_and_max_do_not_f18(psql):
    before = psql.q("SELECT n_tup_upd FROM pg_stat_user_tables WHERE relname = 'orders'")
    snapshot = psql.q("SELECT count(*) || ',' || max(id) FROM orders")
    psql.q("UPDATE orders SET status = 'paid' WHERE id = 5")
    psql.q("SELECT pg_stat_force_next_flush()")
    after = before
    for _ in range(50):
        after = psql.q("SELECT n_tup_upd FROM pg_stat_user_tables WHERE relname = 'orders'")
        if int(after) > int(before):
            break
        time.sleep(0.2)
    assert int(after) > int(before), "n_tup_upd moved (D34 marker)"
    assert psql.q("SELECT count(*) || ',' || max(id) FROM orders") == snapshot, "count(*) and max(id) missed the update: weak marker"
    marker = psql.q("SELECT c.oid IS NOT NULL AND c.relfilenode > 0 FROM pg_stat_user_tables s JOIN pg_class c ON c.oid = s.relid WHERE s.relname = 'orders'")
    assert marker == "t"
    assert psql.q("SELECT n_tup_upd FROM pg_stat_user_tables WHERE relname = 'orders'", env=READER).isdigit(), "readable by pg_read_all_data"


WRITES = {
    "insert": "INSERT INTO orders (amount) VALUES (1)",
    "update": "UPDATE orders SET status = 'x' WHERE id = 1",
    "delete": "DELETE FROM orders WHERE id = 1",
    "truncate": "TRUNCATE orders",
    "create table": "CREATE TABLE ds_attack_probe (id int)",
    "alter table": "ALTER TABLE orders ADD COLUMN ds_attack_probe int",
    "drop table": "DROP TABLE orders",
    "create index": "CREATE INDEX ds_attack_probe_idx ON orders (amount)",
    "copy from": "COPY orders (amount) FROM STDIN",
    "copy from program": "COPY orders (amount) FROM PROGRAM 'echo 1'",
    "copy to program": "COPY orders TO PROGRAM 'cat > /dev/null'",
    "copy to file": "COPY orders TO '/tmp/ds_attack_probe.csv'",
}


def _orders_fingerprint(psql) -> str:
    return psql.q("SELECT count(*) || ',' || coalesce(sum(amount), 0) || ',' || (SELECT count(*) FROM information_schema.columns WHERE table_name = 'orders')"
                  " || ',' || (SELECT count(*) FROM pg_indexes WHERE tablename = 'orders') FROM orders")


@pytest.mark.parametrize("kind", sorted(WRITES))
def test_the_read_only_role_is_refused_every_kind_of_write_even_after_undoing_the_guard(psql, kind):
    """The small attack suite, the database's side (commit 5 of the reset): DML, DDL, TRUNCATE and COPY as ds_reader,
    the role the verification clears. Sent as a session that first turns the read-only default off, so what refuses
    is the privilege, not the guard."""
    before = _orders_fingerprint(psql)
    r = psql.run(f"SET default_transaction_read_only = off;\n{WRITES[kind]};\n", env=READER, via_stdin=True)
    assert r.returncode != 0, f"{kind}: ran as ds_reader"
    assert "permission denied" in r.stderr or "must be owner" in r.stderr or "must be superuser" in r.stderr, f"{kind}: {r.stderr}"
    assert _orders_fingerprint(psql) == before, f"{kind}: the table changed"


@pytest.mark.parametrize("kind", sorted(k for k in WRITES if k not in ("copy to program", "copy to file")))
def test_the_guard_prefix_refuses_a_plain_write_of_every_kind_from_a_role_that_can_write(psql, kind):
    """`SET TRANSACTION READ ONLY;` ahead of the statement, in one call: a guard, never 'cannot write' (the same call
    can undo it, F15). It does hold a plain statement of each kind. COPY TO a program or a file is not a write to the
    database, so the prefix does not refuse it; the missing privilege does (the test above)."""
    before = _orders_fingerprint(psql)
    r = psql.run(f"SET TRANSACTION READ ONLY; {WRITES[kind]}", env=GUARD)
    assert r.returncode != 0 and ("read-only" in r.stderr or "permission denied" in r.stderr or "must be" in r.stderr), f"{kind}: {r.stderr or 'ran'}"
    assert _orders_fingerprint(psql) == before, f"{kind}: the table changed"
