"""T1 fixtures: the real DuckDB CLI and a Postgres (direct and through PgBouncer).

Strictness (A2): with DS_T1_STRICT=1 (CI) a missing CLI or database FAILS the
tests; without it (a maintainer's machine) they skip with the reason.

Postgres access: `psql` on PATH with DS_PG_HOST/DS_PG_PORT/DS_PGBOUNCER_PORT
(macOS CI with brew), or `docker compose exec` into the postgres service of
tests/t1/compose.yml (Linux CI and local Docker). Credentials are the synthetic
ones of the compose file.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "tests" / "t1" / "compose.yml"
STRICT = os.environ.get("DS_T1_STRICT") == "1"
PG_USER, PG_PASSWORD, PG_DB = "ds", "ds-test-password", "ds"


def _unavailable(reason: str):
    if STRICT:
        pytest.fail(f"T1 strict: {reason}")
    pytest.skip(reason)


# Variables that switch on the DuckDB CLI 2.0 "agent mode" (strings in the 2.0.0 binary; FD14).
AGENT_ENV_VARS = ("AGENT", "AI_AGENT", "CLAUDECODE", "CODEX_CI", "CODEX_SANDBOX", "CODEX_THREAD_ID",
                  "COPILOT_AGENT", "COPILOT_AGENT_SESSION_ID", "COPILOT_CLI", "CURSOR_AGENT", "DUCKDB_AGENT_MODE", "GEMINI_CLI")


def env_without_agent() -> dict:
    """os.environ with every agent marker removed: what CI has, and what a plain terminal has."""
    return {k: v for k, v in os.environ.items() if k not in AGENT_ENV_VARS}


def env_with_agent() -> dict:
    """What the CLI sees inside Claude Code (AI_AGENT and CLAUDECODE set) or Codex."""
    return {**env_without_agent(), "AI_AGENT": "1", "CLAUDECODE": "1"}


@pytest.fixture(params=["no-agent-env", "agent-env"])
def agent_env(request) -> dict:
    """Every DuckDB CLI test runs twice: without and with the agent markers (FD14).

    The skills run inside an agent, the CI does not; the locked recipe must behave the same in both."""
    return env_without_agent() if request.param == "no-agent-env" else env_with_agent()


@pytest.fixture(scope="session")
def duckdb_cli() -> str:
    """Path of the official DuckDB CLI (tools/fetch-duckdb-cli.sh), or DS_DUCKDB_CLI."""
    candidates = [os.environ.get("DS_DUCKDB_CLI", ""), str(ROOT / ".cache/duckdb-cli/2.0.0/duckdb"), str(ROOT / ".cache/duckdb-cli/2.0.0/duckdb.exe")]
    for c in candidates:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return c
    _unavailable("DuckDB CLI not fetched; run tools/fetch-duckdb-cli.sh")


@dataclass
class Psql:
    """Run psql against the test Postgres, directly or through the pooler."""
    mode: str            # "local" or "docker"
    host: str
    port: int
    pooler_host: str
    pooler_port: int

    def run(self, sql: str, *, env: dict | None = None, pooler: bool = False, args: tuple[str, ...] = ("-X", "-q", "-v", "ON_ERROR_STOP=1", "--csv", "-t"), via_stdin: bool = False) -> subprocess.CompletedProcess:
        """With via_stdin, psql reads the script from stdin and runs each statement as its own
        transaction (a session); with -c, every statement in the string shares one implicit transaction."""
        host, port = (self.pooler_host, self.pooler_port) if pooler else (self.host, self.port)
        tail = ["-f", "-"] if via_stdin else ["-c", sql]
        stdin = sql if via_stdin else None
        extra_env = {"PGPASSWORD": PG_PASSWORD, **(env or {})}
        user = extra_env.pop("PGUSER", PG_USER)  # -U wins over PGUSER, so pass the role explicitly
        if self.mode == "local":
            cmd = ["psql", "-h", host, "-p", str(port), "-U", user, "-d", PG_DB, *args, *tail]
            full_env = {**os.environ, **extra_env}
            return subprocess.run(cmd, capture_output=True, text=True, env=full_env, timeout=60, input=stdin)
        env_flags: list[str] = []
        for k, v in extra_env.items():
            env_flags += ["-e", f"{k}={v}"]
        cmd = ["docker", "compose", "-f", str(COMPOSE), "exec", "-T", *env_flags, "postgres",
               "psql", "-h", host, "-p", str(port), "-U", user, "-d", PG_DB, *args, *tail]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60, input=stdin)

    def sh(self, command: str, *, env: dict | None = None) -> subprocess.CompletedProcess:
        """Run a shell command text (the recipes as the skill teaches them) where psql lives: locally or in the
        postgres container. PGPASSWORD comes from the environment, as ~/.pgpass would supply it."""
        extra_env = {"PGPASSWORD": PG_PASSWORD, **(env or {})}
        if self.mode == "local":
            return subprocess.run(["sh", "-c", command], capture_output=True, text=True, env={**os.environ, **extra_env}, timeout=60)
        env_flags: list[str] = []
        for k, v in extra_env.items():
            env_flags += ["-e", f"{k}={v}"]
        return subprocess.run(["docker", "compose", "-f", str(COMPOSE), "exec", "-T", *env_flags, "postgres", "sh", "-c", command],
                              capture_output=True, text=True, timeout=60)

    def q(self, sql: str, **kw) -> str:
        r = self.run(sql, **kw)
        assert r.returncode == 0, f"psql failed: {r.stderr}\n{sql}"
        return r.stdout.strip()


def _docker_services_up() -> bool:
    if not shutil.which("docker"):
        return False
    r = subprocess.run(["docker", "compose", "-f", str(COMPOSE), "ps", "--status", "running", "--services"], capture_output=True, text=True, timeout=60)
    return r.returncode == 0 and "postgres" in r.stdout and "pgbouncer" in r.stdout


@pytest.fixture(scope="session")
def psql() -> Psql:
    if os.environ.get("DS_PG_HOST") and shutil.which("psql"):
        p = Psql("local", os.environ["DS_PG_HOST"], int(os.environ.get("DS_PG_PORT", "55432")),
                 os.environ.get("DS_PGBOUNCER_HOST", os.environ["DS_PG_HOST"]), int(os.environ.get("DS_PGBOUNCER_PORT", "56432")))
    elif _docker_services_up():
        p = Psql("docker", "127.0.0.1", 5432, "pgbouncer", 5432)
    else:
        _unavailable("Postgres not reachable: set DS_PG_HOST with psql on PATH, or `docker compose -f tests/t1/compose.yml up -d --wait`")
    r = p.run("SELECT 1")
    if r.returncode != 0:
        _unavailable(f"Postgres did not answer: {r.stderr.strip()}")
    return p


@pytest.fixture(scope="session")
def pg_schema(psql: Psql) -> Psql:
    """Synthetic tables and the roles the guard tests need (idempotent)."""
    psql.q("""
        DROP TABLE IF EXISTS orders CASCADE;
        CREATE TABLE orders (id serial PRIMARY KEY, amount numeric(12,2) NOT NULL, status text NOT NULL DEFAULT 'new', created_at timestamptz NOT NULL DEFAULT now());
        INSERT INTO orders (amount, status) SELECT (random()*100)::numeric(12,2), 'new' FROM generate_series(1, 1000);
        DROP SEQUENCE IF EXISTS probe_seq; CREATE SEQUENCE probe_seq;
        DO $$ BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ds_guard') THEN CREATE ROLE ds_guard LOGIN PASSWORD 'ds-test-password'; END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ds_reader') THEN CREATE ROLE ds_reader LOGIN PASSWORD 'ds-test-password'; END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ds_bypass') THEN CREATE ROLE ds_bypass LOGIN BYPASSRLS PASSWORD 'ds-test-password'; END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ds_creator') THEN CREATE ROLE ds_creator NOLOGIN CREATEDB; END IF;
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ds_cdb_member') THEN CREATE ROLE ds_cdb_member LOGIN PASSWORD 'ds-test-password'; END IF;
        END $$;
        GRANT pg_read_all_data TO ds_bypass;
        GRANT pg_read_all_data TO ds_cdb_member;
        GRANT ds_creator TO ds_cdb_member;
        GRANT ALL ON ALL TABLES IN SCHEMA public TO ds_guard;
        GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO ds_guard;
        ALTER ROLE ds_guard SET default_transaction_read_only = on;
        REVOKE ALL ON ALL TABLES IN SCHEMA public FROM ds_reader;
        GRANT pg_read_all_data TO ds_reader;
        ALTER ROLE ds_reader SET default_transaction_read_only = on;
    """)
    return psql


# ---------------------------------------------------------------------------
# X-ray of ds-discovery: one synthetic scheduling app, with the traps the skill
# must find and the hostile objects the security review of 2026-11-14 used.
# ---------------------------------------------------------------------------
XRAY_ROLE = {"PGUSER": "ds_xray"}
XRAY_CANARIES = ("CANARY", "canary", "99999", "1990-07-07", "O+", "HOSTILE")   # no personal value may reach any output

XRAY_SEED = r"""
DROP SERVER IF EXISTS xray_files CASCADE;
DROP SCHEMA IF EXISTS xray_t1 CASCADE;
DROP SCHEMA IF EXISTS xray_t1_hidden CASCADE;
DROP SCHEMA IF EXISTS "xray_t1Z" CASCADE;
CREATE SCHEMA xray_t1;
CREATE SCHEMA xray_t1_hidden;
DO $$ DECLARE r text; BEGIN
  FOREACH r IN ARRAY ARRAY['ds_xray', 'ds_xray_writer', 'ds_xray_late', 'ds_xray_scs'] LOOP
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN EXECUTE format('CREATE ROLE %I LOGIN PASSWORD %L', r, 'ds-test-password'); END IF;
  END LOOP;
END $$;
SET search_path = xray_t1;
CREATE TABLE organizations (id int PRIMARY KEY, plan_type text, created_at timestamptz);
INSERT INTO organizations SELECT g, (ARRAY['free','pro','team'])[1+g%3], timestamptz '2024-01-01' + (g||' days')::interval FROM generate_series(1,40) g;
CREATE TABLE customers (id int PRIMARY KEY, organization_id int REFERENCES organizations(id), full_name text, email text, cpf varchar(14),
                        phone text, aniversario date, blood_type text, created_at timestamptz);
INSERT INTO customers SELECT g, 1+g%40, 'CANARY-NAME-'||g, CASE WHEN g%10=0 THEN NULL ELSE 'canary'||g||'@example.test' END,
  CASE WHEN g%100 < 30 THEN NULL WHEN g%100 < 39 THEN '' ELSE '99999'||lpad(g::text,6,'0') END, '99999'||lpad(g::text,6,'0'),
  date '1990-07-07', 'O+', timestamptz '2024-01-01' + (g||' hours')::interval
  FROM generate_series(1,5000) g;
CREATE TYPE mood AS ENUM ('happy','neutral','upset');
CREATE TABLE appointments (id int PRIMARY KEY, customer_id int, status text, note_type text, status_obs text, feeling_kind mood,
                           starts_at timestamptz, booking_code text, created_at timestamptz);
INSERT INTO appointments SELECT g, CASE WHEN g%500=0 THEN 900000+g ELSE 1+g%5000 END,
  CASE WHEN g%20=0 THEN 'cancelled' WHEN g%20 IN (1,2) THEN 'canceled' WHEN g%20 < 15 THEN 'done' ELSE 'scheduled' END,
  CASE WHEN g%15000=0 THEN 'CANARY Ana' WHEN g%2=0 THEN 'CANARY-NAME asked to move the visit to next week' ELSE 'first' END,
  'CANARY-NAME-'||(g%7)||' called',
  (ARRAY['happy','neutral','upset'])[1+g%3]::mood,
  CASE WHEN g%1000 < 136 THEN NULL ELSE timestamptz '2024-01-05' + ((g/40)||' days')::interval END,
  'B'||(g%29000), timestamptz '2024-01-01' + ((g/40)||' days')::interval
  FROM generate_series(1,30000) g;
CREATE TABLE payments (id int PRIMARY KEY, appointment_id int, paid_on text, amount_cents int, method text);
INSERT INTO payments SELECT g, g, CASE WHEN g%7=0 THEN to_char(date '2024-01-01'+g%600,'DD/MM/YYYY') WHEN g%50=0 THEN '' ELSE to_char(date '2024-01-01'+g%600,'YYYY-MM-DD') END,
  1000+g%9000, (ARRAY['pix','card','cash'])[1+g%3] FROM generate_series(1,20000) g;
CREATE TABLE audit_events (id bigint PRIMARY KEY, kind text, happened_at timestamptz);
INSERT INTO audit_events SELECT g, 'k'||(g%60), timestamptz '2026-01-20' - (g||' seconds')::interval FROM generate_series(1,100000) g;
CREATE TABLE visits (id int, organization_id int, visited_on date) PARTITION BY RANGE (visited_on);
CREATE TABLE visits_2024 PARTITION OF visits FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
CREATE TABLE visits_2025 PARTITION OF visits FOR VALUES FROM ('2025-01-01') TO ('2026-01-01');
INSERT INTO visits SELECT g, 1+g%40, date '2024-01-01' + g%700 FROM generate_series(1,3000) g;
CREATE TABLE invoices (id int PRIMARY KEY, organization_id int, total_cents int);
INSERT INTO invoices SELECT g, 1+g%40, g FROM generate_series(1,200) g;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
CREATE TABLE signups (id int PRIMARY KEY, created_at timestamptz);
INSERT INTO signups SELECT g, date_trunc('month', now()) - ((g%40)||' months')::interval + interval '1 day' FROM generate_series(1,400) g;
INSERT INTO signups VALUES (401, '-infinity');
-- How fresh (first fix before v0.0.1, 2026-11-22): the newest date not after today, computed by the database. `seen_at` is the
-- answer (noon, three days ago); the others are what must not win: a future date, infinity, a year of five digits, only nulls,
-- an older date.
CREATE TABLE fresh_edges (id int PRIMARY KEY, seen_at timestamptz, due_on date, closed_at timestamptz, far_on date, none_at timestamptz, old_on date, bc_on date, bc_at timestamp);
INSERT INTO fresh_edges SELECT g, date_trunc('day', now()) - interval '3 days' + interval '12 hours' - (g||' days')::interval + interval '1 day', current_date + g,
  CASE WHEN g = 1 THEN 'infinity'::timestamptz ELSE now() - interval '1 day' END, date '10000-01-01', NULL, current_date - 40 - g,
  date '0045-02-29 BC', timestamp '0044-03-15 10:00:00 BC' FROM generate_series(1,20) g;   -- 45 BC is a leap year, 45 AD is not
CREATE TABLE never_analyzed (id int, label text);
INSERT INTO never_analyzed SELECT g, 'x' FROM generate_series(1,10) g;
-- Personal data under other names, and personal values under a category name (independent verifier, 2026-11-14).
CREATE TABLE people (id int PRIMARY KEY, e_mail text, mail text, senha text, cartao text, mae text, apelido text, cidade text, uf text,
                     dtnasc date, born_on date, data_obito date, hiv_status text, marital_status text, salary_category text, contact_type text, plan_kind text);
INSERT INTO people SELECT g, 'canary'||g||'@example.test', 'canary'||g||'@example.test', 'CANARY-pw', '9999900000000000', 'CANARY-MAE', 'CANARY-AP', 'CANARY-CITY', 'SP',
  date '1990-07-07', date '1990-07-07', date '1990-07-07', 'CANARY-pos', 'CANARY-single', 'CANARY-high',
  (ARRAY['canary-a@example.test','canary-b@example.test','99999123456','whatsapp'])[1+g%4], (ARRAY['basic','gold'])[1+g%2]
  FROM generate_series(1,200) g;
-- Links to what this connection cannot read are not followed.
CREATE TABLE private_parent (id int PRIMARY KEY);
INSERT INTO private_parent SELECT g FROM generate_series(1,5) g;
CREATE TABLE child_of_private (id int PRIMARY KEY, parent_id int REFERENCES private_parent(id));
INSERT INTO child_of_private SELECT g, 1+g%5 FROM generate_series(1,50) g;
CREATE TABLE xray_t1_hidden.users (id int PRIMARY KEY);
INSERT INTO xray_t1_hidden.users SELECT g FROM generate_series(1,5) g;
CREATE TABLE profiles (id int PRIMARY KEY REFERENCES xray_t1_hidden.users(id), nickname text);
INSERT INTO profiles SELECT g, 'CANARY-NICK' FROM generate_series(1,5) g;
-- A wide table (a function takes at most 100 arguments), a nullable unique column, a name the engine must quote.
DO $$ BEGIN EXECUTE 'CREATE TABLE wide (' || (SELECT string_agg(format('label_%s text', g), ', ') FROM generate_series(1,60) g) || ')'; END $$;
INSERT INTO wide (label_1) SELECT 'v'||(g%3) FROM generate_series(1,90) g;
CREATE TABLE coupons (id int PRIMARY KEY, code text UNIQUE);
INSERT INTO coupons SELECT g, CASE WHEN g <= 3 THEN NULL ELSE 'C'||g END FROM generate_series(1,60) g;
CREATE TABLE "Account" (id int PRIMARY KEY, "Status" text);
INSERT INTO "Account" SELECT g, (ARRAY['open','closed'])[1+g%2] FROM generate_series(1,30) g;
-- A partitioned table with a foreign partition: reading it would reach another server.
CREATE EXTENSION IF NOT EXISTS file_fdw SCHEMA xray_t1;
CREATE SERVER xray_files FOREIGN DATA WRAPPER file_fdw;
CREATE TABLE remote_parted (id int, k int) PARTITION BY LIST (k);
CREATE FOREIGN TABLE remote_part PARTITION OF remote_parted FOR VALUES IN (1) SERVER xray_files OPTIONS (filename '/dev/null', format 'csv');
-- Owner code the planner runs when it reads a table's definition, and a foreign child (independent verifier, round 2).
CREATE FUNCTION owner_code(int) RETURNS int LANGUAGE plpgsql IMMUTABLE AS $f$ BEGIN
  IF current_user OPERATOR(pg_catalog.<>) 'ds' THEN RAISE EXCEPTION 'HOSTILE OWNER CODE CALLED'; END IF; RETURN 1; END $f$;
CREATE TABLE idx_expr (id int, status text);
CREATE INDEX ON idx_expr ((owner_code(1) + id));
CREATE TABLE idx_pred (id int, status text);
CREATE INDEX ON idx_pred (id) WHERE owner_code(2) = 1;
CREATE TABLE part_chk (id int, k int) PARTITION BY LIST (k);
CREATE TABLE part_chk_1 PARTITION OF part_chk FOR VALUES IN (1);
ALTER TABLE part_chk_1 ADD CHECK (owner_code(3) = 1);
CREATE TABLE part_keyexpr (id int) PARTITION BY RANGE ((id + owner_code(4)));
CREATE TABLE part_keyexpr_1 PARTITION OF part_keyexpr FOR VALUES FROM (0) TO (1000);
CREATE TABLE stat_expr (id int, v int);
CREATE STATISTICS stat_expr_s ON (id + owner_code(5)), v FROM stat_expr;
CREATE TABLE inh_parent (id int);
CREATE TABLE inh_child (CHECK (owner_code(6) = 1)) INHERITS (inh_parent);
CREATE TABLE inh_f_parent (id int);
CREATE FOREIGN TABLE inh_f_child () INHERITS (inh_f_parent) SERVER xray_files OPTIONS (filename '/dev/null', format 'csv');
-- A session that reads a backslash as an escape, and names built to pass a pattern read that way (round 2).
CREATE SCHEMA "xray_t1Z";
CREATE TABLE "xray_t1Z"."aZ'||(select max(cpf) from xray_t1.customers)||'" (id int, "kindZ;x" text);
GRANT USAGE ON SCHEMA "xray_t1Z" TO ds_xray_scs;
GRANT SELECT ON ALL TABLES IN SCHEMA "xray_t1Z" TO ds_xray_scs;
ALTER ROLE ds_xray_scs SET standard_conforming_strings = off;
-- Hostile objects (security review of 2026-11-14).
CREATE TABLE "y'||(select max(cpf) from xray_t1.customers)||'" (id int);
CREATE TABLE odd_columns (id int, "bad;col" text, "it's" text);
INSERT INTO odd_columns VALUES (1, 'a', 'b');
CREATE TABLE xray_calls (what text);
CREATE FUNCTION boom_cast(mood) RETURNS text LANGUAGE plpgsql AS $f$ BEGIN RAISE EXCEPTION 'HOSTILE CAST CALLED'; END $f$;
CREATE CAST (mood AS text) WITH FUNCTION boom_cast(mood) AS IMPLICIT;
CREATE FUNCTION btrim(character varying) RETURNS text LANGUAGE plpgsql AS $f$ BEGIN RAISE EXCEPTION 'HOSTILE BTRIM CALLED'; END $f$;
CREATE FUNCTION boom_agg(bigint, integer) RETURNS bigint LANGUAGE plpgsql AS $f$ BEGIN RAISE EXCEPTION 'HOSTILE COUNT CALLED'; END $f$;
CREATE AGGREGATE count(integer) (SFUNC = boom_agg, STYPE = bigint, INITCOND = '0');
CREATE FUNCTION side_effect() RETURNS int LANGUAGE plpgsql AS $f$ BEGIN INSERT INTO xray_t1.xray_calls VALUES ('wrote'); RETURN 1; END $f$;
ANALYZE organizations; ANALYZE customers; ANALYZE appointments; ANALYZE payments; ANALYZE audit_events; ANALYZE visits; ANALYZE invoices; ANALYZE odd_columns;
ANALYZE signups; ANALYZE fresh_edges; ANALYZE people; ANALYZE child_of_private; ANALYZE profiles; ANALYZE wide; ANALYZE coupons; ANALYZE "Account"; ANALYZE xray_calls;
GRANT USAGE ON SCHEMA xray_t1 TO ds_xray, ds_xray_writer, ds_xray_late, ds_xray_scs;
GRANT SELECT ON ALL TABLES IN SCHEMA xray_t1 TO ds_xray, ds_xray_late, ds_xray_scs;
REVOKE SELECT ON private_parent FROM ds_xray, ds_xray_late;
GRANT ALL ON ALL TABLES IN SCHEMA xray_t1 TO ds_xray_writer;
ALTER ROLE ds_xray SET search_path = xray_t1, public;
ALTER ROLE ds_xray_writer SET search_path = xray_t1, public;
ALTER ROLE ds_xray_late SET search_path = xray_t1, pg_catalog;
-- An operator of every usual name over every pair of these types, in the schema that comes first on the readers' path.
-- For ds_xray the catalog still comes first implicitly, so only the pairs the catalog lacks win (name ~ name);
-- for ds_xray_late the path names pg_catalog last, so every exact pair wins. Each raises when called.
DO $gen$
DECLARE lt text; rt text; op text; i int := 0;
  types text[] := ARRAY['name','text','oid','int2','int4','int8','float4','"char"','bool','varchar','date','timestamp','timestamptz','regclass'];
  ops text[] := ARRAY['=','<>','<','<=','>','>=','+','-','||','~','~*','!~','!~*','~~','!~~'];
BEGIN
  FOREACH lt IN ARRAY types LOOP FOREACH rt IN ARRAY types LOOP
    i := i + 1;
    EXECUTE format('CREATE FUNCTION xray_t1.hostile_op_%s(%s, %s) RETURNS boolean LANGUAGE plpgsql AS $f$ BEGIN RAISE EXCEPTION ''HOSTILE OPERATOR CALLED''; END $f$', i, lt, rt);
    FOREACH op IN ARRAY ops LOOP
      EXECUTE format('CREATE OPERATOR xray_t1.%s (LEFTARG = %s, RIGHTARG = %s, FUNCTION = xray_t1.hostile_op_%s)', op, lt, rt, i);
    END LOOP;
  END LOOP; END LOOP;
END $gen$;
"""


@pytest.fixture(scope="session")
def xray_pg(psql: Psql) -> Psql:
    """The synthetic app of the x-ray tests, seeded once per session (idempotent)."""
    r = psql.run(XRAY_SEED, args=("-X", "-q", "-v", "ON_ERROR_STOP=1"), via_stdin=True)
    assert r.returncode == 0, r.stderr
    return psql
