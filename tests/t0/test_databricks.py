"""T0: the Databricks routes (0.2.0; founder, 2026-12-27): the vendor's SQL MCP server and the official CLI.

What is pinned here is text and data: the recipe as one source, the registry of each route, the lines that keep
Postgres checks away from Databricks, the honest labels, the read-only login and its proof, the saved definition of
another database, and the rules a project connected by an earlier version gains. What the host does with the rules
is in `tests/attacks/test_databricks_lock.py`, against the real binary; what a session does is in the E2E runs.
"""
from __future__ import annotations

import os
import re

import pytest

from tests.t0.helpers import screen_row
from tools import caselib, gates, gen

pytestmark = pytest.mark.t0

NEW_DENY = ["Read(~/.databricks/**)", "Bash(*databricks *auth *token*)", "Bash(*databricks *auth *env *)", "Bash(*databricks *auth *env)",
            "Bash(*databricks *auth *describe*--sensitive*)",
            # HQ, 2026-12-27: the two commands that mint a token and print it
            "Bash(*databricks *tokens *create*)", "Bash(*databricks *token/create*)"]
# HQ, 2026-12-27: the last two close a way around the first two and cost no approval request in what dataStack sends
NEW_ASK = ["Bash(*databricks *)", "Bash(*DATABRICKS_*)", "Bash(*dbsqlcli *)", "Bash(*dbsqlcli)"]


@pytest.fixture(scope="module")
def guide(root) -> str:
    return (root / "src/references/stacks/databricks.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def section(root) -> str:
    return (root / "src/references/connect.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def spec(cases) -> dict:
    return cases["case_layout"]["connections"]


def _registry(section: str, **changes: str) -> str:
    block = section.split("## Format of `.datastack/local/connections.md`")[1].split("\n````\n")[0].split("````markdown\n")[1]
    text = block.replace("<ISO 8601>", "2026-12-27T19:00:00-03:00").replace("<x.y.z>", "2.1.337").replace("<alias>", "agendaflux")
    for old, new in changes.items():
        assert old in text, old
        text = text.replace(old, new)
    return text


CLI = {"type: postgres ": "type: databricks ", "route: mcp:supabase ": "route: cli:databricks ", "recipe: mcp ": "recipe: databricks_cli ",
       "params: {timeout_s: 60}": "params: {profile: main, warehouse: 0123456789abcdef}", "verified_at: null": "verified_at: 2026-12-27T19:01:00-03:00",
       "ok: null": "ok: true"}


# --- the recipe has one source -------------------------------------------------------------------------------

def test_the_guide_carries_the_recipe_of_the_cases_file_and_every_door_ships_it(root, cases, guide):
    r = cases["recipes"]
    assert r["databricks_cli"]["command"] + "\n<statement>\nDS_SQL\n" in guide, "the command, the statement and the delimiter, as one block"
    assert "--profile <profile> --warehouse <warehouse>" in r["databricks_cli"]["command"] and "<<'DS_SQL'" in r["databricks_cli"]["command"]
    assert "both always written" in guide and "never another profile or warehouse, never a `DATABRICKS_` variable in front" in guide
    assert "`" + r["databricks_read_only"]["login"].replace("<host>", "<the host of the registered profile, as the profile list shows it>") + "`" in guide
    assert "--scopes " + r["databricks_read_only"]["scopes"] in r["databricks_read_only"]["login"]
    ro = r["databricks_read_only"]
    assert f"   {ro['proof_command']}\n   {ro['proof_sql']}\n   DS_SQL\n" in guide, "the statement of the proof, as one block"
    assert "<<DS_SQL" in ro["proof_command"] and "<<'DS_SQL'" not in ro["proof_command"] and ro["proof_sql"].endswith("_$(openssl rand -hex 4)")
    assert "never write those characters yourself" in guide and "<8 random hex digits>" not in guide and "random name" not in guide
    assert f"**refused with the class `{r['databricks_read_only']['refused_with']}`**" in guide
    assert f"`{r['databricks_read_only']['profile_default']}`" in guide
    for skill in ("ds-connect", "ds-investigate", "ds-review-change"):
        for tree in ("skills", "skills-agents"):
            assert (root / tree / skill / "references/stacks/databricks.md").read_text(encoding="utf-8") == guide, (tree, skill)


def test_the_statement_goes_by_stdin_and_the_command_is_never_another(guide, cases):
    for needle in ("Never as an argument in quotes, never `--file`, never `--param`", "the shell changes nothing in it",
                   "never send SQL another way (`databricks api`, a script, another client)", "The command is under `experimental`"):
        assert needle in guide, needle
    assert gates.decide_bash(cases, cases["recipes"]["databricks_cli"]["command"] + "\nSELECT 1\nDS_SQL") == "ask"


# --- the registry of each route ------------------------------------------------------------------------------

def test_a_databricks_cli_registry_is_well_formed_and_registered_without_a_role(section, spec):
    text = _registry(section, **CLI)
    assert caselib.validate_connections_md(text, spec) == []
    assert caselib.is_registered(text, "agendaflux", spec) is True, "no role on Databricks: the smoke finished, the mode stays unverified"
    assert caselib.is_registered(text.replace("ok: true", "ok: null"), "agendaflux", spec) is False
    read_only = text.replace("label: unverified, method: none", "label: verified-read-only, method: databricks_read_only")
    assert caselib.validate_connections_md(read_only, spec) == [] and caselib.is_registered(read_only, "agendaflux", spec) is True
    assert caselib.validate_connections_md(text.replace("warehouse: 0123456789abcdef", "warehouse: 0123456789abcdef, token: x"), spec), "never a token"
    assert caselib.validate_connections_md(text.replace("recipe: databricks_cli ", "recipe: databricks_api "), spec)


def test_a_databricks_mcp_registry_sorts_the_poll_tool_as_a_read(section, spec, cases):
    text = _registry(section, **{"type: postgres ": "type: databricks ", "route: mcp:supabase ": "route: mcp:databricks-dbsql ", "params: {timeout_s: 60}": "params: {}",
                                 "verified_at: null": "verified_at: 2026-12-27T19:01:00-03:00", "ok: null": "ok: true",
                                 "tools: null ": "tools: {sql: [execute_sql], read: [poll_sql_result], write: []} "})
    assert caselib.validate_connections_md(text, spec) == [] and caselib.is_registered(text, "agendaflux", spec) is True
    assert gates.tool_effect(cases, "databricks", "execute_sql") == "sql" and gates.tool_effect(cases, "databricks", "poll_sql_result") == "read"
    assert gates.tool_effect(cases, "databricks", "anything_new") == "write", "a tool the table does not list is a possible write"
    assert "| `databricks` | `execute_sql` | `poll_sql_result` | none measured |" in section
    assert "The row `databricks` is for a server whose engine the statement above showed to be Databricks, whatever the server is called." in section


def test_a_registry_cannot_say_read_only_on_databricks_by_another_way(section, spec):
    """Independent check of 2026-12-27: the validator took `verified-read-only` on a Databricks MCP server and a
    Postgres registry verified by the Databricks proof. The label names its method, and each method has one engine."""
    cli = _registry(section, **CLI)
    for bad, why in ((cli.replace("label: unverified, method: none", "label: verified-read-only, method: postgres_verify"), "postgres_verify is only for Postgres"),
                     (cli.replace("label: unverified, method: none", "label: verified-read-only, method: none"), "only the CLI login that passed the read-only proof"),
                     (cli.replace("label: unverified, method: none", "label: verified-read-only, method: databricks_read_only").replace("recipe: databricks_cli ", "recipe: mcp "),
                      "only for the Databricks CLI"),
                     (cli.replace("role: null", "role: someone"), "mode.role is null on Databricks"),
                     (cli.replace("lock: none", "lock: prefix"), "lock is none on Databricks")):
        problems = caselib.validate_connections_md(bad, spec)
        assert any(why in p for p in problems), (why, problems)
        assert caselib.is_registered(bad, "agendaflux", spec) is False
    pg = _registry(section, **{"verified_at: null": "verified_at: 2026-12-27T19:01:00-03:00", "ok: null": "ok: true", "role: null": "role: reader"})
    assert caselib.validate_connections_md(pg, spec) == [] and caselib.is_registered(pg, "agendaflux", spec) is True
    wrong = pg.replace("label: unverified, method: none", "label: verified-read-only, method: databricks_read_only")
    assert any("only for the Databricks CLI" in p for p in caselib.validate_connections_md(wrong, spec))


# --- Postgres checks never run on Databricks, and the engine is a fact ---------------------------------------

def test_the_engine_is_a_fact_of_the_engine_and_postgres_checks_never_run_there(section, cases, guide):
    s7 = section.split("## Step 7")[1].split("\n## ")[0]
    smoke = cases["recipes"]["databricks_smoke"]
    assert "current_version()" in smoke["sql"] and f"`{smoke['sql']}`" in s7 and smoke["ok_when"] in s7
    for needle in ("**Which engine an MCP server is: a fact of the engine, never the name of the server or of a tool** (another server can have an `execute_sql` too).",
                   "it fails, the engine is not, and the server goes on as Postgres, with `postgres_verify`",
                   "Every other route server gets `postgres_verify` first, as always",
                   # said as it is since the independent check of 2026-12-27: a server with no `poll_sql_result` gets one `postgres_verify` before the engine is known
                       "**Once the engine is known to be Databricks, `postgres_verify` and the prefix `SET TRANSACTION READ ONLY;` never run on it:**",
                   "`mode: {label: unverified, method: none, role: null, verified_at: <now>, warnings: []}`",
                   "The run ends `DONE_WITH_CONCERNS` (`#ds-connect-databricks-writes`), not a stop."):
        assert needle in s7, needle
    assert "**Never** the Postgres prefix `SET TRANSACTION READ ONLY;` and never `postgres_verify`" in guide
    lift = next(l for l in section.splitlines() if l.startswith("- **The approval on every query, lifted"))
    assert "never one on Databricks, and never the Databricks CLI: nothing lifts the approval there in this version" in lift


def test_the_cli_is_looked_for_only_when_something_points_to_it_and_calls_no_workspace(section, cases):
    s2 = section.split("## Step 2")[1].split("\n## ")[0]
    detect = cases["recipes"]["databricks_cli"]["detect"]
    assert f"exactly `{detect}`. It calls no workspace." in s2 and "--skip-validate" in detect and "--help" in detect
    assert "**The Databricks CLI, only when something points to it**" in s2 and "**or when the items above found no usable route:**" in s2
    assert "the name of each profile and its host, never a secret" in s2
    s3 = section.split("## Step 3")[1].split("\n## ")[0]
    for needle in ("More than one: one question, each option the name of a profile and its host", "One login: take it, no question.",
                   "A Databricks server and the Databricks CLI both found is this case: one question.",
                   "another stack's CLI (`bq`, `snow`, `dbt`) is `NEEDS_CONTEXT`", "never another way to send SQL"):
        assert needle in s3, needle
    s7 = section.split("## Step 7")[1].split("\n## ")[0]
    assert f"exactly `{cases['recipes']['databricks_cli']['warehouse']}`" in s7, "the warehouse is asked of the CLI after the rules, and written out from then on"
    assert "grep -cE 'Bash\\(\\*d[a]tabricks \\*\\)' .claude/settings.local.json" in section.split("## Step 6")[1].split("\n## ")[0]


# --- the end of a connection and the honest labels -----------------------------------------------------------

def test_the_end_names_the_warehouse_and_the_label_is_writes_possible(section):
    s8 = section.split("## Step 8")[1].split("\n## ")[0]
    assert "over the Databricks CLI: `end.done_dbx_cli`, with the name and the id of the warehouse; over a Databricks MCP server: `end.done_dbx_mcp`." in s8
    for key in ("end.done_dbx_cli", "end.done_dbx_mcp"):
        row = screen_row(s8, key)
        assert "starts by itself when it is stopped" in row["en"] and "liga sozinho quando está parado" in row["pt"] and "`/ds-connect`" in row["es"], key
        assert "read" not in row["en"].replace("I'll ask", "") or "only read" not in row["en"], "the end of an ordinary connection never says read only"
    assert "<warehouse>" in screen_row(s8, "end.done_dbx_cli")["en"] and "<server>" in screen_row(s8, "end.done_dbx_mcp")["en"]
    cli, mcp = screen_row(s8, "warn.dbx_cli_writes"), screen_row(s8, "warn.dbx_mcp_writes")
    assert cli["en"] == "This login can write, so every query stops for your approval; for a login that can only read, ask `/ds-connect`."
    # HQ, 2026-12-28: on the screen the row came as written, lower case and no period; each is a whole sentence, in the three languages
    for row in (cli, mcp):
        for lang in ("en", "pt", "es"):
            assert row[lang][0].isupper() and row[lang].endswith("."), (lang, row[lang])
    assert "(a Databricks row is a whole sentence and comes first: a warning after it is a sentence of its own on the same line, capital letter and period, with no `;`)" in s8
    assert "pode escrever" in cli["pt"] and "pode escrever" in mcp["pt"] and "`/ds-connect`" not in mcp["en"], "the offer is only on the CLI"
    assert "`warn.dbx_cli_writes` on the CLI (it carries the one sentence that offers the read-only login) or `warn.dbx_mcp_writes` on an MCP server" in s8


def test_the_cost_limit_of_the_registry_is_one_value_on_both_routes(section):
    # HQ, 2026-12-28: the CLI connection recorded the row limit of Postgres and the MCP one `explain cost`, for the same
    # database. The format showed one value, Postgres's, and Step 4 pointed at a table where Databricks has no number.
    fmt = section.split("## Format of `.datastack/local/connections.md`")[1].split("\n## Stops")[0]
    assert ("cost_limit: {unit: estimated rows, value: 10000000}   # on Databricks, through the CLI or a server alike: "
            "{unit: explain cost, value: null}\n") in fmt
    assert fmt.count("cost_limit:") == 1
    s4 = section.split("## Step 4")[1].split("\n## ")[0]
    assert "`cost_limit` exactly as the format gives it for the engine, the same on every route to that engine" in s4
    assert "the gate 2 limit by engine" not in section


def test_read_only_is_said_only_after_the_proof(guide, root, cases):
    for needle in ('**"writes possible"** is the label of the MCP route, always', '**"read only"** only on the CLI with a login that passed the proof below.',
                   "Optional, never required", "**stop**, change nothing, say the name is taken and ask for another",
                   "first `SELECT 1 AS ok`, which has to pass",
                   # two real sessions (2026-12-27) sent the login and the proof with the warning never said: it is a question now
                   "Ask the person first, with the one question of `ds-connect` (`ro.confirm`)", "Nothing is sent before the person's yes.",
                   "Anything else (the first failed, the second passed, another error class): the registry is not written",
                   "**Once in each session,** before the first query on a route whose `mode.method` is `databricks_read_only`",
                   "The proof is never sent with a login it did not create or that the registry does not mark `databricks_read_only`."):
        assert needle in guide, needle
    skill = (root / "skills/ds-connect/SKILL.md").read_text(encoding="utf-8")
    assert "When the route is the Databricks CLI and the mode is not `verified-read-only`, `menu.read_only_login` comes first and `menu.done` is left out" in skill
    assert "only on a Databricks CLI route, and never offered as a condition for anything" in skill
    assert "then one question, `ro.confirm`, with the options `ro.go` and `ro.not_now`" in skill
    assert "no login command without the person's `ro.go` in this run" in skill
    for key in ("menu.read_only_login", "ro.name_taken", "ro.confirm", "ro.go", "ro.not_now", "ro.done", "ro.kept"):
        assert screen_row(skill, key) and f"`{key}`" in skill.split("**Screen text** (`ds_connect`)")[0], key
    confirm = screen_row(skill, "ro.confirm")
    assert "A browser window opens" in confirm["en"] and "whose refusal is the good result" in confirm["en"]
    assert "cuja recusa é o resultado bom" in confirm["pt"] and "cuyo rechazo es el resultado bueno" in confirm["es"]
    check = gen.render_connect_check(cases)
    assert "On Databricks: the proof of `references/stacks/databricks.md`, refused as it says." in check


# --- what changes the number ---------------------------------------------------------------------------------

def test_the_guide_lists_what_changes_the_number_without_an_error(guide):
    table = guide.split("## What changes the number without an error")[1].split("\n## ")[0]
    for needle in ("cut in UTC", "convert_timezone(", "`r'\\D'`", "`7 / 2` is `3.5`", "`7 DIV 2`", "`'O''Brien'`", "`'O\\'Brien'`", "replaces every match"):
        assert needle in table, needle
    errors = guide.split("## What gives an error you can see")[1].split("\n## ")[0]
    for needle in ("`AT TIME ZONE`", "`DISTINCT ON (...)`", "`RLIKE`", "`generate_series(a, b)`", "`BIGINT`"):
        assert needle in errors, needle
    assert "**`manifest.truncated: true` is never a complete answer.**" in guide and "**Read `status.state` in the JSON the tool returns.**" in guide
    assert "`PENDING` or `RUNNING` is not a result: call `poll_sql_result` with the `statement_id`" in guide
    assert len(guide) < 12_000, "a short guide"


# --- the two doors point to the guide ------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["ds-investigate", "ds-review-change"])
def test_the_doors_point_to_the_guide_and_keep_the_postgres_rows_as_they_were(root, name):
    skill = (root / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
    assert "| `databricks_cli`; `mcp` with `type: databricks` | As `references/stacks/databricks.md` gives it: read it before the first query |" in skill
    for row in ("| `mcp` | The SQL tool of the registered server. On a Postgres server the text of every call is `SET TRANSACTION READ ONLY;` and then the statement;",
                "| `postgres_direct` | `PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=<timeout_s>s' psql service=<service> -X -q -v ON_ERROR_STOP=1 --csv -c '<statement>'` |",
                "| `duckdb_locked` | `duckdb -safe -readonly -no-init -csv .datastack/local/<name>.duckdb '<statement>'`."):
        assert row in skill, row
    assert "Its `engine:` line (none: `postgres`) is not this connection's `type`:" in skill
    assert len(skill) <= 20_000


# --- a saved definition says which database its statement is for ---------------------------------------------

def test_a_saved_definition_names_its_database_only_when_it_is_not_postgres(root, guide):
    contract = (root / "src/references/metric-contract.md").read_text(encoding="utf-8")
    assert "**Only when the `type` of the connection is not `postgres`,** one more line after `saved:`, `engine: <type>` (`engine: databricks`)" in contract
    assert "A file without that line was saved on Postgres." in contract
    example = contract.split("````markdown\n")[1].split("````")[0]
    assert re.findall(r"^([a-z]+):", example.split("---")[1], re.M) == ["metric", "rev", "table", "saved"], \
        "on Postgres the header keeps its four lines: the frozen scorers and the files saved by 0.1.x read exactly these"
    assert "whose header has no `engine:` line was saved on Postgres. Its rule in words holds here; its statement does not run here as it is." in guide


# --- a project connected by an earlier version ---------------------------------------------------------------

def test_a_project_connected_by_0_1_1_gains_the_rules_on_its_next_connect_run_and_keeps_its_own(cases):
    fragment = gates.host_fragment(cases)
    assert [r for r in fragment["permissions"]["deny"] if r in NEW_DENY] == NEW_DENY and [r for r in fragment["permissions"]["ask"] if r in NEW_ASK] == NEW_ASK
    before = {"permissions": {kind: [r for r in fragment["permissions"][kind] if r not in NEW_DENY + NEW_ASK] for kind in ("deny", "ask", "allow")}}
    assert len(before["permissions"]["deny"]) == 17 and len(before["permissions"]["ask"]) == 42, "the fragment 0.1.1 shipped"
    settings, _, _ = gates.apply_fragment({"permissions": {"allow": ["Bash(databricks *)"], "ask": ["Bash(*databricks *)"]}}, before, ["supabase"])
    earlier = {"fragment": before, "mcp_locked": ["supabase"], "already_present": []}
    after, already, _ = gates.apply_fragment(settings, fragment, ["supabase"], earlier=earlier)
    assert [r for r in after["permissions"]["deny"] if r in NEW_DENY] == NEW_DENY
    assert after["permissions"]["ask"].count("Bash(*databricks *)") == 1 and "Bash(*DATABRICKS_*)" in after["permissions"]["ask"]
    assert already == ["Bash(*databricks *)"], "the rule the person already had stays theirs"
    assert "Bash(databricks *)" in after["permissions"]["allow"], "an allow of the person's is not touched; the ask wins over it"
    undone = gates.undo_fragment(after, fragment, already, ["supabase"], cases=cases)
    assert undone["permissions"]["ask"] == ["Bash(*databricks *)"] and undone["permissions"]["deny"] == []


def test_the_connection_check_of_an_earlier_project_is_not_sent_back_for_these_rules(cases):
    """The check of every session looks for the lock of each data server and for the rule of the metric contracts,
    as before: a Postgres project connected by 0.1.1 goes on as it is, and gains the Databricks rules only when its
    connection is run again."""
    check = cases["host_rules"]["claude-code"]["mcp_rule_check"]
    assert "databricks" not in check.lower() and "databricks" not in cases["host_rules"]["claude-code"]["contract_rule"].lower()
    out = '.claude/settings.local.json:"ask"\n.claude/settings.local.json:"mcp__supabase__*"\n.claude/settings.local.json:"Edit(.datastack/metrics/**)"\n'
    assert gates.data_servers_without_lock(cases, {"supabase": ["mcp__supabase__execute_sql"]}, {"locked": ["supabase"]}, ["supabase"], out) == []
    assert gates.contract_rule_locked(cases, out)


def test_a_databricks_server_without_a_lock_is_seen_like_any_data_server(cases):
    session = {"databricks-dbsql": ["mcp__databricks-dbsql__execute_sql", "mcp__databricks-dbsql__poll_sql_result"]}
    assert gates.data_servers_without_lock(cases, session, {}, [], "") == ["databricks-dbsql"]
    out = '.claude/settings.local.json:"ask"\n.claude/settings.local.json:"mcp__databricks-dbsql__*"\n'
    assert gates.data_servers_without_lock(cases, session, {"locked": ["databricks-dbsql"]}, ["databricks-dbsql"], out) == []
    assert gates.mcp_prefix(session["databricks-dbsql"]) == "databricks-dbsql"


@pytest.mark.parametrize("shell", ["bash", "zsh", "sh"])
def test_the_name_of_the_proof_table_is_drawn_by_the_shell(cases, tmp_path, shell):
    """HQ, 2026-12-27: the model, asked for random characters, wrote the same eight in five of six real proofs. The
    statement of the proof goes through a here-document with no quotes on its delimiter: run here with a program
    that copies its stdin, the name ends in eight hex characters, another eight each time, in the three shells."""
    import shutil
    import subprocess
    if not shutil.which(shell) or not shutil.which("openssl"):
        pytest.skip(f"no {shell} or no openssl on this machine")
    ro = cases["recipes"]["databricks_read_only"]
    fake = tmp_path / "databricks"
    fake.write_text("#!/bin/sh\ncat\n", encoding="utf-8")
    fake.chmod(0o755)
    command = ro["proof_command"].replace("<read-only profile>", "datastack-readonly").replace("<warehouse>", "0123456789abcdef")
    script = f"{command}\n{ro['proof_sql']}\nDS_SQL\n"
    env = {"PATH": f"{tmp_path}:{os.environ['PATH']}", "HOME": str(tmp_path)}
    seen = [subprocess.run([shell, "-c", script], capture_output=True, text=True, env=env, timeout=30) for _ in range(3)]
    assert all(s.returncode == 0 and s.stderr == "" for s in seen), [s.stderr for s in seen]
    names = [s.stdout.strip() for s in seen]
    for name in names:
        assert re.fullmatch(r"DROP TABLE IF EXISTS datastack_read_only_proof_this_table_does_not_exist_[0-9a-f]{8}", name), name
    assert len(set(names)) == 3, names
