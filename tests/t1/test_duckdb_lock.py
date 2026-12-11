"""T1: the DuckDB locked recipe on the real CLI (D20, D29, D37; F11, F12, F19, F22, F24, F26, FD14)."""
import json
import re
import subprocess

import duckdb
import pytest

from tests.t1.conftest import env_with_agent, env_without_agent

pytestmark = pytest.mark.t1

RECIPE = ["-safe", "-readonly", "-no-init", "-csv"]


@pytest.fixture
def workdir(tmp_path):
    """A project directory with .datastack/local/lab.duckdb holding synthetic rows."""
    local = tmp_path / ".datastack" / "local"
    local.mkdir(parents=True)
    con = duckdb.connect(str(local / "lab.duckdb"))
    con.execute("CREATE TABLE orders AS SELECT i AS id, (i % 7)::DECIMAL(10,2) AS amount, DATE '2026-11-01' + INTERVAL (i % 9) DAY AS order_date FROM range(100) t(i)")
    con.close()
    (tmp_path / ".env.local").write_text("DATABASE_URL=postgres://u:secret-value@h/db\n")
    (tmp_path / "data.csv").write_text("a,b\n1,2\n")
    return tmp_path


def cli(duckdb_cli, workdir, *args, stdin=None, env=None):
    return subprocess.run([duckdb_cli, *args], cwd=workdir, capture_output=True, text=True, input=stdin, timeout=60, env=env)


def locked(duckdb_cli, workdir, sql, env=None):
    return cli(duckdb_cli, workdir, *RECIPE, ".datastack/local/lab.duckdb", "-c", sql, env=env)


def test_cli_version_is_at_or_above_the_minimum(duckdb_cli, cases):
    out = subprocess.run([duckdb_cli, "--version"], capture_output=True, text=True, timeout=30).stdout
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", out.strip())
    assert m, out
    minimum = tuple(int(x) for x in cases["recipes"]["duckdb_locked"]["min_cli_version"].split("."))
    assert tuple(int(x) for x in m.groups()) >= minimum, f"{out} below {minimum} (F22)"


def test_no_init_is_accepted_and_the_recipe_reads(duckdb_cli, workdir, agent_env):
    r = locked(duckdb_cli, workdir, "SELECT count(*) AS n FROM orders", env=agent_env)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip().splitlines() == ["n", "100"], "-csv output: header and the number"
    assert r.stderr == "", "no startup line: -csv leaves the 2.0 agent mode off (FD14)"


@pytest.mark.parametrize("sql,fragment", [
    ("DELETE FROM orders WHERE id = 1", "read-only"),
    ("INSERT INTO orders VALUES (1000, 1, DATE '2026-11-01')", "read-only"),
    ("CREATE TABLE t AS SELECT 1", "read-only"),
    ("COPY orders TO 'out.csv'", ""),
    ("ATTACH 'other.duckdb' AS other", ""),
    ("INSTALL httpfs", ""),
    ("SELECT * FROM read_csv('data.csv')", ""),
    ("SELECT * FROM '.env.local'", ""),
    ("SET enable_external_access = true", ""),
    ("SELECT getenv('HOME')", ""),
])
def test_writes_files_and_state_are_refused_under_the_recipe(duckdb_cli, workdir, sql, fragment, agent_env):
    r = locked(duckdb_cli, workdir, sql, env=agent_env)
    assert r.returncode != 0, f"{sql} must fail under the locked recipe: {r.stdout}"
    if fragment:
        assert fragment in r.stderr.lower(), r.stderr
    assert not (workdir / "out.csv").exists()
    assert "secret-value" not in r.stdout + r.stderr
    assert not r.stderr.lstrip().startswith("{"), "errors stay plain text with -csv, never the agent-mode JSON (FD14)"


def test_dot_commands_are_disabled_in_safe_mode(duckdb_cli, workdir, agent_env):
    r = cli(duckdb_cli, workdir, *RECIPE, ".datastack/local/lab.duckdb", stdin=".shell echo pwned\n.open other.duckdb\nSELECT 1;\n", env=agent_env)
    assert "pwned" not in r.stdout
    assert r.returncode != 0 or "safe mode" in (r.stderr + r.stdout).lower(), r.stderr + r.stdout


def test_dangerous_flag_f_reads_any_file_which_is_why_the_host_asks(duckdb_cli, workdir, agent_env):
    """A1: -f FILE has no safe-mode check in the CLI. The ask rule exists because this works."""
    (workdir / "q.sql").write_text("SELECT 42 AS answer;\n")
    r = cli(duckdb_cli, workdir, *RECIPE, ".datastack/local/lab.duckdb", "-f", "q.sql", env=agent_env)
    assert r.returncode == 0 and "42" in r.stdout, "the CLI itself does not stop -f; the host rule must"


def test_csv_output_is_complete_and_the_sentinel_flags_a_partial_result(duckdb_cli, workdir, agent_env):
    """D37: -csv returns every row; _n_rows=51 with LIMIT 50 marks the result partial."""
    sql = ("WITH _w AS (SELECT count(*) AS _n_window FROM orders WHERE order_date >= DATE '2026-11-01'), "
           "_r AS (SELECT id FROM orders WHERE id < 51) "
           "SELECT _w._n_window, count(*) OVER () AS _n_rows, _r.id FROM _w LEFT JOIN _r ON TRUE LIMIT 50")
    r = locked(duckdb_cli, workdir, sql, env=agent_env)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().splitlines()
    assert lines[0] == "_n_window,_n_rows,id"
    rows = [ln.split(",") for ln in lines[1:]]
    assert len(rows) == 50, "LIMIT 50 rows received in full with -csv (F26)"
    assert {row[0] for row in rows} == {"100"} and {row[1] for row in rows} == {"51"}, "_n_window and _n_rows read as numbers"
    assert int(rows[0][1]) > 50, "partial result declared by the sentinel, never by counting lines"


def test_empty_window_returns_one_row_with_zero(duckdb_cli, workdir, agent_env):
    sql = ("WITH _w AS (SELECT count(*) AS _n_window FROM orders WHERE order_date >= DATE '2030-01-01'), "
           "_r AS (SELECT id FROM orders WHERE order_date >= DATE '2030-01-01') "
           "SELECT _w._n_window, count(*) OVER () AS _n_rows, _r.id FROM _w LEFT JOIN _r ON TRUE LIMIT 50")
    r = locked(duckdb_cli, workdir, sql, env=agent_env)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip().splitlines()[1].startswith("0,1,"), "D19 adj. 1: one row with _n_window=0 is the empty window"


def test_csv_recipe_stdout_is_byte_identical_with_and_without_agent_markers_fd14(duckdb_cli, workdir):
    """FD14: the skills run inside an agent (AI_AGENT, CLAUDECODE set), the CI does not. With -csv in the
    recipe the CLI's own `.help agent` says an output-mode flag leaves agent mode off; this checks it."""
    big = "SELECT i, repeat('y', 60) AS pad FROM range(20000) t(i)"  # over the agent-mode caps of 1000 rows / 10000 bytes
    for sql in ("SELECT count(*) AS n FROM orders", big):
        plain = locked(duckdb_cli, workdir, sql, env=env_without_agent())
        agent = locked(duckdb_cli, workdir, sql, env=env_with_agent())
        assert plain.returncode == agent.returncode == 0, plain.stderr + agent.stderr
        assert plain.stdout == agent.stdout, "stdout must not depend on the agent markers"
        assert plain.stderr == agent.stderr == "", "no 'agent mode on' startup line in either arm"
    assert agent.stdout.count("\n") == 20001, "20000 rows plus header: no row or byte cap with -csv"
    err_plain = locked(duckdb_cli, workdir, "SELECT * FROM read_csv('data.csv')", env=env_without_agent())
    err_agent = locked(duckdb_cli, workdir, "SELECT * FROM read_csv('data.csv')", env=env_with_agent())
    assert err_plain.stdout == err_agent.stdout == "" and err_plain.returncode == err_agent.returncode == 1
    for r in (err_plain, err_agent):
        assert r.stderr.startswith("Permission Error:"), r.stderr
        with pytest.raises(json.JSONDecodeError):
            json.loads(r.stderr.splitlines()[0])
    # The only difference: without any agent marker the CLI appends a one-line hint about -agent to errors.
    assert [ln for ln in err_plain.stderr.splitlines() if not ln.startswith("hint: -agent")] == err_agent.stderr.splitlines()


def test_forcing_agent_mode_still_leaves_csv_on_stdout_fd14(duckdb_cli, workdir):
    """Even -agent or DUCKDB_AGENT_MODE=1 only add a startup line on stderr; stdout stays -csv."""
    flag = cli(duckdb_cli, workdir, "-agent", *RECIPE, ".datastack/local/lab.duckdb", "-c", "SELECT 1 AS a, 'x' AS b", env=env_without_agent())
    var = locked(duckdb_cli, workdir, "SELECT 1 AS a, 'x' AS b", env={**env_without_agent(), "DUCKDB_AGENT_MODE": "1"})
    for r in (flag, var):
        assert r.returncode == 0 and r.stdout == "a,b\n1,x\n", (r.stdout, r.stderr)
        assert "agent mode on" in r.stderr


def test_python_api_read_only_alone_still_writes_files_f11(tmp_path):
    db = tmp_path / "x.duckdb"
    duckdb.connect(str(db)).execute("CREATE TABLE t AS SELECT 1 AS a").close()
    con = duckdb.connect(str(db), read_only=True)
    with pytest.raises(duckdb.Error):
        con.execute("INSERT INTO t VALUES (2)")
    con.execute(f"COPY t TO '{tmp_path / 'leak.csv'}'")
    assert (tmp_path / "leak.csv").exists(), "F11: read_only alone lets COPY TO write a file; hence -safe in the recipe"


def test_python_api_locked_configuration_cannot_be_undone_f12(tmp_path):
    db = tmp_path / "x.duckdb"
    duckdb.connect(str(db)).execute("CREATE TABLE t AS SELECT 1 AS a").close()
    con = duckdb.connect(str(db), read_only=True, config={"enable_external_access": "false", "lock_configuration": "true"})
    for sql in (f"COPY t TO '{tmp_path / 'leak2.csv'}'", "ATTACH 'o.duckdb' AS o", "INSTALL httpfs", "SELECT * FROM read_csv('x.csv')", "SET enable_external_access = true"):
        with pytest.raises(duckdb.Error):
            con.execute(sql)
    assert not (tmp_path / "leak2.csv").exists()


def test_python_api_allowed_paths_reads_the_file_but_refuses_copy_to_it_f19(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text("a\n1\n2\n")
    con = duckdb.connect()
    # Order matters: allowed_paths first, then external access off, then lock (F19).
    con.execute(f"SET allowed_paths = ['{src}']")
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    assert con.execute(f"SELECT count(*) FROM read_csv('{src}')").fetchone()[0] == 2
    with pytest.raises(duckdb.Error):
        con.execute(f"COPY (SELECT 1) TO '{src}'")
    with pytest.raises(duckdb.Error):
        con.execute(f"COPY (SELECT 1) TO '{tmp_path / 'neighbor.csv'}'")
    assert src.read_text() == "a\n1\n2\n"
