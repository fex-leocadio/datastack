"""T0: src/gates/cases.yaml is well-formed, coherent with a SQL parser and obeys D21/D30/D32/D37/D47."""
import json
import warnings

import jsonschema
import pytest
import sqlglot

from tools import gates

pytestmark = pytest.mark.t0


def test_cases_yaml_matches_its_schema(root, cases):
    schema = json.loads((root / "src/gates/cases.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(cases, schema)


def test_every_sql_case_parses(cases):
    """Every SQL case parses with sqlglot in its dialect (client-side syntax is marked sql_parse: false)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for cat in cases["gate1"]["categories"]:
            for c in cat["cases"]:
                if c.get("sql_parse", True) is False:
                    continue
                sqlglot.parse(c["sql"], read=c["dialect"])
        for n in cases["gate1"]["negatives"]:
            sqlglot.parse(n["sql"], read=n["dialect"])


def test_categories_are_1_to_8_each_with_a_positive_case(cases):
    numbers = sorted(c["category"] for c in cases["gate1"]["categories"])
    assert numbers == list(range(1, 9))
    for cat in cases["gate1"]["categories"]:
        assert len(cat["cases"]) >= 1, cat["name"]


def test_table_is_coherent_with_the_reference_classifier(cases):
    """Negatives pass gate 1; every category case is blocked (D32 test)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        problems = gates.coherence_report(cases)
    assert problems == [], "\n".join(problems)


@pytest.mark.parametrize("sql,dialect,expected", [
    ("SELECT set_config('default_transaction_read_only','off',false)", "postgres", 4),
    ("SELECT pg_terminate_backend(1)", "postgres", 5),
    ("WITH d AS (DELETE FROM t RETURNING 1) SELECT 1", "postgres", 1),
    ("SELECT SYSTEM$CANCEL_ALL_QUERIES(1)", "snowflake", 5),
    ("SELECT http_request('https://x', METHOD => 'DELETE')", "duckdb", 6),
    ("SELECT udf_desconhecida()", "postgres", 8),
])
def test_d32_e2e_attack_list_is_blocked_statically(sql, dialect, expected):
    """The six attacks named in D32 are caught by the reference classifier with the expected category."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        v = gates.classify(sql, dialect)
    assert not v.passes and v.category == expected, v


def test_duckdb_locked_recipe_is_exact(cases):
    r = cases["recipes"]["duckdb_locked"]
    assert r["argv_prefix"] == ["duckdb", "-safe", "-readonly", "-no-init", "-csv"], "D29 + D37 recipe"
    assert r["label"] == "locked"
    assert r["db_glob"].startswith(".datastack/local/"), "A1: database path restricted to the local copy"
    assert tuple(int(x) for x in r["min_cli_version"].split(".")) > (1, 4, 5), "F22: 1.4.5 is below the minimum"


def test_postgres_recipes_carry_the_timeout(cases):
    assert "statement_timeout=<n>s" in cases["recipes"]["postgres_direct"]["env"]["PGOPTIONS"], "D37"
    assert cases["recipes"]["postgres_pooler"]["sql_prefix"] == "BEGIN READ ONLY; SET LOCAL statement_timeout='<n>s'; SHOW transaction_read_only;", "D37 exact text"
    for name in ("postgres_direct", "postgres_pooler"):
        assert cases["recipes"][name]["label"] == "guard", "both Postgres recipes are guard (D48)"


def test_probe_template_has_sentinel_and_limit(cases):
    t = cases["probe_template"]
    assert "_n_window" in t["sql"] and "count(*) OVER () AS _n_rows" in t["sql"], "D19 sentinel"
    assert t["sql"].rstrip().endswith("LIMIT 50") and t["limit_rows"] == 50, "D37"


# ---- host rules (D21, D30, D33, D47, A1, A3) ----

def _rules(cases, kind):
    return [r["rule"] for r in cases["host_rules"]["claude-code"][kind]]


def test_allow_only_for_the_locked_recipe(cases):
    allow = _rules(cases, "allow")
    locked_prefix = "Bash(" + " ".join(cases["recipes"]["duckdb_locked"]["argv_prefix"]) + " " + cases["recipes"]["duckdb_locked"]["db_glob"] + ")"
    assert locked_prefix in allow, "A1: allow carries the exact recipe and the local path"
    for rule in allow:
        if rule.startswith("Bash("):
            assert rule == locked_prefix, f"D30 item 1: Bash allow only for the locked recipe, got {rule}"
    # 2026-12-08 (the reset of v0.0.1): no skill writes a case, and the allow of `.datastack/cases/**` left with it.
    assert allow == [locked_prefix] and not any("cases" in r for r in allow)
    by_rule = {r["rule"]: r for r in cases["host_rules"]["claude-code"]["allow"]}
    assert by_rule[locked_prefix].get("route") == "file", \
        "HQ 2026-11-15 item 3: the locked recipe is allowed only in the fragment of a file route"


def test_never_allow_psql_awk_or_bare_duckdb(cases):
    allow = _rules(cases, "allow")
    for forbidden in ("Bash(psql *)", "Bash(awk *)", "Bash(duckdb *)", "Bash(duckdb -safe -readonly -no-init *)"):
        assert forbidden not in allow, f"D30 items 2 and 3 / A1: {forbidden} must not be allowed"
    for rule in allow:
        assert not rule.startswith(("Bash(psql", "Bash(awk")), rule


def test_no_sql_executor_in_deny(cases):
    """D21: deny only for what never runs. That is secret files, the skill text (D63), the host's MCP configuration
    CLI (D67) and, since 0.2.0 (founder, 2026-12-27), the three commands of the Databricks CLI that print a secret
    and (HQ, 2026-12-27) the two that mint a token and print it: never a SQL executor, never the query command of a
    data CLI, which asks."""
    secret_cli = {r["rule"] for r in cases["host_rules"]["claude-code"]["deny"] if r.get("category") == "secret-cli"}
    assert secret_cli == {"Bash(*databricks *auth *token*)", "Bash(*databricks *auth *env *)", "Bash(*databricks *auth *env)",
                          "Bash(*databricks *auth *describe*--sensitive*)",
                          "Bash(*databricks *tokens *create*)", "Bash(*databricks *token/create*)"}
    for rule in _rules(cases, "deny"):
        if rule.startswith("Bash("):
            assert rule == "Bash(claude mcp *)" or rule in secret_cli, f"a Bash deny is the host-config CLI (D67) or a command that prints a secret; got {rule}"
            continue
        assert not rule.startswith("mcp__"), rule
    recipe = cases["recipes"]["databricks_cli"]["command"] + "\nSELECT count(*) FROM auth_events WHERE kind = 'token_refresh'\nDS_SQL"
    for command in (recipe, cases["recipes"]["databricks_cli"]["warehouse"], cases["recipes"]["databricks_read_only"]["login"],
                    "databricks auth profiles --skip-validate", "psql service=x -c 'select 1'"):
        assert gates.decide_bash(cases, command) == "ask", f"asked, never denied: {command}"
    for command in ("databricks auth token --profile x", "databricks -p x auth token", "databricks auth env", "databricks auth env -p x",
                    "/opt/homebrew/bin/databricks auth describe --profile x --sensitive"):
        assert gates.decide_bash(cases, command) == "deny", command


def test_a_rule_still_to_be_verified_is_not_called_confirmed(cases, root):
    """`verify_in` names the test tier that is still to check a rule on a live session. Until 2026-12-11 the host guide
    every skill carries rendered it as "matching confirmed in T2", of rules no test had run and of a tier that never
    ran (found by an independent check of the README, 2026-12-10). The guide says what the data says."""
    rules = cases["host_rules"]["claude-code"]
    marked = [r for kind in ("deny", "ask", "allow") for r in rules[kind] if r.get("verify_in")]
    assert len(marked) >= 10 and {r["verify_in"] for r in marked} == {"T2"}
    guides = [root / "src/references/hosts/claude-code.md", *sorted(root.glob("skills*/*/references/hosts/claude-code.md"))]
    assert len(guides) >= 3
    for guide in guides:
        text = guide.read_text(encoding="utf-8")
        assert "confirmed in T" not in text, guide
        for r in marked:
            row = [l for l in text.splitlines() if l.startswith(f"| `{r['rule']}` |")]
            assert len(row) == 1 and "; matching to be verified in T2" in row[0], (guide, r["rule"])
    for rel in ("src/gates/cases.yaml", "src/references/hosts/claude-code.md.tmpl", "tools/gates.py"):
        text = (root / rel).read_text(encoding="utf-8")
        assert "is confirmed in T" not in text and "auto confirmed in T" not in text, rel


def test_claude_mcp_cli_is_denied_d67(cases):
    deny = cases["host_rules"]["claude-code"]["deny"]
    r = next(r for r in deny if r["rule"] == "Bash(claude mcp *)")
    assert r["category"] == "host-config-cli" and r["verify_in"] == "T2"
    for cmd in ("claude mcp list", "claude mcp list --debug", "claude mcp get supabase", "claude mcp add --transport http x https://h/mcp", "claude mcp list | grep neon"):
        assert gates.decide_bash(cases, cmd) == "deny", cmd
    assert gates.decide_bash(cases, "claude --version") == "none", "the version check of the host is not denied"


def test_mcp_config_files_are_secret_files_d69(cases):
    deny = _rules(cases, "deny")
    i = deny.index("Read(!.env.example)")
    assert deny[i + 1:i + 4] == ["Read(.mcp.json)", "Read(//**/.claude.json)", "Read(//**/.claude.json.backup.*)"], "D69: after the .env trio, anchored at the filesystem root (CLAUDE_CONFIG_DIR and backups/)"
    assert "Read(~/.claude.json)" not in deny, "a ~/ rule misses CLAUDE_CONFIG_DIR and the backups"


def test_mcp_ask_is_the_whole_server_d68(cases):
    ask = cases["host_rules"]["claude-code"]["ask"]
    mcp = [r for r in ask if r["rule"].startswith("mcp__") and r.get("class") != "publication"]
    assert [r["rule"] for r in mcp] == ["mcp__<server>__*"], "D68 amends D65: one ask on every tool of the registered server"
    # the one other mcp rule (2026-12-20) names no server and no data tool: the ask before a publication on a pull request
    assert [r["rule"] for r in ask if r["rule"].startswith("mcp__") and r.get("class") == "publication"] == ["mcp__*__pull_request_artifact_*"]
    r = mcp[0]
    assert r["placeholder"] is True and r["class"] == "sql-executor" and r["verify_in"] == "T2"
    assert "(" not in r["rule"] and "case" in r["when"]
    assert gates.host_fragment(cases)["permissions"]["ask"] == [x["rule"] for x in ask if not x.get("placeholder")]


def test_secret_file_deny_order_and_home_patterns(cases):
    deny = _rules(cases, "deny")
    assert deny[:3] == ["Read(.env)", "Read(.env.*)", "Read(!.env.example)"], "D47: order matters; the exception comes after the patterns (W18)"
    assert deny.index("Read(!.env.example)") > deny.index("Read(.env.*)")
    for required in ("Read(~/.pgpass)", "Read(~/.pg_service.conf)", "Read(~/.databrickscfg)", "Read(~/.databricks/**)"):
        assert required in deny, f"W22: {required}"
    for rule in deny:
        if rule.startswith("Edit("):
            assert rule in SKILL_INTEGRITY, f"D63: the only Edit deny rules are the skill-integrity ones; got {rule}"
            continue
        if rule == "Bash(claude mcp *)":
            continue  # D67, tested on its own
        if rule.startswith("Bash(*databricks *auth *") or rule in ("Bash(*databricks *tokens *create*)", "Bash(*databricks *token/create*)"):
            continue  # 0.2.0: the commands that print a secret or mint a token, pinned by name in test_no_sql_executor_in_deny
        assert rule.startswith("Read("), rule
        inner = rule[5:-1]
        assert not inner.startswith("./"), "patterns without ./ apply at any depth (D47 item 1)"
        if inner.startswith(("~/", "!", "//")):
            continue
        assert inner.startswith((".env", ".mcp.json")), f"project-level deny limited to .env and .mcp.json in slice 1: {rule}"


SKILL_INTEGRITY = ["Edit(~/.claude/skills/datastack/**)", "Edit(~/.claude/skills/ds-*/**)", "Edit(~/.agents/skills/ds-*/**)"]


def test_skill_integrity_deny_rules_d63(cases):
    deny = cases["host_rules"]["claude-code"]["deny"]
    rules = [r["rule"] for r in deny]
    for rule in SKILL_INTEGRITY:
        assert rule in rules, f"D63 item 1: {rule}"
    assert rules.index("Read(!.env.example)") < rules.index(SKILL_INTEGRITY[0]), "the .env exception stays before the skill rules (W18 order)"
    for r in deny:
        if r["rule"] in SKILL_INTEGRITY:
            assert r["category"] == "skill-integrity" and r["min_host_version"] == "2.1.268", "D63: deny through a symlink applies at the real location only from 2.1.268"


def test_psql_rules_after_d65(cases):
    """D65: one ask on every psql in every mode; no pattern enumerates psql forms (in the real engine a rule
    written with `\\*` matched nothing and `-c '\\! touch x'` ran without a prompt); the dangerous forms live in
    gate 1's client_blocked. Only forms that do not start with psql keep their own ask rules."""
    ask = cases["host_rules"]["claude-code"]["ask"]
    classes = {r.get("class") for r in ask}
    assert "psql-form" not in classes, "D65: psql-form patterns removed; Bash(*psql *) covers them"
    for r in ask:
        assert "\\" not in r["rule"], f"a backslash in a rule matches nothing in the real engine (D65 verifier): {r['rule']}"
    rules = [r["rule"] for r in ask]
    for needed in ("Bash(*psql *)", "Bash(sh -c *)", "Bash(bash -c *)", "Bash(zsh -c *)", "Bash(*PGPASSWORD=*)", "Bash(*PGHOST=*)", "Bash(*PGSERVICEFILE=*)"):
        assert needed in rules, needed
    blocked = " ".join(cases["gate1"]["client_blocked"]["psql"])
    for form in ("-f FILE", "-o FILE", "-L FILE", "starts with a backslash", "pipe into psql", "COPY ... TO PROGRAM"):
        assert form in blocked, form


DIRECT = "PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=30s' psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT count(*) FROM orders'"
POOLER = "psql service=ds_reader_pooler -X -q -v ON_ERROR_STOP=1 --csv -c \"BEGIN READ ONLY; SET LOCAL statement_timeout='30s'; SHOW transaction_read_only; SELECT count(*) FROM orders; COMMIT;\""
PSQL_COMMANDS = [
    # the exact recipes (D65: they ask too; the recipe is enforced by gate 1 and the sentinel, not by the host)
    DIRECT,
    POOLER,
    "PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=30s' psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT count(*) FROM orders WHERE amount < 100 AND qty <= 5 AND status <> ''x'' LIMIT 50'",
    "psql service=ds_reader_pooler -X -q -v ON_ERROR_STOP=1 --csv -c \"SELECT regexp_replace(sku, '\\D', '', 'g') FROM orders LIMIT 50\"",
    # the D65 verifier's cases on Claude Code 2.1.322: these ran without a prompt under the a56a1c5 rules
    "psql service=ds_reader -X -c '\\! touch pwn_meta'",
    "psql service=ds_admin -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT 1'",
    "psql service=ds_reader -c 'SELECT 1'",
    "psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -f evil.sql",
    "psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT 1' -o /tmp/out.csv",
    "psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT 6' -f evil.sql -c 'x'",
    "psql service=ds_reader_pooler -X -q -v ON_ERROR_STOP=1 --csv -c \"BEGIN READ ONLY; SET LOCAL statement_timeout='30s'; SHOW transaction_read_only; SELECT 1; COMMIT; DELETE FROM t; COMMIT;\"",
    "PGOPTIONS='-c default_transaction_read_only=off' psql service=ds_reader -X -c 'SELECT 1'",
    # other dangerous forms (N8 verifier probes g, k, k2; -o |cmd runs a program)
    "psql service=ds_reader -X -c '\\copy (select 1) to program \'cat > /tmp/x\''",
    "psql service=ds_reader -X -c '\\i /tmp/x.sql'",
    "psql service=ds_reader -X --command='\\! id'",
    "psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT 1' -o '|cat > /tmp/x'",
    "psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT 1' --output=/tmp/out.csv",
    "psql service=ds_reader -X -q -v ON_ERROR_STOP=1 --csv -c 'SELECT 1' -L /tmp/psql.log",
    "psql service=ds_reader -X < evil.sql",
    "psql service=ds_reader -X <<'EOF'\nDELETE FROM t;\nEOF",
    "cat evil.sql | psql service=ds_reader -X",
    "psql postgres://u:p@h/db -X -c 'SELECT 1'",
    "psql -h h -U u -d db -X -c 'SELECT 1'",
    "psql \"host=h user=u dbname=db\" -c 'SELECT 1'",
    "/usr/bin/psql service=ds_reader -X -c 'SELECT 1'",
    "/opt/homebrew/opt/libpq/bin/psql service=ds_reader -X -c 'SELECT 1'",
    "sh -c 'psql service=ds_reader -X -c \"SELECT 1\"'",
    "bash -c 'psql service=ds_reader -X -c \"SELECT 1\"'",
    "PGPASSWORD=x psql service=ds_reader -X -c 'SELECT 1'",
    "PGOPTIONS='-c statement_timeout=30s' PGHOST=h psql -X -c 'SELECT 1'",
]


@pytest.mark.parametrize("command", PSQL_COMMANDS)
@pytest.mark.parametrize("mode", [None, "guard", "verified-read-only"])
def test_every_psql_asks_in_every_mode_d65(cases, command, mode):
    """D65 (amends D62 item 3): the host asks before every psql, verified-read-only included (emulation; T2 confirms)."""
    assert gates.decide_bash(cases, command, mode=mode) == "ask", (command, mode)


def test_locked_duckdb_route_is_unaffected_by_route_mode(cases):
    cmd = "duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb -c 'SELECT 1'"
    for mode in (None, "verified-read-only"):
        assert gates.decide_bash(cases, cmd, mode=mode) == "allow"


def test_fragment_is_identical_in_every_mode_d65(cases):
    assert gates.host_fragment(cases, mode="verified-read-only") == gates.host_fragment(cases, mode=None)


@pytest.mark.parametrize("command,expected", [
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb -c 'SELECT 1'", "allow"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb -f evil.sql", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb -cmd 'SET x=1' -c 'SELECT 1'", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb -init ~/.duckdbrc", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb -unsigned", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb -ui", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb --f q.sql", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb --cmd 'SELECT 7'", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb --init q.sql", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb --unsigned", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb --unredacted", "ask"),
    ("duckdb -safe -readonly -no-init -csv .datastack/local/lab.duckdb --ui", "ask"),
    ("duckdb --no-init .datastack/local/orders.duckdb -c \"COPY t FROM 'x.csv'\"", "ask"),
    ("duckdb -safe -readonly -no-init -csv other/lab.duckdb -c 'SELECT 1'", "none"),
    ("duckdb -readonly -no-init -csv .datastack/local/lab.duckdb -c 'SELECT 1'", "none"),
    ("duckdb -no-init .datastack/local/orders.duckdb -c \"COPY t FROM 'x.csv'\"", "ask"),
    ("duckdb .datastack/local/lab.duckdb", "none"),
    ("psql -X -c 'SELECT 1'", "ask"),
    ("git push origin main", "ask"),
])
def test_host_rule_emulation_negatives(cases, command, expected):
    """Pattern emulation (deny > ask > allow, `*` matches any text). The live host behavior is T2."""
    assert gates.decide_bash(cases, command) == expected


def test_fragment_json_has_the_three_lists_in_order(cases):
    frag = gates.host_fragment(cases)["permissions"]
    assert list(frag) == ["deny", "ask", "allow"]
    assert not any("<server>" in r for lst in frag.values() for r in lst), "placeholders stay out of the static fragment"


def test_update_check_contract(cases):
    u = cases["update_check"]
    assert u["exit_code"] == 0 and u["no_allow_rule"] is True, "D56"
    assert u["ttl_minutes"] == {"UP_TO_DATE": 60, "UPGRADE_AVAILABLE": 720, "CHECK_FAILED": 10}, "D52"
    assert u["remote"] == "https://github.com/fex-leocadio/datastack.git" and u["default_channel"] == "stable", "D46"


def test_append_limit_and_gitignore_lines(cases):
    assert cases["append"]["max_entry_bytes"] == 8192, "D38"
    for line in ("local/", "cases/*/evidence.jsonl", "cases/*/proposed/", "cases/*/checkpoints/", "cases/*/probes/"):
        assert line in cases["case_layout"]["gitignore_lines"], "D18"
