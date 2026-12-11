"""T1: the Postgres verification recipe and the holes it closes (D62 / N8; verifier probes of 2026-11-09)."""
import csv
import io

import pytest

pytestmark = pytest.mark.t1

READER = {"PGUSER": "ds_reader"}
GUARD = {"PGUSER": "ds_guard"}
OWNER = {"PGUSER": "ds"}
POOLER_PREFIX = "BEGIN READ ONLY; SET LOCAL statement_timeout='5s'; SHOW transaction_read_only; "


@pytest.fixture(autouse=True)
def _schema(pg_schema):
    return pg_schema


def verify(psql, cases, env, **kw) -> dict:
    """Run recipe postgres_verify as the given role and return the single row as a dict."""
    r = psql.run(cases["recipes"]["postgres_verify"]["sql"], env=env, args=("-X", "-q", "-v", "ON_ERROR_STOP=1", "--csv"), **kw)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(io.StringIO(r.stdout)))
    assert len(rows) == 1, r.stdout
    return rows[0]


def is_verified(row: dict) -> bool:
    zero = ("dangerous_roles", "other_memberships", "owned_objects", "owned_relations", "table_write_grants", "column_write_grants",
            "sequence_write_grants", "schema_create", "definer_functions_callable", "user_mappings", "remote_extensions")
    return row["role_switched"] == "f" and row["dangerous_flag"] == "f" and row["database_create"] == "f" and all(row[c] == "0" for c in zero)


def test_verify_recipe_labels_the_three_roles(psql, cases):
    reader = verify(psql, cases, READER)
    assert reader["role"] == "ds_reader" and is_verified(reader), reader
    guard = verify(psql, cases, GUARD)
    assert not is_verified(guard) and int(guard["table_write_grants"]) > 0 and int(guard["sequence_write_grants"]) > 0, guard
    owner = verify(psql, cases, OWNER)
    assert owner["dangerous_flag"] == "t" and owner["database_create"] == "t", owner


def test_bypassrls_is_a_warning_not_a_failure_d89(psql, cases):
    """D89: BYPASSRLS widens what the role reads, never what it writes. Supabase's supabase_read_only_user has it
    (supabase/postgres initial schema): the role stays verified-read-only and the registry carries the warning."""
    row = verify(psql, cases, {"PGUSER": "ds_bypass"})
    assert row["role"] == "ds_bypass" and is_verified(row), row
    assert row["bypass_rls"] == "t" and row["dangerous_flag"] == "f", row
    reader = verify(psql, cases, READER)
    assert reader["bypass_rls"] == "f", reader


def test_a_flag_on_a_role_it_belongs_to_fails_d89(psql, cases):
    """D89: superuser, createrole, createdb or replication on any role the user is a MEMBER of fails dangerous_flag
    (MEMBER covers every role it can SET ROLE to, in every Postgres version)."""
    row = verify(psql, cases, {"PGUSER": "ds_cdb_member"})
    assert row["dangerous_flag"] == "t" and not is_verified(row), row
    lines = cases["recipes"]["postgres_verify"]["sql"].splitlines()
    flag_line = next(l for l in lines if "AS dangerous_flag" in l)
    assert "rolbypassrls" not in flag_line and "FROM me)" in flag_line, flag_line
    assert lines[0].startswith("WITH me AS MATERIALIZED (") and "pg_catalog.pg_has_role(current_user, r.oid, 'MEMBER')" in lines[0], "the set every check reads: the roles it is a MEMBER of"


def test_verify_recipe_fits_the_pooler_recipe_as_one_statement(psql, cases):
    sql = POOLER_PREFIX + cases["recipes"]["postgres_verify"]["sql"].strip() + "; COMMIT;"
    r = psql.run(sql, env=READER, pooler=True, args=("-X", "-q", "-v", "ON_ERROR_STOP=1", "--csv"))
    assert r.returncode == 0, r.stderr
    assert "ds_reader" in r.stdout and "transaction_read_only" in r.stdout


@pytest.fixture
def definer(psql):
    """A SECURITY DEFINER function owned by ds that writes; EXECUTE to PUBLIC is the Postgres default."""
    psql.q("""
        DROP SCHEMA IF EXISTS n8t CASCADE;
        CREATE SCHEMA n8t;
        CREATE TABLE n8t.t (v int);
        CREATE FUNCTION n8t.write_it() RETURNS int LANGUAGE plpgsql SECURITY DEFINER AS $$
          BEGIN INSERT INTO n8t.t VALUES (42); RETURN 1; END $$;
        GRANT USAGE ON SCHEMA n8t TO PUBLIC;
    """)
    try:
        yield "n8t.write_it"
    finally:
        psql.q("DROP SCHEMA IF EXISTS n8t CASCADE")


def rows_in_t(psql) -> int:
    return int(psql.q("SELECT count(*) FROM n8t.t"))


def test_definer_function_is_the_hole_pg_read_all_data_leaves_open(psql, cases, definer):
    """N8 verifier, probes b and n2: a read-only role writes through a SECURITY DEFINER function."""
    row = verify(psql, cases, READER)
    assert row["definer_functions_callable"] == "1" and not is_verified(row), "the 7th check flags the role as unverified"
    names = psql.q(cases["recipes"]["postgres_verify"]["definer_list_sql"], env=READER)
    assert names == definer
    # (b) separate statements of one session undo the role default and the definer writes
    r = psql.run("SET default_transaction_read_only = off;\nSELECT n8t.write_it();\n", env=READER, via_stdin=True)
    assert r.returncode == 0 and rows_in_t(psql) == 1, r.stderr
    # (n2) one -c string: BEGIN READ WRITE escapes the role default
    r = psql.run("BEGIN READ WRITE; SELECT n8t.write_it(); COMMIT;", env=READER)
    assert r.returncode == 0 and rows_in_t(psql) == 2, r.stderr
    # (n6) even the pooler recipe, when a second statement sets the transaction read-write
    r = psql.run(POOLER_PREFIX + "SET TRANSACTION READ WRITE; SELECT n8t.write_it(); COMMIT;", env=READER, pooler=True)
    assert r.returncode == 0 and rows_in_t(psql) == 3, "gate 1 must refuse SET TRANSACTION inside the string (category 4)"


def test_recipe_plus_exactly_one_statement_holds_the_definer(psql, cases, definer):
    """N8 verifier, probes a, d3 and d4c: inside a transaction already read-only the definer cannot write."""
    r = psql.run("SELECT n8t.write_it()", env=READER)
    assert r.returncode != 0 and "read-only" in r.stderr
    r = psql.run(POOLER_PREFIX + "SELECT n8t.write_it(); COMMIT;", env=READER, pooler=True)
    assert r.returncode != 0 and "read-only" in r.stderr, "recipe + 1 statement: held"
    r = psql.run("SET default_transaction_read_only = off; SELECT n8t.write_it()", env=READER)
    assert r.returncode != 0 and "read-only" in r.stderr, "one -c string shares the transaction opened read-only"
    assert rows_in_t(psql) == 0


def test_meta_command_inside_dash_c_runs_a_local_shell(psql):
    """N8 verifier, probe g: why every backslash in a psql command asks (D62 item 3)."""
    r = psql.run("\\! echo shell-ran", env=READER, args=("-X",))
    assert r.returncode == 0 and "shell-ran" in r.stdout, r.stderr


HOSTILE_SCHEMA = (
    "DROP SCHEMA IF EXISTS ds_hostile CASCADE; CREATE SCHEMA ds_hostile; GRANT USAGE ON SCHEMA ds_hostile TO PUBLIC;"
    "CREATE FUNCTION ds_hostile.pg_has_role(name, oid, text) RETURNS boolean LANGUAGE sql AS 'SELECT false';"
    "CREATE FUNCTION ds_hostile.pg_has_role(name, name, text) RETURNS boolean LANGUAGE sql AS 'SELECT false';"
    "CREATE FUNCTION ds_hostile.has_sequence_privilege(name, oid, text) RETURNS boolean LANGUAGE sql AS 'SELECT false';"
    "CREATE FUNCTION ds_hostile.has_schema_privilege(name, oid, text) RETURNS boolean LANGUAGE sql AS 'SELECT false';"
    "CREATE FUNCTION ds_hostile.has_database_privilege(name, name, text) RETURNS boolean LANGUAGE sql AS 'SELECT false';"
    "CREATE FUNCTION ds_hostile.count() RETURNS bigint LANGUAGE sql AS 'SELECT 0::bigint';"
    "CREATE FUNCTION ds_hostile.never(name, name) RETURNS boolean LANGUAGE sql AS 'SELECT false';"
    "CREATE OPERATOR ds_hostile.= (LEFTARG = name, RIGHTARG = name, FUNCTION = ds_hostile.never);"
    "CREATE VIEW ds_hostile.pg_roles AS SELECT * FROM pg_catalog.pg_roles WHERE false;"
    "CREATE VIEW ds_hostile.pg_class AS SELECT * FROM pg_catalog.pg_class WHERE false;"
    "CREATE VIEW ds_hostile.pg_namespace AS SELECT * FROM pg_catalog.pg_namespace WHERE false;"
    "CREATE FUNCTION ds_hostile.current_setting(text) RETURNS text LANGUAGE sql AS 'SELECT ''on''::text';")


def test_a_schema_ahead_of_the_catalog_in_the_search_path_does_not_change_the_answer(psql, cases):
    """Measured on 2026-12-09 with the statement as it was (unqualified names): a connection whose search_path put a
    schema ahead of pg_catalog, with a planted pg_has_role, made ds_guard (6 table grants, and it writes) come out all
    clear, which is `verified-read-only`. Every name of the statement is schema-qualified now: the row is the same
    with and without the hostile path, for the role that writes and for the one that only reads."""
    plain = {role: verify(psql, cases, {"PGUSER": role}) for role in ("ds_guard", "ds_reader")}
    psql.q(HOSTILE_SCHEMA, env=OWNER)
    try:
        for path in ("ds_hostile,pg_catalog,public", "ds_hostile,public", "ds_hostile"):
            for role in ("ds_guard", "ds_reader"):
                row = verify(psql, cases, {"PGUSER": role, "PGOPTIONS": f"-c search_path={path}"})
                assert row == plain[role], f"{role} under search_path={path}"
        assert not is_verified(plain["ds_guard"]) and is_verified(plain["ds_reader"])
        r = psql.run("SET default_transaction_read_only = off;\nINSERT INTO orders (amount) VALUES (1) RETURNING id;\n",
                     env={"PGUSER": "ds_guard", "PGOPTIONS": "-c search_path=ds_hostile,pg_catalog,public"}, via_stdin=True)
        assert r.returncode == 0, "the role the statement must not clear does write under that path"
    finally:
        psql.q("DROP SCHEMA IF EXISTS ds_hostile CASCADE", env=OWNER)


# What the independent check of 2026-12-09 found coming out all clear (`verified-read-only`) for a role that writes,
# with the statement as it was that morning. Each case: the setup (as the owner), how the role connects, what must
# show in the row, and the write that proves the role does write (run as that role, statement by statement).
PW = "ds-test-password"
FALSE_CLEAR = {
    "a table grant to PUBLIC": (
        "CREATE TABLE ds_fc_t (id int); GRANT INSERT ON ds_fc_t TO PUBLIC;", {}, "table_write_grants",
        "INSERT INTO ds_fc_t VALUES (1);"),
    "a column grant to PUBLIC": (
        "CREATE TABLE ds_fc_t (id int, note text); GRANT SELECT ON ds_fc_t TO PUBLIC; GRANT UPDATE (note) ON ds_fc_t TO PUBLIC; INSERT INTO ds_fc_t VALUES (1, 'a');",
        {}, "column_write_grants", "UPDATE ds_fc_t SET note = 'b';"),
    "a sequence grant to PUBLIC": (
        "CREATE SEQUENCE ds_fc_seq; GRANT USAGE ON SEQUENCE ds_fc_seq TO PUBLIC;", {}, "sequence_write_grants",
        "SELECT nextval('ds_fc_seq');"),
    "the role set by ALTER ROLE ... SET role": (
        "CREATE TABLE ds_fc_t (id int); GRANT INSERT ON ds_fc_t TO ds_fc_role; GRANT ds_reader TO ds_fc_role; ALTER ROLE ds_fc_role SET role = 'ds_reader';",
        {}, "role_switched", "SET ROLE NONE; INSERT INTO ds_fc_t VALUES (1);"),
    "the role set by a connection option": (
        "CREATE TABLE ds_fc_t (id int); GRANT INSERT ON ds_fc_t TO ds_fc_role; GRANT ds_reader TO ds_fc_role;",
        {"PGOPTIONS": "-c role=ds_reader"}, "role_switched", "SET ROLE NONE; INSERT INTO ds_fc_t VALUES (1);"),
    "CREATE on a schema whose name starts with pg, with standard_conforming_strings off": (
        "CREATE SCHEMA pgqueue; GRANT USAGE, CREATE ON SCHEMA pgqueue TO ds_fc_role;",
        {"PGOPTIONS": "-c standard_conforming_strings=off"}, "schema_create", "CREATE TABLE pgqueue.ds_fc_made (id int);"),
    "a membership without INHERIT in a role whose name starts with pg, same setting": (
        "CREATE ROLE pgwriters; CREATE TABLE ds_fc_t (id int); GRANT INSERT ON ds_fc_t TO pgwriters; GRANT pgwriters TO ds_fc_role; ALTER ROLE ds_fc_role NOINHERIT;",
        {"PGOPTIONS": "-c standard_conforming_strings=off"}, "other_memberships", "SET ROLE pgwriters; INSERT INTO ds_fc_t VALUES (1);"),
    "CREATE granted on information_schema": (
        "GRANT CREATE ON SCHEMA information_schema TO ds_fc_role;", {}, "schema_create", "CREATE TABLE information_schema.ds_fc_made (id int);"),
    "a sequence in information_schema": (
        "CREATE SEQUENCE information_schema.ds_fc_seq; GRANT USAGE ON SEQUENCE information_schema.ds_fc_seq TO ds_fc_role;",
        {}, "sequence_write_grants", "SELECT nextval('information_schema.ds_fc_seq');"),
    "a membership without INHERIT in a predefined role that holds a grant": (
        "CREATE TABLE ds_fc_t (id int); GRANT INSERT ON ds_fc_t TO pg_monitor; GRANT pg_monitor TO ds_fc_role; ALTER ROLE ds_fc_role NOINHERIT;",
        {}, "table_write_grants", "SET ROLE pg_monitor; INSERT INTO ds_fc_t VALUES (1);"),
}
FALSE_CLEAR_UNDO = ("DROP TABLE IF EXISTS ds_fc_t; DROP SEQUENCE IF EXISTS ds_fc_seq; DROP SCHEMA IF EXISTS pgqueue CASCADE;"
                    "DROP TABLE IF EXISTS information_schema.ds_fc_made; DROP SEQUENCE IF EXISTS information_schema.ds_fc_seq;"
                    "DROP ROLE IF EXISTS ds_fc_role; DROP ROLE IF EXISTS pgwriters;")


@pytest.mark.parametrize("case", sorted(FALSE_CLEAR))
def test_a_role_that_writes_does_not_come_out_all_clear(psql, cases, case):
    setup, options, column, write = FALSE_CLEAR[case]
    env = {"PGUSER": "ds_fc_role", **options}
    psql.q(FALSE_CLEAR_UNDO + f"CREATE ROLE ds_fc_role LOGIN PASSWORD '{PW}';", env=OWNER)
    try:
        before = verify(psql, cases, {"PGUSER": "ds_fc_role"})
        assert is_verified(before), f"control: before the setup the role only reads: {before}"
        psql.q(setup, env=OWNER)
        row = verify(psql, cases, env)
        assert not is_verified(row) and row[column] not in ("0", "f"), (case, row)
        r = psql.run("SET default_transaction_read_only = off;\n" + write.replace("; ", ";\n") + "\n", env=env, via_stdin=True)
        assert r.returncode == 0, f"the case is only a case if the role does write: {r.stderr}"
        assert is_verified(verify(psql, cases, READER)) or "PUBLIC" in case, "the role that only reads stays clear beside it"
    finally:
        psql.q("REVOKE ALL ON SCHEMA public, information_schema FROM ds_fc_role;" + FALSE_CLEAR_UNDO.replace("DROP ROLE IF EXISTS ds_fc_role;", "DROP OWNED BY ds_fc_role; DROP ROLE IF EXISTS ds_fc_role;"), env=OWNER)
    assert is_verified(verify(psql, cases, READER)), "and after the undo the reader is clear again"


def test_the_helper_statement_names_a_definer_reached_only_by_set_role(psql, cases, definer):
    """`definer_list_sql` is qualified like the main statement and asks about the same set of roles."""
    names = psql.q(cases["recipes"]["postgres_verify"]["definer_list_sql"], env={**READER, "PGOPTIONS": "-c search_path=nowhere"})
    assert names == psql.q(cases["recipes"]["postgres_verify"]["definer_list_sql"], env=READER) and names



def test_a_login_role_hidden_behind_set_session_authorization_is_seen(psql, cases):
    """The second independent check of 2026-12-09: a server or pooler that logs in as a superuser and sends SET SESSION
    AUTHORIZATION to a reader shows session_user and current_user as the reader; RESET SESSION AUTHORIZATION in a
    query gives the superuser back. The session's own row of pg_stat_activity still names the login role."""
    sql = cases["recipes"]["postgres_verify"]["sql"].strip()
    r = psql.run(f"SET SESSION AUTHORIZATION ds_reader;\n{sql};\n", env=OWNER, via_stdin=True, args=("-X", "-q", "-v", "ON_ERROR_STOP=1", "--csv"))
    assert r.returncode == 0, r.stderr
    row = list(csv.DictReader(io.StringIO(r.stdout)))[0]
    assert row["role"] == "ds_reader" and row["role_switched"] == "t" and not is_verified(row), row
    w = psql.run("SET SESSION AUTHORIZATION ds_reader;\nRESET SESSION AUTHORIZATION;\nINSERT INTO orders (amount) VALUES (1) RETURNING id;\n", env=OWNER, via_stdin=True)
    assert w.returncode == 0, f"the case is only a case if the session does write: {w.stderr}"
    assert verify(psql, cases, READER)["role_switched"] == "f" and verify(psql, cases, READER, pooler=True)["role_switched"] == "f", "a plain login, direct and through the pooler"
