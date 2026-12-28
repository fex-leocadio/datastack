"""T0: the ds-connect skill and the connect section every skill reuses (slice 1; D78).

Contracts from D16, D17, D21, D30, D47, D49, D62, D63, D65-D70, D78-D80, D86-D90 and the findings of
execution A (A1-A10). The skill and the section are Markdown; these tests pin the lines that can never
be missing or wrong, and the data and reference code below the skill (cases.yaml, caselib, gates).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys

import pytest

from tests.t0.helpers import make_checkout, run, screen_row
from tools import caselib, gates, gen

pytestmark = pytest.mark.t0

SKILL_DIR = gen.SKILLS / "ds-connect"
OLD_NAME = "ds-" + "setup"   # spelled apart so the repo-wide search below does not find this file
SECRET_PATHS = r"(?<![\w(])(\.env(?!\.example)|\.mcp\.json|\.claude\.json|pg_service\.conf|\.pgpass|profiles\.yml)"
READS_SECRET = re.compile(r"\b(cat|head|tail|sed|less|more|grep|jq|awk|source|python3?|node|perl|xargs|Read)\b[^|;\n]*" + SECRET_PATHS)
READERS = re.compile(r"\b(cat|head|tail|sed|less|more|grep|jq|awk|source|python3?|node|perl|xargs)\b|\bRead\b")
# A whole host rule literal and nothing else (no quote, backtick, newline or nested parenthesis inside).
RULE_LITERAL = re.compile(r"(?:Read|Edit|Bash|Write)\([^()\n`'\"]*\)")


@pytest.fixture(scope="module")
def skill() -> str:
    return (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def section() -> str:
    return (SKILL_DIR / "references" / "connect.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def body(skill, section) -> str:
    """What the agent follows on a first run: the skill body plus the connect section."""
    return gen.split_frontmatter(skill)[1] + "\n" + section


@pytest.fixture(scope="module")
def spec(cases) -> dict:
    return cases["case_layout"]["connections"]


def _step(text: str, n: int) -> str:
    return text.split(f"## Step {n}")[1].split("\n## ")[0]


def _code_spans(text: str) -> list[str]:
    fenced = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
    inline = re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S))
    return fenced + inline


# ---------------------------------------------------------------------------
# R1: rename, one section, reused by every door
# ---------------------------------------------------------------------------
def test_rendered_and_fresh(root, skill, section):
    assert (SKILL_DIR / "SKILL.md.tmpl").exists() and not (gen.SKILLS / OLD_NAME).exists()
    assert skill.startswith("---\nname: ds-connect\n") and gen.HEADER in skill
    fm, _ = gen.split_frontmatter(skill)
    assert list(fm) == ["name", "description", "license", "allowed-tools", "hooks"] and fm["license"] == "MIT"
    for trigger in ("connect my database", "reconfigure the connection", "switch database", "connection status", "never reads .env"):
        assert trigger in fm["description"], trigger
    assert len(skill.splitlines()) <= 500 and len(section.splitlines()) <= 500, "D17"
    assert gen.neutral_body_violations(skill) == [] and gen._neutral_violations_in(section) == [], "D16 adj. 4"
    assert section == (root / "src/references/connect.md").read_text(encoding="utf-8"), "copied verbatim from the one source"
    for ref in ("connect.md", "eyes.md", "hosts/claude-code.md", "stacks/postgres-managed.md", "stacks/files-duckdb.md"):
        assert (SKILL_DIR / "references" / ref).is_file(), ref


def test_no_old_name_outside_history(root):
    """Code, tests, cases.yaml, the core, setup, skills and troubleshooting never keep the old name; design docs and
    CLAUDE.md are history read through the general reading rule."""
    tops = ("src", "skills", "tools", "tests", "bin", ".github", "docs/troubleshooting.md", "docs/release-process.md", "setup")
    tracked = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", *tops], cwd=root, capture_output=True, text=True, check=True).stdout.split()
    hits = []
    for rel in tracked:
        try:
            text = (root / rel).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if rel != "tests/t0/test_ds_connect.py" and (OLD_NAME in text or "ds" + "_setup" in text):
            hits.append(rel)
    assert len(tracked) > 30 and hits == [], hits


def test_the_connection_check_is_inline_and_the_section_is_read_on_demand(skill, cases):
    check = gen.render_connect_check(cases)
    assert check in skill, "the skill carries the generated connection check"
    for field in cases["case_layout"]["connections"]["alias_required"]:
        assert f"`{field}`" in check, field
    assert "read `references/connect.md` and run it from its first step" in check
    assert "`mode.verified_at` is set, `smoke.ok` is `true`, and `mode` has the field `role`, which on a Postgres route holds a role name (`null` on every other route)" in check, \
        "HQ adjustment D: unfinished verification = not registered; a registry without the verified role runs the section again"


def test_every_door_must_carry_the_connection_check(cases):
    """D78: a template that uses the eyes and lacks <!-- ds:connect --> does not render."""
    eyes = (gen.REFERENCES / "eyes.md").read_text(encoding="utf-8")
    nucleus = gen.render_nucleus(cases, eyes)
    bad = "---\nname: ds-x\ndescription: d\nlicense: MIT\nds_uses_eyes: true\n---\n<!-- ds:nucleus -->\nbody\n<!-- ds:checklist -->\n"
    with pytest.raises(gen.GenError, match="ds:connect"):
        gen.render_skill(bad, nucleus, "", gen.render_connect_check(cases))
    good = bad.replace("body", "<!-- ds:connect -->\nbody")
    text, _ = gen.render_skill(good, nucleus, "", gen.render_connect_check(cases))
    assert "## Connection (first, before any question; D78, D90, D95)" in text


def test_fixture_door_reuses_the_same_section(fixtures, tmp_path, root):
    """The reuse the ds-discovery session relies on: any door rendered by the generator gets the check and the section."""
    gen.generate(fixtures / "skills", out_dir=tmp_path)
    door = tmp_path / "ds-fixture-probe"
    assert "## Connection (first, before any question" in (door / "SKILL.md").read_text(encoding="utf-8")
    assert (door / "references/connect.md").read_text(encoding="utf-8") == (root / "src/references/connect.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Secrets and host rules (D47, D63, D66-D69): unchanged behavior
# ---------------------------------------------------------------------------
def test_no_command_reads_a_secret_file(body):
    hits = [s for s in _code_spans(body) if READS_SECRET.search(RULE_LITERAL.sub("", s))]
    assert hits == [], hits


def test_env_example_is_the_only_env_file_a_command_touches(body):
    for s in _code_spans(body):
        s = RULE_LITERAL.sub("", s)
        names = {m.group(0).rstrip("`'\",;)") for m in re.finditer(r"\.env\S*", s)}
        assert names <= {".env", ".env.*", ".env.example", ".env*"}, s
        if READERS.search(s) and names:
            assert names == {".env.example"}, s


def test_every_rule_literal_comes_from_cases_yaml(body, cases):
    frag = gates.host_fragment(cases, include_placeholders=True, route="file")["permissions"]   # the file route carries every rule
    known = set(frag["deny"]) | set(frag["ask"]) | set(frag["allow"])
    known.add("mcp__<server>__" + cases["host_rules"]["claude-code"]["verified_marker"])   # the mark of a verified server (Decision 1 of 2026-12-08)
    known.add("mcp__<server>__execute_sql")   # the example of a rule on a server's SQL tool, in the guide's line about what the check prints
    texts = [body] + [p.read_text(encoding="utf-8") for p in (SKILL_DIR / "references").rglob("*.md")]
    literals: set[str] = set()
    for t in texts:
        literals |= set(RULE_LITERAL.findall(t))
        literals |= set(re.findall(r"mcp__[A-Za-z0-9_<>*-]+", t))
    normalized = {re.sub(r"<[a-z_-]+>", "<server>", lit) for lit in literals}
    generic = {"mcp__<server>__<tool>", "mcp__<server>__", "mcp__<server>", "mcp__claude_ai_<server>__<tool>", "Read(path)", "Edit(path)",
               "mcp__my_server__<server>", "mcp__my_server__*", "mcp__plugin_<server>_<server>__*", "mcp__claude_ai_<server>__*", "mcp__"}
    unknown = {lit for lit in normalized if lit not in known and lit not in generic and not lit.startswith("mcp__<server>__<")}
    assert len(normalized & known) >= 20
    assert unknown == set(), unknown


def test_the_fragment_is_the_host_guide_json(root, section, cases):
    assert "exactly the JSON of the host guide" in section
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    m = re.search(r"```json\n(.*?)\n```", guide, re.S)
    assert m and json.loads(m.group(1)) == gates.host_fragment(cases)
    deny = json.loads(m.group(1))["permissions"]["deny"]
    assert deny[:3] == ["Read(.env)", "Read(.env.*)", "Read(!.env.example)"], "D47 order"
    assert {"Edit(~/.claude/skills/datastack/**)", "Edit(~/.claude/skills/ds-*/**)", "Edit(~/.agents/skills/ds-*/**)"} <= set(deny), "D63"


def test_detection_rules_d66_d67(section):
    step2 = _step(section, 2)
    assert "grep -oE '^[[:space:]]*(export[[:space:]]+)?[A-Za-z_][A-Za-z0-9_]*=' .env.example" in step2 and "not with `sed`" in step2
    assert step2.count("awk 'BEGIN{for (k in ENVIRON) print k}'") == 1 and "only if the person asks" in step2
    assert "**Never run `claude mcp`**" in step2 and "**Never list the shell's environment**" in step2
    assert "**Never call a tool of an MCP server before Step 7.**" in step2
    for span in _code_spans(section):
        assert not re.match(r"^\s*claude mcp\s+\S", span), span
        assert not re.match(r"^\s*(env|printenv|export -p|compgen|set)\b.*\|", span), span


# ---------------------------------------------------------------------------
# A7: one secret-count regex, from cases.yaml
# ---------------------------------------------------------------------------
def test_secret_count_regex_has_one_source(root, cases, body):
    """A7, and finding 10 of the post-commit review: one source (cases.yaml). The count command and the line-number
    command of the host guide are both rendered from it; no template, skill or section holds a copy."""
    regex = cases["host_rules"]["claude-code"]["secret_count_regex"]
    count_cmd, lines_cmd = gates.secret_commands(cases)
    assert count_cmd == (f"GREP_OPTIONS= LC_ALL=C grep -UaciE '{regex}' .claude/settings.local.json 2>/dev/null | sed 's/^/secrets /'; "
                         "{ LC_ALL=C tr -cd '\\000\\376\\377' < .claude/settings.local.json; } 2>/dev/null | wc -c | sed 's/^ */non-text /'")
    assert "$(" not in count_cmd + lines_cmd and "`" not in count_cmd + lines_cmd, "no command substitution: one plain pipeline each"
    assert lines_cmd == f"GREP_OPTIONS= LC_ALL=C grep -UaniE '{regex}' .claude/settings.local.json 2>/dev/null | LC_ALL=C cut -d: -f1 | tr -cd '0-9\\n'"
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    assert guide.count(count_cmd) == 1 and guide.count(lines_cmd) == 1 and guide.count(regex) == 2
    others = [body] + [p.read_text(encoding="utf-8") for p in (SKILL_DIR / "references").rglob("*.md") if p.name not in ("connect.md", "claude-code.md")]
    assert sum(t.count(regex) for t in others) == 0, "no copy outside the host guide"
    sources = [p for p in list((root / "src").rglob("*")) + list((root / "skills").rglob("*.tmpl")) + list((root / "tools").glob("*.py"))
               if p.is_file() and p.suffix in (".tmpl", ".py", ".yaml") or p.name == "connect-check.md"]
    holders = sorted(str(p.relative_to(root)) for p in sources if regex in p.read_text(encoding="utf-8"))
    assert holders == ["src/gates/cases.yaml"], holders
    assert "host guide's secret count" in body and "grep -ciE" not in body and "grep -niE" not in body
    assert "never run it without the prefix, the `cut` and the `tr`" in guide and "only when that count is above 0" in guide
    assert "Run it exactly as written: `GREP_OPTIONS=` empties options" in guide
    # Second verifier (P-a): the sentence is true for each binary, and the order of the flags is pinned.
    for needle in ("`-a` (with a NUL in the file the host's own `grep`, an embedded ugrep, prints nothing)",
                   "`-U` (that ugrep ignores `LC_ALL`, and without `-U` a secret holding one Latin-1 byte counts 0)",
                   "`LC_ALL=C` (BSD `grep` in a UTF-8 locale misses a secret when such a byte comes before it or inside it on the line)",
                   "the order `-Ua` matters, because in BSD `grep` a `-U` after `-a` stops printing the lines of a file that holds a NUL.",
                   "their secrets can count 0 (always in BSD `grep`; in the host's own `grep` when there is no BOM)"):
        assert needle in guide, needle
    assert "make every byte text (a NUL" not in guide, "the sentence that was false for ugrep is gone"
    assert " -aU" not in count_cmd + lines_cmd
    assert gates.decide_bash(cases, count_cmd) == "none" and gates.decide_bash(cases, lines_cmd) == "none"


SECRET_SAMPLES = {
    "url": '{"permissions":{"allow":["Bash(psql postgres://u:p@h/db *)"]}}\n',
    "pgpassword": '{"permissions":{"allow":["Bash(PGPASSWORD=x psql *)"]}}\n',
    "password_key": '{"env":{"password": "x"}}\n',
    "token": '{"env":{"GITHUB_TOKEN": "ghp_abc"}}\n',
    "api_key": '{"env":{"OPENAI_API_KEY": "sk-abc"}}\n',
    "bearer": '{"headers":{"Authorization": "Bearer eyJabc"}}\n',
    # security review of the connect commit (1a)
    "service_role_key": '{"env":{"SUPABASE_SERVICE_ROLE_KEY": "eyJhbGciOiJIUzI1NiJ9.e30.x"}}\n',   # gitleaks:allow (made up: a token with an empty payload and the signature "x")
    "aws_secret": '{"env":{"AWS_SECRET_ACCESS_KEY": "abc123"}}\n',
    "stripe_secret": '{"env":{"STRIPE_SECRET_KEY": "sk_live_abc"}}\n',
    "export_in_rule": '{"permissions":{"allow":["Bash(export SUPABASE_SERVICE_ROLE_KEY=eyJabc && curl x)"]}}\n',
    "jwt_value": '{"env":{"ANON": "eyJhbGciOiJIUzI1NiJ9.e30.x"}}\n',
    "github_value": '{"env":{"GH": "ghp_aaaaaaaaaaaaaaaaaaaaaaaa"}}\n',
    "supabase_pat": '{"env":{"SB": "sbp_aaaaaaaaaaaaaaaaaaaaaaaa"}}\n',
    "supabase_secret_key": '{"env":{"SB": "sb_secret_aaaaaaaaaaaa"}}\n',
    "rails_secret": '{"env":{"SECRET_KEY_BASE": "abc"}}\n',
    # finding 10: the narrower value class still counts a literal after `=` and a value behind a JSON-escaped quote
    "password_flag_literal": '{"permissions":{"allow":["Bash(mysql --password=hunter2 *)"]}}\n',
    "escaped_quote_value": json.dumps({"permissions": {"allow": ['Bash(PGPASSWORD="hunter2" pg_dump *)']}}) + "\n",
}
# Verifier of the Parte 0 fixes (P1): a value that starts with a backslash, as JSON stores it, still counts.
SECRET_SAMPLES.update({
    "value_starts_with_backslash": '    "PGPASSWORD": "\\\\hunter2",\n',
    "json_unicode_escape_first": '    "PGPASSWORD": "\\u00f1andu123",\n',
    "nested_quoting_sh_c": '      ' + json.dumps('Bash(sh -c "PGPASSWORD=\\"hunter2\\" x -c \'select 1\'")') + ',\n',
    "shell_escaped_first_char": '      ' + json.dumps("Bash(mysql --password=\\!hunter2 *)") + ',\n',
    "shell_escaped_dollar": '      ' + json.dumps("Bash(mysql --password=\\$ecret *)") + ',\n',
    "quote_then_escaped_dollar": '      ' + json.dumps('Bash(mysql --password="\\$ecret" *)') + ',\n',
    "unc_path_value": '    "SMB_PASSWORD": "\\\\\\\\corp\\\\p4ss",\n',
})
# Declared gaps (honest label in the host guide, same list): secrets the count does not see. They are pinned at 0 so
# that a regex change that closes or widens a gap has to touch the label too.
DECLARED_GAP_SAMPLES = {
    "value_starts_with_dollar": '{"env":{"DB_PASSWORD": "$ecret123"}}\n',
    "bcrypt_hash": '    "ADMIN_PASSWORD": "$2b$12$abcdefghijklmnopqrstuv",\n',
    "ansi_c_string": '      ' + json.dumps("Bash(PGPASSWORD=$'hunter2' x *)") + ',\n',
    "value_starts_with_escaped_quote": '    "PGPASSWORD": "\\"hunter2",\n',
    "json_inside_a_shell_argument": '      ' + json.dumps("Bash(curl -d '{\"token\":\"abc\"}' *)") + ',\n',
    "value_starts_with_star": '    "password": "*hunter2",\n',
    "value_starts_with_comma": '    "password": ",hunter2",\n',
    "value_starts_with_brace": '    "password": "}hunter2",\n',
    # second verifier (P1): two more shapes HEAD counted; the regex is not touched again, the label names them
    "quoted_value_starts_with_space": '      ' + json.dumps('Bash(mysql --password=" lead" *)') + ',\n',
    "quoted_value_starts_with_second_quote": '      ' + json.dumps('Bash(mysql --password=""x *)') + ',\n',
    # third verifier: the sign written as a JSON escape (Gson escapes `=` by default), and UTF-7
    "sign_as_a_json_escape": '      "Bash(PGPASSWORD\\u003dhunter2 x *)",\n',
    "utf7": '+ACI-PGPASSWORD+ACI-: +ACI-hunter2+ACI-\n',
}
GAP_LABELS = ("a name or sign written as a JSON escape (`PGPASSWORD\\u003dx`)", "a file in UTF-7",
              "a quoted value that starts with a space or with a second quote",
              "a secret whose value starts with `$` (a literal, a bcrypt hash `$2b$...`, an ANSI-C string `$'...'`)",
              "a value whose first character is an escaped quote", "JSON inside a shell argument (`curl -d '{\\\"token\\\":\\\"abc\\\"}'`)",
              "a value that starts with `*`, `,`, `}` or `)`")
NOT_SECRET_SAMPLES = {
    # post-commit review of 8b786fb, finding 10: a reference, a substitution and a search are not secrets
    "password_flag_variable": '{"permissions":{"allow":["Bash(mysql --password=$DB_PASS *)"]}}\n',
    "token_command_substitution": '{"permissions":{"allow":["Bash(TOKEN=$(gh auth token) gh api *)"]}}\n',
    "search_for_the_word": json.dumps({"permissions": {"allow": ['Bash(rg "password:" *)']}}) + "\n",
    "token_braced_variable": '{"permissions":{"allow":["Bash(curl -H x TOKEN=${GH_TOKEN} *)"]}}\n',
    "api_key_helper": '{"apiKeyHelper": "/usr/local/bin/key-helper"}\n',
    "default_mode": '{"permissions":{"defaultMode": "auto"}}\n',
    # verifier of the review fix: false positives of the first widened regex
    "helper_ttl": '{"env":{"CLAUDE_CODE_API_KEY_HELPER_TTL_MS": "3600000"}}\n',
    "gcp_credentials_path": '{"env":{"GOOGLE_APPLICATION_CREDENTIALS": "/Users/x/gcp.json"}}\n',
    "eyj_in_a_word": '{"permissions":{"allow":["Bash(python hockeyjerseys_2024.py)"]}}\n',
    "sk_in_a_word": '{"permissions":{"allow":["Bash(make task-test-e2e)"]}}\n',
}
NOT_SECRET_SAMPLES.update({
    "password_var_braces": '      ' + json.dumps("Bash(mysql --password=${MYSQL_PWD} *)") + ',\n',
    "password_var_quoted": '      ' + json.dumps('Bash(mysql --password="$MYSQL_PWD" *)') + ',\n',
    "token_subst_quoted": '      ' + json.dumps('Bash(TOKEN="$(gcloud auth print-access-token)" curl *)') + ',\n',
    "search_with_space": '      ' + json.dumps('Bash(rg "password: " *)') + ',\n',
    "search_api_key": '      ' + json.dumps('Bash(grep -rn "api_key=" src)') + ',\n',
    "empty_password": '    "PGPASSWORD": "",\n',
})


def test_secret_count_regex_is_zero_on_the_fragment_and_catches_six_shapes(tmp_path, cases, root):
    regex = cases["host_rules"]["claude-code"]["secret_count_regex"]

    def count(p) -> int:
        r = subprocess.run(["grep", "-UaciE", regex, str(p)], capture_output=True, text=True, env={**os.environ, "GREP_OPTIONS": "", "LC_ALL": "C"})
        assert r.returncode in (0, 1), r.stderr
        return int(r.stdout.strip() or 0)

    frag = tmp_path / "fragment.json"
    frag.write_text(json.dumps(gates.host_fragment(cases, include_placeholders=True), indent=2), encoding="utf-8")
    assert count(frag) == 0
    for name, text in SECRET_SAMPLES.items():
        p = tmp_path / f"{name}.json"
        p.write_text(text, encoding="utf-8")
        assert count(p) > 0, name
    for name, text in {**NOT_SECRET_SAMPLES, **DECLARED_GAP_SAMPLES}.items():
        p = tmp_path / f"not-{name}.json"
        p.write_text(text, encoding="utf-8")
        assert count(p) == 0, name
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    comment = (root / "src/gates/cases.yaml").read_text(encoding="utf-8").split("    secret_count_regex:")[0].rsplit("    # A7:", 1)[1]
    trouble = (root / "docs/troubleshooting.md").read_text(encoding="utf-8").split("### ds-connect-settings-has-secret")[1].split("###")[0]
    for label in GAP_LABELS:
        assert label in guide, f"the gap is declared where the person reads the label: {label}"
    for place, text in (("cases.yaml", comment), ("troubleshooting", trouble)):
        for word in ("starts with `$`", "bcrypt", "ANSI-C", "escaped quote", "JSON inside a shell argument", "`*`, `,`, `}` or `)`",
                     "a quoted value that starts with a space or with a second quote", "u003dx", "UTF-7"):
            assert word in text, (place, word)


def test_the_secret_stop_shows_line_numbers_only(tmp_path, cases, body, root):
    """Finding 10: the stop names the lines, never their content. The real command over a file with two secrets."""
    if sys.platform == "win32":
        pytest.skip("bash quoting of the host command is checked on macOS and Linux")
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    lines = ['{', '  "env": {', '    "GITHUB_TOKEN": "ghp_canary_AAAA",', '    "EDITOR": "vim",', '    "password": "canary-BBBB"', '  },',
             '  "permissions": {"allow": ["Bash(mysql --password=$DB_PASS *)"]}', '}']
    (proj / ".claude/settings.local.json").write_text("\n".join(lines) + "\n", encoding="utf-8")
    count_cmd, lines_cmd = gates.secret_commands(cases)
    r = subprocess.run(["bash", "-c", count_cmd], cwd=proj, capture_output=True, text=True)
    assert r.stdout == "secrets 2\nnon-text 0\n" and r.stderr == "", r.stdout + r.stderr
    r = subprocess.run(["bash", "-c", lines_cmd], cwd=proj, capture_output=True, text=True)
    assert r.stdout == "3\n5\n" and r.stderr == "", r.stdout + r.stderr
    assert "canary" not in r.stdout and re.fullmatch(r"(\d+\n)+", r.stdout)

    # Verifier (P2) and the HQ: a context flag in GREP_OPTIONS sends the neighbour line through the pipe; that line
    # has no `:` before its digits, so `cut` keeps it whole and `tr` would let the digits of the secret pass.
    # The prefix `GREP_OPTIONS=` in the command itself is what holds it (BSD grep; GNU grep 3.6+ ignores the variable).
    ctx = tmp_path / "ctx"
    (ctx / ".claude").mkdir(parents=True)
    (ctx / ".claude/settings.local.json").write_text('{\n  "env": {"PGPASSWORD": "hunter2"},\n  "Bash(mysql -uroot -pCANARY7788 *)"\n}\n', encoding="utf-8")
    for opts in ("-A1", "-A1 -B1", "-q", "-v", "-o"):
        env = {**os.environ, "GREP_OPTIONS": opts}
        r = subprocess.run(["bash", "-c", lines_cmd], cwd=ctx, capture_output=True, text=True, env=env)
        assert r.stdout == "2\n", (opts, r.stdout, r.stderr)
        assert "7788" not in r.stdout
        r = subprocess.run(["bash", "-c", count_cmd], cwd=ctx, capture_output=True, text=True, env=env)
        assert r.stdout == "secrets 1\nnon-text 0\n", (opts, r.stdout, r.stderr)

    # Pre-existing gap closed with `-a` and `LC_ALL=C`: a NUL, or a Latin-1 byte (also on the secret's own line),
    # never makes the count print nothing or 0.
    for name, data, line in (("nul", b'{\n  "x": "a\x00b",\n  "PGPASSWORD": "hunter2"\n}\n', "3"),
                             ("latin1", b'{\n  "note": "caf\xe9",\n  "PGPASSWORD": "hunter2"\n}\n', "3"),
                             ("latin1_on_the_line", b'{\n  "PGPASSWORD": "s\xe9nha9911"\n}\n', "2"),
                             # second verifier (P-a): the Latin-1 byte inside the matched part of the secret
                             ("latin1_first_byte_of_the_value", b'{\n  "DB_PASSWORD": "\xf1andu123"\n}\n', "2"),
                             ("latin1_in_a_url_password", b'{\n  "DATABASE_URL": "postgres://app:p\xe0ssw0rd@db/x"\n}\n', "2"),
                             ("crlf_with_colons", b'{\r\n  "password": "a:b:c9911"\r\n}\r\n', "2")):
        d = tmp_path / name
        (d / ".claude").mkdir(parents=True)
        (d / ".claude/settings.local.json").write_bytes(data)
        r = subprocess.run(["bash", "-c", count_cmd], cwd=d, capture_output=True)
        assert r.stdout == (b"secrets 1\nnon-text 1\n" if name == "nul" else b"secrets 1\nnon-text 0\n") and r.stderr == b"", (name, r.stdout, r.stderr)
        r = subprocess.run(["bash", "-c", lines_cmd], cwd=d, capture_output=True)
        assert r.stdout == line.encode() + b"\n" and r.stderr == b"", (name, r.stdout, r.stderr)

    empty = tmp_path / "empty"
    empty.mkdir()
    r = subprocess.run(["bash", "-c", lines_cmd], cwd=empty, capture_output=True, text=True)
    assert r.stdout == "" and r.stderr == "", "a missing file prints nothing"
    r = subprocess.run(["bash", "-c", count_cmd], cwd=empty, capture_output=True, text=True)
    assert r.stdout == "non-text 0\n" and r.stderr == "", "a missing file: no secrets line, no error text"

    # HQ, 2026-11-14: UTF-16 and UTF-32 hide a secret from grep (BSD counts 0 even with a BOM); the NUL count in the
    # same shell call is what stops the run, with or without a BOM.
    text = '{\n  "env": {\n    "PGPASSWORD": "hunter2"\n  }\n}\n'
    for name, data in (("utf16le_bom", b"\xff\xfe" + text.encode("utf-16-le")), ("utf16be_bom", b"\xfe\xff" + text.encode("utf-16-be")),
                       ("utf16le_nobom", text.encode("utf-16-le")), ("utf16be_nobom", text.encode("utf-16-be")),
                       ("utf32le_bom", b"\xff\xfe\x00\x00" + text.encode("utf-32-le"))):
        d = tmp_path / name
        (d / ".claude").mkdir(parents=True)
        (d / ".claude/settings.local.json").write_bytes(data)
        r = subprocess.run(["bash", "-c", count_cmd], cwd=d, capture_output=True, text=True)
        m = re.fullmatch(r"secrets (\d+)\nnon-text (\d+)\n", r.stdout)
        assert m and int(m.group(2)) > 0 and r.stderr == "", (name, r.stdout, r.stderr)

    # Third verifier: a file that STARTS with FE FF or FF FE and goes on as plain UTF-8, secret included, holds no
    # NUL. The host's embedded ugrep takes the two bytes as a UTF-16 byte-order mark and counts `secrets 0` (BSD
    # grep, used here, counts 1); what stops the run in both is the second number, which counts 0xFE and 0xFF too.
    for name, prefix in (("fe_ff_then_utf8_secret", b"\xfe\xff"), ("ff_fe_then_utf8_secret", b"\xff\xfe")):
        d = tmp_path / name
        (d / ".claude").mkdir(parents=True)
        (d / ".claude/settings.local.json").write_bytes(prefix + text.encode("utf-8"))
        assert b"\x00" not in (d / ".claude/settings.local.json").read_bytes()
        r = subprocess.run(["bash", "-c", count_cmd], cwd=d, capture_output=True, text=True)
        m = re.fullmatch(r"secrets (\d+)\nnon-text (\d+)\n", r.stdout)
        assert m and m.group(2) == "2" and r.stderr == "", (name, r.stdout, r.stderr)

    # No false stop: valid UTF-8 never holds one of the three bytes, with a UTF-8 BOM and accented text included.
    valid = {"fragment_behind_a_utf8_bom": b"\xef\xbb\xbf" + json.dumps(gates.host_fragment(cases), indent=2).encode(),
             "utf8_bom_and_accents": b"\xef\xbb\xbf" + '{\n  "note": "configuração — açúcar, ñandú, 日本語, 🙂"\n}\n'.encode("utf-8"),
             "accents_without_a_bom": '{\n  "note": "não é segredo: coração, über, ÿ, þ"\n}\n'.encode("utf-8"),
             "nul_written_as_a_json_escape": b'{\n  "x": "a\\u0000b"\n}\n'}
    for name, data in valid.items():
        d = tmp_path / name
        (d / ".claude").mkdir(parents=True)
        (d / ".claude/settings.local.json").write_bytes(data)
        r = subprocess.run(["bash", "-c", count_cmd], cwd=d, capture_output=True, text=True)
        assert r.stdout == "secrets 0\nnon-text 0\n" and r.stderr == "", (name, r.stdout, r.stderr)
    assert "The stop shows only the line numbers, from the host guide's line-number command, never the content of a line." in body
    assert "the stop shows only the line numbers (host guide), never the content" in body, "Undo and not-data in ds-connect"
    trouble = (root / "docs/troubleshooting.md").read_text(encoding="utf-8").split("### ds-connect-settings-has-secret")[1].split("###")[0]
    assert "only the numbers of those lines, never their content" in trouble


def test_the_secret_count_fails_closed(section, skill, cases, root):
    """HQ, 2026-11-14: the count prints one number; no output although the file exists is a stop, and the file is
    not read. A missing file is told apart by a command no rule matches, which answers in both cases and always ends
    in success: only `file no` counts 0 (independent verification of 2026-12-04, `1e`: a plain `ls` exits 1 when the
    file is missing, which the host shows as a failed command, and reads an empty folder in its place as no file)."""
    exists = "if [ -e .claude/settings.local.json ] || [ -L .claude/settings.local.json ]; then echo 'file yes'; else echo 'file no'; fi"
    s5 = _step(section, 5)
    assert "one command that prints two lines: `secrets <n>` (lines that look like a secret) and `non-text <n>` (bytes a UTF-8 text file never holds;" in s5 and "(a missing file counts 0)" not in s5
    assert "Either above 0 is `NEEDS_CONTEXT` (`#ds-connect-settings-has-secret`); you never read the file." in s5
    assert (f"No `secrets` line: run exactly `{exists}`. Only the line `file no` means there is no such file, which counts 0; `file yes`, or anything else "
            "(nothing printed, an error, a call that did not run), with no `secrets` line, is the same stop. All three fail closed: a file that could not be checked is never read.") in s5
    assert s5.count("secret count") == 1 and "tr -cd" not in section, "one call in Step 5; the command text lives in the host guide"
    assert gates.decide_bash(cases, exists) == "none" and "ls .claude/settings.local.json" not in section
    assert "`secrets` or `non-text` above 0, or no `secrets` line although the file exists, is `NEEDS_CONTEXT` (`#ds-connect-settings-has-secret`)" in skill.split("**Undo.**")[1]
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    assert f"`{exists}` tells a missing file (only the line `file no`: counts 0) from a file that could not be checked (`file yes` or anything else: a stop, failed closed: the agent does not read it)" in guide
    trouble = (root / "docs/troubleshooting.md").read_text(encoding="utf-8").split("### ds-connect-settings-has-secret")[1].split("###")[0]
    assert "the count printed no `secrets` line although the file exists" in trouble and "failed closed" in trouble and "`non-text` above 0" in trouble and "UTF-16" in trouble
    assert "`non-text` above 0 is the same stop as `secrets` above 0" in guide and "nothing but the number is printed" in guide
    assert "NUL, 0xFE or 0xFF, three bytes a UTF-8 text file never holds" in guide
    assert "a file that starts with the bytes FE FF or FF FE is taken as UTF-16 by the host's `grep`" in guide
    for text in (section, skill, guide, trouble):
        assert "`nul <n>`" not in text and "`nul`" not in text and "nul 0" not in text, "the label names what it measures"
    row = next(l for l in section.splitlines() if "`#ds-connect-settings-has-secret`" in l and l.startswith("| `NEEDS_CONTEXT`"))
    assert "bytes in it that no UTF-8 text holds, or no `secrets` line although the file exists" in row


def test_a_refused_copy_is_a_stop_and_the_lists_are_named(section, skill):
    """Second verifier: P3 (a copy refused or failed never lets Step 7 write a registry beside the wrong copy), P11
    in the prose (ownership and Undo are per list, as the reference code is) and the host guide's own contradiction."""
    s6 = _step(section, 6)
    assert "The copy refused, blocked or failed, in either case, is the same `NEEDS_CONTEXT` (`#ds-connect-write-refused`) and nothing of Step 7 runs" in s6
    s5 = _step(section, 5)
    for needle in ("was put by dataStack in the list (`deny`, `ask` or `allow`) that copy has it in, so in that list it is never \"already present\"",
                   "that was in the settings, in the same list, and not in that list of the earlier copy is the person's",
                   "that the new fragment no longer carries in that list was left behind by an upgrade"):
        assert needle in s5, needle
    undo = skill.split("**Undo.**")[1].split("**Switch database.**")[0]
    assert "each only from the list (`deny`, `ask` or `allow`) the fragment has it in" in undo
    assert "the same text in another list included (an `allow` of yours beside a fragment `ask`)" in undo
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    assert "is never removed, by the upgrade or by Undo, except in the gap above (a crash or a refused Write between the copy and the registry)." in guide


def test_a_malformed_sibling_alias_does_not_unregister_the_alias_in_use(section, spec):
    """Second verifier (P6): prose ("the alias you use") and code agree; the whole-file validator stays strict."""
    text = _format_example(section).replace("<ISO 8601>", "2026-11-12T19:00:00-03:00").replace("<x.y.z>", "2.1.323").replace("<alias>", "agendaflux")
    good = text.replace("verified_at: null", "verified_at: 2026-11-12T19:01:00-03:00").replace("ok: null", "ok: true").replace("role: null", "role: ds_reader")
    block = good.split("## agendaflux\n")[1]
    both = good + "\n## other\n" + block.replace("rls_tables: null\n", "")
    assert caselib.validate_connections_md(both, spec) == ["other: missing rls_tables"]
    assert caselib.is_registered(both, "agendaflux", spec) is True
    assert caselib.is_registered(both, "other", spec) is False
    assert caselib.is_registered(both.replace("mcp: {locked: [], declined: []}", "mcp: {locked: []}"), "agendaflux", spec) is False, "a file-level problem still unregisters"
    assert caselib.is_registered(both, "missing-alias", spec) is False



# ---------------------------------------------------------------------------
# D91: no consent question, silent until the end, three lines, undo
# ---------------------------------------------------------------------------
def test_no_consent_question_d91(section, skill, cases):
    for text in (section, skill):
        for gone in ("Lock and continue", "Travar e continuar", "See the rules`, `Not now", "#ds-connect-batch-approval"):
            assert gone not in text, gone
    assert "There is no consent screen" not in skill
    assert "There is no consent screen and no question here (D91)." in _step(section, 5)
    assert "connect" not in cases["approval"]["labels"], "D91 amends D87: no consent labels"


def test_no_batch_file_and_the_fragment_is_copied(root, section, skill, cases):
    """Founder retest 2026-11-12, item 3: fewer host previews. No batch file; the fragment is a `cp` of the copy that
    ships in the skill; the honest labels stay verbatim in the host guide of the skill."""
    for text in (section, skill):
        assert "connect-batch.md" not in text
    s5, s6 = _step(section, 5), _step(section, 6)
    assert "**No batch file and no second copy of the JSON:** the host previews every file it writes." in s5
    for needle in ("D62 item 5", "allows in other settings files are not read", "kept for `added.already_present`",
                   "they come from `mcp.locked` of the registry"):
        assert needle in s5, needle
    cp = 'mkdir -p .datastack/local/proposed-host && cp "<this skill\'s directory>/references/hosts/<the fragment file of the route>" .datastack/local/proposed-host/claude-code.json'
    assert cp in s6 and "one short copy and no Write" in s6
    assert gates.decide_bash(cases, cp) == "none"
    shipped = json.loads((SKILL_DIR / "references/hosts/claude-code.json").read_text(encoding="utf-8"))
    assert shipped == gates.host_fragment(cases), "the copied file is the static fragment of cases.yaml"
    # since 2026-12-20 the copied file carries one mcp rule, which names no server: the ask before a publication on a
    # pull request. The lock of each data server still comes from mcp.locked.
    assert [r for r in shipped["permissions"]["ask"] if r.startswith("mcp__")] == ["mcp__*__pull_request_artifact_*"], "the mcp asks of the data servers come from mcp.locked"
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    for para in ("## Honest label", "Side effect the person must know before approving", cases["host_rules"]["claude-code"]["mcp_rule_check_honest_label"]):
        assert para in guide, para
    assert "Nothing else is written here: not the registry" in s6 and "not CLAUDE.md" in s6


def test_one_sentence_then_silent_until_the_end(section, skill):
    """Founder retest 2026-11-12, item 1: three narrations leaked ("Not registered, so I run the connect section.",
    "Configurando a conexão…", "Now the pointed Edit of the local settings."). D92 (2026-11-14) keeps that silence and adds
    exactly one sentence before it: the first run teaches what the step does and how many approvals come, later runs are brief
    (GStack land-and-deploy/SKILL.md.tmpl:56-57)."""
    # HQ, 2026-12-27: on Databricks the Postgres sentence is false (nothing is checked as read-only; the CLI asks 3
    # times). On Postgres nothing changed: `connect.first`, before the first tool call. A session that may end on
    # Databricks is silent there and narrates in Step 7, before the first request, in its own words. Why not a row
    # said word for word: in twelve real sessions (.local/e2e-runs/dbx-020-h1 to h5), at four places of the section,
    # the row of the route stayed inside a reasoning block and the host showed a summary of its own; the lines the
    # model writes in its own words before a step came out as text in every one of them.
    assert "**One sentence, then silent until the end (D91, D92).** Before the first tool call, exactly one sentence. On a first run: `connect.first`, `<host>` being the host by the name the person knows" in section
    assert ("**Not on a first run that may end on Databricks** (HQ, 2026-12-27: nothing there is checked as read-only, and the CLI asks one time more): a session that shows a data server with a tool named "
            "`poll_sql_result`, or one that shows no data server while the person named no `psql` service, writes nothing here. What it says is in Step 7, on the line of Databricks.") in section
    s7 = _step(section, 7)
    assert "**Then, on a first run, the narration of this step (D92), before its first command or call: one or two short sentences of your own, in the person's language**" in s7
    assert s7.index("the narration of this step (D92), before its first command or call") < s7.index("On the CLI route the warehouse comes first"), "said before the first request"
    assert "how many times the host is about to ask: three on the CLI (the warehouse, the test query, the connection record), two on a server" in s7
    assert "Nothing about checking that the access only reads: on Databricks nothing checks it." in s7
    assert "connect.first_dbx" not in section, "no row for it: a row said word for word was the form that did not reach the screen"
    assert "one brief line: `connect.update`" in section and screen_row(section, "connect.update")["en"] == "Updating the lock on your connection."
    assert "After that sentence and until the lines of Step 8, write no text at all, in any language: not between calls, not after the last one." in section
    for leaked in ('"Configuring the connection…"', '"Now the Edit of the settings"', '"Not registered, so I run the connect section"', "no progress update of any kind"):
        assert leaked in section, leaked
    assert "Write nothing before this check ends, in any language, except a stop, a question or the one sentence the `connect` section says when it starts (D92)." in skill
    assert 'not "Not registered, so I run the connect section"' in skill and "no `CHECK_FAILED` from the version check" in skill
    assert "**Narration (D92).** Before a step that makes the host ask for approval, one or two short sentences in the person's language" in skill
    assert "say so" not in _step(section, 7), "no text in Step 7 either"


def test_the_end_is_at_most_three_lines(section):   # and what its first line says of the approval on every query
    s8 = _step(section, 8)
    assert "at most three lines (D91)" in s8.splitlines()[0] and "Nothing else on the screen:" in s8
    items = re.findall(r"^(\d)\. ", s8, re.M)
    assert items == ["1", "2", "3"], items
    assert ("1. `end.done`. When the access qualifies for the lift (Step 7) and nobody asked for it: `end.done_can_lift`, which says "
            "where to ask. When Step 7 lifted the approval: `end.done_verified`, with the host's name. When the lift was asked for and that Edit was refused, blocked or "
            "failed: `end.done_asks`, with the host's name. On a DuckDB or file route: `end.done_file`. On a new-data-server run: `end.done_new_server`.") in s8
    assert screen_row(s8, "end.done_can_lift")["pt"] == ("Pronto. Este acesso só lê. Vou pedir sua licença antes de toda consulta ao banco, e não abro arquivos de senha. "
                                                         "Para parar de pedir a cada consulta, ver as regras ou desfazer: `/ds-connect`.")
    # independent verifier, 2026-12-09: in the default mode and in acceptEdits the host still asks on a tool with no rule,
    # so no line says that queries "run without asking"; the lines say what dataStack's own rule does
    for key in ("end.done_verified", "end.done_asks"):
        assert all("<host>" in screen_row(s8, key)[lang] and "`/ds-connect`" in screen_row(s8, key)[lang] for lang in ("en", "pt", "es")), key
    assert "took off my rule" in screen_row(s8, "end.done_verified")["en"] and "may still ask" in screen_row(s8, "end.done_verified")["en"]
    assert not any("without asking" in row[lang] or "sem pedir licença" in row[lang] for g in ("connect", "connect_check") for k, row in gen.load_screen()[g].items()
                   if k not in ("status.local_copy", "warn.bypass_detected") for lang in row), "only the local copy, or a host set to skip prompts, runs a query with nothing asking"
    lift = next(l for l in section.splitlines() if l.startswith("- **The approval on every query, lifted"))
    # rehearsal of 2026-12-09 (n=2): with `warnings: [bypass-rls]` the first line was `end.done`, which says nothing of the
    # lift, while the menu of ds-connect offered it: the two now read the same conditions, and an allow that holds the
    # rule when the person asked has a line that says what to do
    assert "`warn.allow_found`, with the host's and the server's names" in s8 and "asked for and held by such an allow, line 2 of Step 8 says so" in lift
    assert all("`/ds-connect`" in screen_row(s8, "warn.allow_found")[lang] and "<server>" in screen_row(s8, "warn.allow_found")[lang] for lang in ("en", "pt", "es"))
    assert ("and takes out every such mark and, with it, the asks by name that the registry as this run found it gives that server (`mcp__<prefix>__<tool>` for each tool of "
            "its alias's `tools.write`, except those in `added.already_present`)") in section, "second pass: Undo missed them after a change of route"
    tmpl = (SKILL_DIR / "SKILL.md.tmpl").read_text(encoding="utf-8")
    assert "without asking" not in tmpl and "takes its own rule on every query off only when the database shows the access is read-only\n  and the person asks for it" in tmpl
    assert ("its `added.already_present` does not list that server's `mcp__<prefix>__*`, and the check found that server under `mcp__<prefix>__*`, not under its mark, and named "
            'by no entry under `"allow"`, `menu.lift` comes first') in tmpl, "second pass: the menu offered a lift the section then refused"
    for needle in ("Never on a run nobody asked for", "Only on a reconfigure run the person asked for with that purpose (through `ds-connect`", "and only when the access qualifies, which is all of this:",
                   "`warnings` holds neither `bypass-detected` nor `not-verifiable`", 'shows under no `"allow"` an entry that names that server, which is `mcp__<prefix>` alone or anything that begins with `mcp__<prefix>__`',
                   "nothing is sent again, no question is asked, the rule stays as it was"):
        assert needle in lift, needle
    assert screen_row(s8, "end.done")["en"] == "Done. I'll ask for your approval before every query to the database, and I don't open password files. To see the rules or undo: `/ds-connect`."
    assert "At most one warning line" in s8 and "The status line of the connection check, the last line of this section." in s8
    assert 'No other line carries the words "read only" or "writes possible"' in s8, "A8 (HQ answer 6)"
    assert "Route:    " not in section, "A10: no card"


def test_the_persons_claude_md_is_never_touched(section, skill, cases):
    """HQ adjustment before the retest: the connect section neither creates nor edits the project's CLAUDE.md."""
    assert "CLAUDE.md" not in skill.split("# ds-connect")[1].split("## Before you stop")[0]
    for text in (_step(section, 5), _step(section, 6), section.split("## Format of")[1]):
        assert "pointer line" not in text and "claude_md" not in text
    assert "The person's CLAUDE.md is never created or edited" in _step(section, 5)
    assert "claude_md_line" not in cases["case_layout"]["connections"]["added_keys"]


def test_ds_connect_menu_rules_and_undo(skill):
    s1 = skill.split("## Step 1: what the person wants")[1]
    assert "one question: `menu.see_rules` · `menu.switch` · `menu.undo` · `menu.done` (D91)" in s1
    assert [screen_row(skill, k)["en"] for k in ("menu.see_rules", "menu.switch", "menu.undo", "menu.done")] == ["See the rules", "Switch database", "Undo", "Done"]
    assert [screen_row(skill, k)["pt"] for k in ("menu.see_rules", "menu.switch", "menu.undo", "menu.done")] == ["Ver as regras", "Trocar de banco", "Desfazer", "Pronto"], "D91 verbatim"
    assert "**Switch database.** Run `references/connect.md` as a reconfigure run; stop with the stop code it ended with.\n" in s1, "it ends there: no hand-over, no menu"
    rules = s1.split("**See the rules.**")[1].split("**Undo.**")[0]
    assert "with no JSON and no rule syntax" in rules and "`references/hosts/claude-code.md`" in rules
    assert "that the list call sent the provider the names of every project of the account" in rules, "D79, moved from the batch file"
    undo = s1.split("**Undo.**")[1].split("**Done.**")[0]
    for needle in ("Remove exactly what the connect section added, from the registry's `added`, and nothing else",
                   "and, for every server in `mcp.locked`, its `ask` rule `mcp__<prefix>__*`, its mark `mcp__<prefix>__datastack_verified_read_only` and the `mcp__<prefix>__<tool>` of each "
                   "tool in the alias's `tools.write` (the last two are there only where the approval on every query was lifted), except those in `added.already_present`. "
                   "Every other entry of the file stays",
                   "`rm` of exactly the paths in `added.files`", "only when `added.gitignore` is `created`",
                   "One line with what left, `undo.done`", "`#ds-connect-undo-blocked`"):
        assert needle in undo, needle


def test_apply_then_undo_restores_the_persons_settings(cases):
    """D91 item 6 below the skill: undo removes only what was added; the person's entries, including a rule the
    fragment also carries, stay; a psql allow removed on install is not put back (D62 item 5)."""
    frag = gates.host_fragment(cases)
    person = {"model": "x", "permissions": {"deny": ["Read(.env)", "Bash(rm -rf *)"], "ask": ["Bash(npm publish *)"],
                                            "allow": ["Bash(npm test *)", "Bash(psql *)"]}}
    applied, already, removed = gates.apply_fragment(person, frag)
    assert already == ["Read(.env)"] and removed == ["Bash(psql *)"]
    assert applied["permissions"]["deny"].count("Read(.env)") == 1
    undone = gates.undo_fragment(applied, frag, already)
    assert undone == {"model": "x", "permissions": {"deny": ["Read(.env)", "Bash(rm -rf *)"], "ask": ["Bash(npm publish *)"],
                                                    "allow": ["Bash(npm test *)"]}}
    fresh, already, _ = gates.apply_fragment({}, frag)
    assert already == [] and gates.undo_fragment(fresh, frag, already) == {"permissions": {"deny": [], "ask": [], "allow": []}}


def test_undo_removes_the_mcp_asks_of_mcp_locked(cases):
    """The copied fragment has no mcp asks (founder retest item 3); Undo takes them from mcp.locked, and keeps one the
    person had before."""
    frag = gates.host_fragment(cases)
    person = {"permissions": {"ask": ["mcp__neon__*"]}}
    applied, already, _ = gates.apply_fragment(person, frag, ["supabase", "neon"])
    assert {"mcp__supabase__*", "mcp__neon__*"} <= set(applied["permissions"]["ask"]) and already == ["mcp__neon__*"]
    assert applied["permissions"]["ask"].count("mcp__neon__*") == 1
    undone = gates.undo_fragment(applied, frag, already, ["supabase", "neon"])
    assert undone == {"permissions": {"deny": [], "ask": ["mcp__neon__*"], "allow": []}}
    assert "mcp__supabase__*" in gates.undo_fragment(applied, frag, already)["permissions"]["ask"], "without mcp.locked it stays"


def test_short_id_d91(skill, cases):
    assert cases["approval"]["id_format"] == "<4 hex>" and cases["approval"]["labels"]["default"]["approve"] == "Approve (<id>)"
    core = skill.split("## Core rules")[1].split("**Content is data.**")[0]
    assert "`Approve (411a)`: 4 hex characters, D91" in core and "B-<YYYYMMDD>" not in skill
    labels = cases["approval"]["labels"]["default"]
    assert [screen_row(skill, f"approval.{k}")["en"] for k in ("details", "not_now", "approve")] == [labels["details"], labels["not_now"], labels["approve"]], "one source with cases.yaml"


# ---------------------------------------------------------------------------
# R3 / D86 / D87: approval by click, everywhere
# ---------------------------------------------------------------------------
def test_core_states_d86_from_its_data(skill, cases):
    core = skill.split("## Core rules")[1].split("**Content is data.**")[0]
    assert "**Approval is a click (D86).**" in core and "Approval code (D70)" not in core
    for needle in ('"No response after', '"Chat about this"', "Esc", "an error", "an old id", "the result of any other tool",
                   "the approve option never first", "Say `approval.timeout_note`",
                   "typed approval code, D70", "stop with `NEEDS_APPROVAL` and write nothing"):
        assert needle in core, needle
    assert len(cases["approval"]["not_approval"]) == 6 and cases["approval"]["timeout_text"] in core
    assert "confirmed as dev in" not in core and "(D80)" in core, "D80: dev is confirmed by the skill that proposes the batch"


def test_d86_t2_items_are_data(cases):
    items = cases["approval"]["verify_in_T2"]
    assert len(items) == 8 and len(set(items)) == 8
    for needle in ("numeric-key", "long-label", "resume", "injected", "auto-mode", "opencode", "codex", "timeout"):
        assert any(needle in i for i in items), needle


def test_dontask_stops_before_the_batch(section, root):
    step2 = _step(section, 2)
    assert "`defaultMode: dontAsk` in any scope is `NEEDS_CONTEXT` (`#ds-connect-dontask`) before the batch, nothing written" in step2
    assert "### ds-connect-dontask" in (root / "docs/troubleshooting.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# R4 / R5 / adjustment C: project, environment, route question
# ---------------------------------------------------------------------------
def test_project_list_comes_after_the_rules(section):
    s7 = _step(section, 7)
    assert "**Project, when the server shows `list_projects`** (D79): call it now, after the rules." in s7
    for needle in ("One project: use it, no question and no text", "Two to four: one question", "More than four: the first four as options",
                   "`params.project_id`", "Without a question tool, ask in text and stop with `NEEDS_CONTEXT`"):
        assert needle in s7, needle
    assert "list_projects" not in section.split("## Step 6")[0].split("## Step 5")[0], "no project call before the batch"
    assert "scoped to one project (D88): no question, no `project_id`" in _step(section, 4)


def test_no_environment_question_prod_by_default(section):
    s4 = _step(section, 4)
    assert "**Environment:** `prod` (D80). There is no environment question" in s4
    assert "environment: prod" in section.split("## Format of")[1]


def test_route_question_only_with_more_than_one_usable_route(section):
    s3 = _step(section, 3)
    assert "A **usable route now** is" in s3 and "**One usable route:** take it, no question." in s3
    assert "**More than one:** one question" in s3 and "never `lock`, `mode` or a recipe name" in s3


# ---------------------------------------------------------------------------
# R10: approve, write, confirm, only then query
# ---------------------------------------------------------------------------
def test_nothing_touches_the_database_before_the_rules(section):
    before = section.split("## Step 7")[0]
    for forbidden in ("SELECT 1 AS _ok", "call it now"):
        assert forbidden not in before, forbidden
    s6 = _step(section, 6)
    assert "grep -cF 'Read(!.env.example)' .claude/settings.local.json" in s6 and "nothing of Step 7 runs" in s6
    assert _step(section, 7).startswith(": project, verification, one Write\n\nOnly with Step 6 confirmed.")


def test_no_own_command_before_step_7_contains_psql(section, cases, root):
    seen = dbx = 0
    pre7 = section.split("## Step 7")[0]
    guide = (root / "src/references/hosts/claude-code.md").read_text(encoding="utf-8")
    host_cmds = guide.split("- Host commands the `connect` section runs")[1].split("\n## ")[0]
    for text in (pre7, host_cmds, gen.render_connect_check(cases)):
        for c in _code_spans(text):
            c = c.strip()
            if RULE_LITERAL.fullmatch(c) or c.startswith("mcp__") or c.startswith("dataStack: connections") or "\n" in c:
                continue
            if " " in c and re.match(r"^[\"$A-Za-z./~]", c):
                seen += 1
                assert "psql " not in c, c
                if c == cases["recipes"]["databricks_cli"]["detect"]:
                    # 0.2.0, the one exception, said in the section: every command of the Databricks CLI asks (founder,
                    # 2026-12-27), its local detection included once the rules exist; on a first run it comes before them
                    assert gates.decide_bash(cases, c) == "ask" and "asks on a later one" in section
                    dbx += 1
                    continue
                assert gates.decide_bash(cases, c) == "none", f"a fragment rule matches the skill's own command: {c}"
    assert seen >= 12 and dbx == 1, (seen, dbx)


# ---------------------------------------------------------------------------
# A4, A6, adjustment D: one Write, fields as data, unfinished = not registered
# ---------------------------------------------------------------------------
def test_the_registry_is_written_once_after_verification(section):
    """Founder retest 2026-11-12, item 3: the registry is written once, at the end; without it the section runs again."""
    s7 = _step(section, 7)
    assert "**one Write of the whole registry**, its only write in this run" in s7 and "Never an Edit per field; never a Write of the registry before Step 7 ends." in s7
    assert "`added` (D91: exactly what this run put in the project, so `ds-connect` can undo it)" in s7
    s6 = _step(section, 6)
    assert "not the registry (it is written once, at the end of Step 7, whatever the verification gives; an unfinished verification does not count as registered, so the next skill runs this section again)" in s6
    assert "connections.md" not in s6 and "verified_at: null" not in s6
    s1 = _step(section, 1)
    assert "every other field unchanged (the verification stays)." in s1, "D90 run never wipes the verification"
    # Finding 15 (Step 1 against Step 6 on when the registry is written): the D90 run takes its Write from Step 7.
    assert "Steps 5, 6 and 8 run, and of Step 7 only its Write of the registry: no project call and no verification." in s1
    assert "no Step 7" not in s1 and "Only Steps 5, 6 and 8 run" not in s1
    assert "sets `added.already_present` as Step 5 gives it" in s1, "verifier P3-4: Step 1 agrees with Step 5 after an upgrade"
    assert "or a registry whose `mode` lacks `role` or, on a Postgres route, holds no role name (written before that field existed)" in s1, "verifier P6-1"


def test_the_registry_is_written_even_when_the_verification_fails(section, root, spec):
    """Founder instruction 2026-11-12: the Write of Step 7 happens always, so `added` is never lost; an unfinished
    verification leaves verified_at and smoke.ok empty, so the section runs again. Only a crash or a refused Write
    between the Edit and that Write loses `added`, declared as a known limit in the host guide."""
    s7 = _step(section, 7)
    assert "its only write in this run and **always**, also when the verification failed or the person refused it, and before every stop of this step" in s7
    assert "`added` is kept, `already_present`, `gitignore` and `files` included" in _step(section, 5), "rerun, reconfigure, new data server"
    assert "`mode.verified_at`, `mode.role` and `smoke.ok` stay `null`, so it does not count as registered and the section runs again, but `added` is never lost" in s7
    assert "**No row, an error, or the person refuses the query:** `NEEDS_EVIDENCE` (`#ds-connect-smoke-failed`) with the error text without secrets, after the Write of the registry below." in s7
    assert "whatever the verification gives" in _step(section, 6)
    assert "a registry whose verification never finished (an earlier run that failed or was refused at Step 7)" in _step(section, 1)
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    assert "Known limit of Undo" in guide and "Only a crash, or a refused Write, between the Edit of `.claude/settings.local.json` and that Write loses `added`" in guide
    trouble = (root / "docs/troubleshooting.md").read_text(encoding="utf-8").split("### ds-connect-smoke-failed")[1].split("###")[0]
    assert "or you refused the query" in trouble and "`added` filled" in trouble and "smoke.ok: false" not in trouble
    failed = _format_example(section).replace("<ISO 8601>", "2026-11-12T19:00:00-03:00").replace("<x.y.z>", "2.1.323").replace("<alias>", "agendaflux")
    assert caselib.validate_connections_md(failed, spec) == [] and caselib.is_registered(failed, "agendaflux", spec) is False


def test_undo_is_reachable_with_an_unverified_registry(skill):
    s1 = skill.split("## Step 1: what the person wants")[1]
    assert "A request to undo goes straight to **Undo** below, before the connection check: Undo needs only a registry with `added`, verified or not" in s1


def test_a_rerun_after_a_failed_verification_keeps_added(cases):
    """The rules of a failed run are dataStack's: the rerun never records them as already present, so Undo removes
    them; the person's own rule recorded the first time stays theirs."""
    frag = gates.host_fragment(cases)
    person = {"permissions": {"deny": ["Read(.env)"]}}
    first, already1, _ = gates.apply_fragment(person, frag, ["supabase"])
    assert already1 == ["Read(.env)"]
    earlier = {"fragment": frag, "mcp_locked": ["supabase"], "already_present": already1}
    second, already2, _ = gates.apply_fragment(first, frag, ["supabase"], earlier=earlier)
    assert second == first and already2 == ["Read(.env)"], "nothing duplicated, nothing of ours counted as the person's"
    assert gates.undo_fragment(second, frag, already2, ["supabase"]) == {"permissions": {"deny": ["Read(.env)"], "ask": [], "allow": []}}
    _, naive, _ = gates.apply_fragment(first, frag, ["supabase"])
    assert "mcp__supabase__*" in naive, "without the earlier registry the rerun would adopt our rules as the person's"


def test_undo_after_a_fragment_upgrade_keeps_the_persons_rule(cases):
    """Security review of the connect commit (3a): a rule that the person had, absent from the fragment the first run
    copied and present in a newer fragment, stays the person's on the rerun, so Undo never removes it."""
    v2 = gates.host_fragment(cases)
    mine = v2["permissions"]["ask"][0]
    v1 = json.loads(json.dumps(v2))
    v1["permissions"]["ask"].remove(mine)
    person = {"permissions": {"ask": [mine]}}
    first, already1, _ = gates.apply_fragment(person, v1, ["supabase"])
    assert already1 == []
    earlier = {"fragment": v1, "mcp_locked": ["supabase"], "already_present": already1}
    second, already2, _ = gates.apply_fragment(first, v2, ["supabase"], earlier=earlier)
    assert already2 == [mine]
    assert gates.undo_fragment(second, v2, already2, ["supabase"])["permissions"]["ask"] == [mine]
    section = (gen.REFERENCES / "connect.md.tmpl").read_text(encoding="utf-8")
    assert "as it is before Step 6 replaces it" in section


def test_undo_counts_secrets_first_and_removes_only_known_paths(skill):
    undo = skill.split("**Undo.**")[1].split("**Switch database.**")[0]
    assert undo.index("secret count") < undo.index("one Edit of `.claude/settings.local.json`")
    assert "any other path is not removed" in undo
    assert "no `/` and no `..` after `.datastack/local/`" in undo
    assert "find .datastack -type f ! -path .datastack/.gitignore" in undo
    s1 = skill.split("## Step 1: what the person wants")[1].split("**See the rules.**")[0]
    assert "secret count" in s1 and "kept when it is in `added.already_present`" in s1


def test_connect_stops_below_the_repository_root(body):
    step2 = body.split("## Step 2:")[1].split("## Step 3:")[0]
    assert "git rev-parse --show-prefix" in step2 and "#ds-connect-not-repo-root" in step2
    step6 = body.split("## Step 6:")[1].split("## Step 7:")[0]
    assert step6.index("confirm the fragment with four counts") < step6.index("mkdir -p .datastack/local/proposed-host && cp"), \
        "the copy of the fragment replaces the earlier one only after the Edit is confirmed (verifier of the review fix, 3a)"


def test_a_stop_of_step_7_never_counts_as_registered(body):
    assert "after a failure, a refusal or a stop of this step, `mode.verified_at`, `mode.role` and `smoke.ok` stay `null`" in body


def _format_example(section: str) -> str:
    block = section.split("## Format of `.datastack/local/connections.md`")[1].split("\n````\n")[0]
    return block.split("````markdown\n")[1]


def test_the_format_example_is_well_formed_and_not_yet_registered(section, spec):
    text = _format_example(section).replace("<ISO 8601>", "2026-11-12T19:00:00-03:00").replace("<x.y.z>", "2.1.323").replace("<alias>", "agendaflux")
    assert caselib.validate_connections_md(text, spec) == []
    assert caselib.is_registered(text, "agendaflux", spec) is False, "verification not finished"
    no_role = text.replace("verified_at: null", "verified_at: 2026-11-12T19:01:00-03:00").replace("ok: null", "ok: true")
    assert caselib.validate_connections_md(no_role, spec) == []
    assert caselib.is_registered(no_role, "agendaflux", spec) is False, "a Postgres registry without the verified role is not registered"
    done = no_role.replace("role: null", "role: supabase_read_only_user")
    assert caselib.is_registered(done, "agendaflux", spec) is True
    old_format = done.replace("role: supabase_read_only_user, ", "")
    assert "agendaflux: missing mode.role" in caselib.validate_connections_md(old_format, spec)
    assert caselib.is_registered(old_format, "agendaflux", spec) is False, "a registry written before mode.role runs the section again"
    for not_a_name in ("'null'", "'none'", "'None'", "' '", "''", "0"):
        assert caselib.is_registered(no_role.replace("role: null", f"role: {not_a_name}"), "agendaflux", spec) is False, not_a_name
    duck = done.replace("type: postgres ", "type: duckdb ").replace("role: supabase_read_only_user", "role: null").replace("recipe: mcp ", "recipe: duckdb_locked ")
    assert caselib.is_registered(duck, "agendaflux", spec) is True, "a DuckDB or file route has no role"
    assert caselib.is_registered(duck.replace("role: null, ", ""), "agendaflux", spec) is False, "the field itself is required on every route (prose = code)"
    assert caselib.validate_connections_md(done.replace("lock: none", "lock: maybe"), spec)
    assert caselib.validate_connections_md(done.replace("rls_tables: null\n", ""), spec) == ["agendaflux: missing rls_tables"]
    assert caselib.validate_connections_md(done.replace("params: {timeout_s: 60}", "params: {timeout_s: 60, password: x}"), spec)
    assert caselib.validate_connections_md(done.replace("datastack.connections/1", "datastack.connections/2", 1), spec)[0].startswith("BLOCKED")


# ---------------------------------------------------------------------------
# R6, A2, A8, A10, D89: the status line says only what the evidence holds
# ---------------------------------------------------------------------------
def test_the_access_label_is_split_by_cause_and_never_weaker(skill):
    """Founder's session of 2026-12-01: a read-only connection whose server had gained one tool said "writes possible"
    and advised connecting read-only. The label now says which of the three it is; what must hold (independent
    verifier): only the strict case says read only, a tool known to write keeps "writes possible", every label that is
    not read only ends the run with a concern, and the role advice is only for a role that can write."""
    check = skill.split("4. **Status line.**")[1].split("\n")[0]
    assert ("`status.read_only` only when the mode is `verified-read-only` and, on an MCP route, every tool the session shows for that server "
            "is in the alias's `tools.read` or `tools.sql`.") in check
    assert ("`status.new_tool` when the only thing against that is a tool the registry does not list (the server gained it after the connection): "
            "the mode is `verified-read-only`, the alias has its `tools` lists, and no tool the session shows for that server is in `tools.write` or carries a name known to write (") in check
    assert ("`status.writes_possible` in every other case: the mode is not `verified-read-only`, a tool the session shows for that server is in `tools.write` or carries "
            "one of those names, or an MCP route has no `tools` lists. Tools of other servers never count here.") in check, "a plugin of another vendor has tools with the same names"
    # 2026-12-08 (the reset of v0.0.1): the paragraph that turned the label into a final stop code, and its three lines
    # of advice, left with the stop codes of the skill that works with the data; the label stays on the status line.
    assert "**The access as a concern.**" not in skill and "concern." not in skill
    read_only = screen_row(skill, "status.read_only")
    for key in ("status.new_tool", "status.writes_possible", "status.asks_every", "status.asks_writes"):
        row = screen_row(skill, key)
        for lang in ("en", "pt", "es"):
            assert read_only[lang] not in row[lang].lower(), f"{key} ({lang}) could be read as the read-only label"
            assert "read_only" not in row[lang]


def test_a_tool_known_to_write_that_shows_up_after_the_connection_is_named_in_the_check(skill, cases):
    """First review round: the registry lists the tools of the day of the connection. A person who later takes
    `read_only` off the server gets `apply_migration` as a tool the registry does not list; it must read as "writes
    possible", so the names the table lists as writes are in the check itself, for every server."""
    check = skill.split("4. **Status line.**")[1].split("\n")[0]
    known = check.split("carries a name known to write (")[1].split(")")[0]
    writes = {n for eff in cases["recipes"]["mcp"]["tool_effects"].values() for n in eff.get("write", [])}
    assert writes and {n.strip("`") for n in known.split(", ")} == writes
    assert "apply_migration" in writes and "get_issues" not in writes
    reads = {n for eff in cases["recipes"]["mcp"]["tool_effects"].values() for kind in ("sql", "read") for n in eff.get(kind, [])}
    assert not writes & reads, "a name listed as a write for one server and as a read for another would fit two labels at once"


def test_the_text_table_of_the_check_sits_at_the_end_and_the_steps_stay_inside_what_survives_a_compaction(root):
    """The host puts back only the first 20,000 characters of a skill after it compacts a session (founder's session of
    2026-12-01). The table of the connection check, in three languages, sat before the first step; the lines added on
    that day pushed the queries' step past that mark in both doors. It now renders right before the checklist."""
    for name, heading in (("ds-connect", "## Step 1: what the person wants"),):
        text = (root / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        table, checklist = text.index("**Screen text** (`connect_check`)"), text.index("## Before you stop (checklist)")
        assert text.index(heading) < table < checklist and text.count("**Screen text** (`connect_check`)") == 1, name
        assert "right before the checklist at the end of this skill" in text.split("## Connection (first")[1].split("## Step 1")[0], name
        assert text.index(heading) < 20_000, f"{name}: {heading!r} starts at character {text.index(heading)}"
    # ds-investigate, on the short core since 2026-12-08, has no checklist: the table closes the skill, the check says
    # so, and the whole skill fits in what the host puts back.
    text = (root / "skills" / "ds-investigate" / "SKILL.md").read_text(encoding="utf-8")
    assert text.rstrip().endswith("|") and text.count("**Screen text** (`connect_check`)") == 1 and "## Before you stop (checklist)" not in text
    assert text.index("## Saved definitions") < text.index("**Screen text** (`connect_check`)") and len(text) <= 20_000
    check = text.split("## Connection (first")[1].split("## Queries")[0]
    assert "at the end of this skill." in check and "right before the checklist" not in check


def test_a_verified_server_that_gained_a_tool_goes_back_to_the_connect_section(cases):
    """Decision 1 of 2026-12-08: once the rule on every tool left, a tool the server gains has no rule at all. The
    check of every session compares the tools it sees with the registry's lists and, on a difference, sends the
    session to a reconfigure run, which locks before it verifies. It is text the skill follows, not a mechanism."""
    item = next(l for l in gen.render_connect_check(cases).splitlines() if l.startswith("3. "))
    assert ("(a) A server whose lock is the mark: every tool the session shows for it is in the alias's `tools` lists, and the command of item 2 shows under no "
            '`"allow"` an entry that names it (`mcp__<prefix>` alone, one that begins with `mcp__<prefix>__`, or a cut name that begins with `mcp__<prefix>` or is a beginning of it).') in item
    assert "a tool the registry does not list" in item and "run it as a reconfigure run, which puts the approval back on every tool before it verifies again" in item


def test_tool_effects_are_data_and_unknown_is_a_write(cases):
    execution_b = ["execute_sql", "generate_typescript_types", "get_advisors", "get_edge_function", "get_notebook", "get_project_url",
                   "get_publishable_keys", "list_branches", "list_edge_functions", "list_extensions", "list_migrations", "list_notebooks",
                   "list_tables", "query_logs", "run_notebook", "search_docs"]
    assert {gates.tool_effect(cases, "supabase", t) for t in execution_b} <= {"sql", "read"}, "execution B reads only"
    assert gates.tool_effect(cases, "supabase", "apply_migration") == "write", "A2"
    assert gates.tool_effect(cases, "supabase", "some_new_tool") == "write", "in doubt it is a write (D32)"
    # 2026-12-01: the server gained it on 2026-11-26; read by the vendor's own mark (source cited in the cases file), not by a run of ours
    assert gates.tool_effect(cases, "supabase", "get_issues") == "read"
    assert gates.tool_effect(cases, "neon", "run_sql") == "sql"


def test_status_line_rules(skill, section):
    check = skill.split("4. **Status line.**")[1].split("\n")[0]
    assert ("`status.line`, with `<access>` = `status.read_only`, `status.new_tool` or `status.writes_possible`, and `<asks>` = `status.asks_writes` for a server whose "
            "lock is the mark, `status.asks_every` for a server under `mcp__<prefix>__*`, for `psql` and for the Databricks CLI, `status.local_copy` on a DuckDB or file route; "
            "`<server>` is the server or the database") in check
    assert screen_row(skill, "status.line")["en"] == "Using <stack> · <alias> · <environment> · <access> · <asks>"
    assert screen_row(skill, "status.asks_every")["en"] == "queries to <server> ask for your approval"
    assert screen_row(skill, "status.asks_writes")["en"] == "dataStack's rule no longer asks on queries to <server>; what can change data asks first"
    assert [screen_row(skill, k)["en"] for k in ("status.read_only", "status.writes_possible")] == ["read only", "writes possible"]
    assert "`status.read_only` only when the mode is `verified-read-only`" in check and "`tools.write`" in check
    assert "plus ` · ` and `status.no_lock` for each server under `mcp.declined`" in check and screen_row(skill, "status.no_lock")["en"] == "<server> without a lock", "D90 item 4"
    assert "`bypass-rls`" in check and "`status.bypass_rls`" in check and "The status line is the last line." in check, "D89; HQ answer 6"
    assert screen_row(skill, "status.bypass_rls")["en"] == "Warning: reads every row, including rows protected by RLS"
    assert "ds-connect: <alias>" not in section


def test_d89_in_the_verification(cases):
    v = cases["recipes"]["postgres_verify"]
    flag = next(l for l in v["sql"].splitlines() if "AS dangerous_flag" in l)
    assert "rolbypassrls" not in flag and "FROM me)" in flag and "rolreplication" in flag
    me = v["sql"].splitlines()[0]             # the set every check reads (2026-12-09): the roles the user is a MEMBER of
    assert me.startswith("WITH me AS MATERIALIZED (") and "pg_catalog.pg_has_role(current_user, r.oid, 'MEMBER')" in me
    assert "AS bypass_rls" in v["sql"] and "bypass_rls = t" in v["warnings_when"]
    assert "bypass_rls" not in v["verified_read_only_when"]
    assert "PGC_USERSET" in v["informative_only"]


# ---------------------------------------------------------------------------
# D90: data servers without a lock run the section again
# ---------------------------------------------------------------------------
SUPA = ["mcp__supabase__execute_sql", "mcp__supabase__list_tables"]


def test_d90_new_data_server_without_rule_runs_the_section(cases):
    session = {"supabase": SUPA, "neon": ["mcp__neon__run_sql", "mcp__neon__list_projects"], "linear": ["mcp__linear__list_issues"]}
    out = "/p/.claude/settings.local.json:\"ask\"\n/p/.claude/settings.local.json:\"mcp__supabase__*\"\n"
    assert gates.data_servers_without_lock(cases, session, {"locked": ["supabase"], "declined": []}, ["supabase"], out) == ["neon"], \
        "neon runs SQL and has no rule; linear is not a data server"


@pytest.mark.parametrize("path", [".claude/settings.json", "/home/x/.claude/settings.json"])
def test_d90_rule_in_another_settings_file_counts(cases, path):
    out = f'{path}:"deny"\n{path}:"Read(.env)"\n{path}:"ask"\n{path}:"mcp__supabase__*"\n'
    assert gates.data_servers_without_lock(cases, {"supabase": SUPA}, {"locked": [], "declined": []}, ["supabase"], out) == []


def test_d90_an_allow_is_not_a_lock(cases):
    out = '.claude/settings.local.json:"allow"\n.claude/settings.local.json:"mcp__supabase__*"\n'
    assert gates.data_servers_without_lock(cases, {"supabase": SUPA}, {"locked": [], "declined": []}, ["supabase"], out) == ["supabase"]


def test_d90_declined_does_not_loop_and_shows_on_the_status_line(cases, skill):
    session = {"supabase": SUPA, "reports": ["mcp__reports__sql_query"]}
    out = '.claude/settings.local.json:"ask"\n.claude/settings.local.json:"mcp__supabase__*"\n'
    assert gates.data_servers_without_lock(cases, session, {"locked": ["supabase"], "declined": ["reports"]}, ["supabase"], out) == []
    assert "without a lock" in skill.split("4. **Status line.**")[1]


@pytest.mark.parametrize("tools,rule", [
    (["mcp__my_server__query", "mcp__my_server__list_tables"], "mcp__my_server__*"),
    (["mcp__plugin_vercel_vercel__list_projects", "mcp__plugin_vercel_vercel__get_project"], "mcp__plugin_vercel_vercel__*"),
    (["mcp__claude_ai_Claude_Docs__batch", "mcp__claude_ai_Claude_Docs__guide"], "mcp__claude_ai_Claude_Docs__*"),
    (["mcp__reports__v2__run", "mcp__reports__v2__list"], "mcp__reports__v2__*"),
    (["mcp__db__get__rows", "mcp__db__list"], "mcp__db__*"),
])
def test_d90_rule_comes_from_the_tool_names(tools, rule):
    assert gates.mcp_rule(gates.mcp_prefix(tools)) == rule


def test_d90_check_command_prints_keys_and_rules_only(tmp_path, cases):
    """The exact command of cases.yaml on real files: an env secret in the user file never reaches the output."""
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    (proj / ".claude/settings.local.json").write_text(json.dumps({"permissions": {"ask": ["Bash(*psql *)", "mcp__supabase__*"]}}, indent=2))
    (cfg / "settings.json").write_text(json.dumps({"env": {"API_TOKEN": "sk-very-secret"}, "permissions": {"allow": ["mcp__neon__*"]}}))
    cmd = cases["host_rules"]["claude-code"]["mcp_rule_check"]
    if sys.platform == "win32":
        pytest.skip("bash quoting of the host command is checked on macOS and Linux")
    r = subprocess.run(["bash", "-c", cmd], cwd=proj, capture_output=True, text=True, env={**os.environ, "CLAUDE_CONFIG_DIR": str(cfg)})
    assert "sk-very-secret" not in r.stdout + r.stderr
    kinds = gates.parse_mcp_rule_check(r.stdout)
    assert kinds["ask"] == {"mcp__supabase__*"} and kinds["allow"] == {"mcp__neon__*"}, r.stdout
    assert gates.decide_bash(cases, cmd) == "none", "the check itself triggers no rule of the fragment"
    assert ".claude.json" not in cmd


def test_the_mark_of_a_verified_server_is_its_lock_and_only_under_ask(tmp_path, cases):
    """Decision 1 of 2026-12-08: when postgres_verify clears the role, `mcp__<prefix>__*` gives way to a mark and to
    asks by name. The check of every door prints the mark with the same command and counts it as that server's lock;
    without the mark, a missing rule is a lost lock (D90) and the section runs again."""
    marker = cases["host_rules"]["claude-code"]["verified_marker"]
    assert marker == "datastack_verified_read_only" and gates.mcp_mark(cases, "supabase") == "mcp__supabase__datastack_verified_read_only"
    all_tools = {n for eff in cases["recipes"]["mcp"]["tool_effects"].values() for kind in eff.values() for n in kind}
    assert marker not in all_tools and "_" in marker, "no server has a tool of this name; a name with `_` is exempt from the host's unknown-tool check"
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    cfg = tmp_path / "cfg"
    cfg.mkdir()
    cmd = cases["host_rules"]["claude-code"]["mcp_rule_check"]
    session = {"supabase": SUPA + ["mcp__supabase__apply_migration"]}
    registry = {"locked": ["supabase"], "declined": []}
    assert "verified" not in cases["case_layout"]["connections"]["mcp_keys"], "lifted lives in the settings alone: the registry has no field that could disagree with them"
    assert '|"mcp__[A-Za-z0-9_*-]{1,200}"?|' in cmd, "the check prints every rule that names an MCP server or tool: any of them under allow can let a call through once the rule on every tool leaves"

    def check(perms: dict, other: dict | None = None, project: dict | None = None) -> str:
        (proj / ".claude/settings.local.json").write_text(json.dumps({"permissions": perms}, indent=2))
        (cfg / "settings.json").write_text(json.dumps(other or {}))
        if project is not None:
            (proj / ".claude/settings.json").write_text(project if isinstance(project, str) else json.dumps(project))
        elif (proj / ".claude/settings.json").exists():
            (proj / ".claude/settings.json").unlink()
        return subprocess.run(["bash", "-c", cmd], cwd=proj, capture_output=True, text=True, env={**os.environ, "CLAUDE_CONFIG_DIR": str(cfg)}).stdout

    if sys.platform == "win32":
        pytest.skip("bash quoting of the host command is checked on macOS and Linux")
    before = {"permissions": {"deny": ["Read(.env)"], "ask": ["Bash(*psql *)", "mcp__supabase__*", "mcp__neon__*"], "allow": []}}
    with pytest.raises(TypeError):
        gates.lift_verified(cases, before, "supabase", [])     # the check's output is required: a caller cannot lift without having looked for an allow
    lifted, already = gates.lift_verified(cases, before, "supabase", ["apply_migration", "deploy_edge_function"], check_output=check(before["permissions"]))
    assert already == [] and lifted["permissions"]["ask"] == ["Bash(*psql *)", "mcp__supabase__datastack_verified_read_only", "mcp__supabase__apply_migration",
                                                               "mcp__supabase__deploy_edge_function", "mcp__neon__*"], "only the route server, in place, nothing else moved"
    assert lifted["permissions"]["deny"] == ["Read(.env)"] and before["permissions"]["ask"][1] == "mcp__supabase__*", "the input is not changed"
    out = check(lifted["permissions"])
    assert '"mcp__supabase__datastack_verified_read_only"' in out and '"mcp__supabase__apply_migration"' in out and "Read(.env)" not in out and "psql" not in out, "the mark and the asks by name are printed; nothing that is not an MCP name is"
    assert gates.data_servers_without_lock(cases, session, registry, ["supabase"], out) == []
    assert gates.verified_servers(cases, out) == ["supabase"]
    # the rule and the mark both gone: a lost lock, the section runs again
    gone = {**lifted["permissions"], "ask": [r for r in lifted["permissions"]["ask"] if "datastack_verified" not in r]}
    assert gates.data_servers_without_lock(cases, session, registry, ["supabase"], check(gone)) == ["supabase"]
    # the mark under "allow" or "deny" holds nothing; the mark of another server is not this server's
    for kind in ("allow", "deny"):
        out = check({"ask": ["Bash(*psql *)"], kind: [gates.mcp_mark(cases, "supabase")]})
        assert gates.data_servers_without_lock(cases, session, registry, ["supabase"], out) == ["supabase"], kind
        assert gates.verified_servers(cases, out) == []
    out = check({"ask": [gates.mcp_mark(cases, "supabase_x"), gates.mcp_mark(cases, "supa")]})
    assert gates.data_servers_without_lock(cases, session, registry, ["supabase"], out) == ["supabase"]
    # a reconfigure run wrote the rule back beside a mark that stayed: the server asks on every tool, and is read so
    out = check({"ask": ["mcp__supabase__*", gates.mcp_mark(cases, "supabase")]})
    assert gates.data_servers_without_lock(cases, session, registry, ["supabase"], out) == [] and gates.verified_servers(cases, out) == []
    # a rule the person wrote is theirs: it is never lifted; and a rule that is not there is not "lifted" into a mark
    assert gates.lift_verified(cases, before, "supabase", ["apply_migration"], already_present=["mcp__supabase__*"], check_output="") == (before, [])
    assert gates.lift_verified(cases, {"permissions": {"ask": ["Bash(*psql *)"]}}, "supabase", ["apply_migration"], check_output="")[0] == {"permissions": {"ask": ["Bash(*psql *)"]}}
    # an ask by name the person already had is kept for added.already_present, and Undo leaves it
    had = {"permissions": {"ask": ["mcp__supabase__apply_migration", "mcp__supabase__*"]}}
    lifted, already = gates.lift_verified(cases, had, "supabase", ["apply_migration", "deploy_edge_function"], check_output=check(had["permissions"]))
    assert already == ["mcp__supabase__apply_migration"]
    assert lifted["permissions"]["ask"] == ["mcp__supabase__apply_migration", "mcp__supabase__datastack_verified_read_only", "mcp__supabase__deploy_edge_function"]
    empty = {"permissions": {"deny": [], "ask": [], "allow": []}}
    undone = gates.undo_fragment(lifted, empty, already, mcp_locked=["supabase"], write_tools={"supabase": ["apply_migration", "deploy_edge_function"]})
    assert undone["permissions"]["ask"] == ["mcp__supabase__apply_migration"], "what the person had stays; the mark and our asks by name leave"
    # An allow of the person's that names the server, in any file the check reads, stops the lift. First pass of the
    # verifier (2026-12-09): inert under the rule on every tool, it ran a DELETE with no prompt and no classifier once
    # the rule left. Second pass: the host honours more spellings than the first fix printed, and with `mcp__supabase`
    # in `.claude/settings.json` a real session lifted. Every spelling it measured as live is here.
    live = ("mcp__supabase", "mcp__supabase__*", "mcp__supabase__execute_sql", "mcp__supabase__exec*", "mcp__supabase__*_sql", "mcp__supabase__run_notebook",
            "mcp__supabase__list_tables")
    for theirs in live:
        for where in ("local", "project", "user"):
            proj_file = {"permissions": {"allow": [theirs]}} if where == "project" else None
            out = check({"ask": before["permissions"]["ask"], "allow": [theirs] if where == "local" else []},
                        other={"permissions": {"allow": [theirs]}} if where == "user" else None, project=proj_file)
            assert gates.allow_over(cases, out, "supabase") == [theirs], (theirs, where)
            assert gates.lift_verified(cases, before, "supabase", ["apply_migration"], check_output=out) == (before, []), (theirs, where)
    # another server's allow is not this server's, a longer server name included; a rule name may hold a colon
    out = check({"ask": before["permissions"]["ask"], "allow": ["mcp__neon__*", "mcp__supabase_dev__execute_sql", "mcp__supabasex", "mcp__my-db"]})
    assert gates.allow_over(cases, out, "supabase") == [] and gates.allow_over(cases, out, "neon") == ["mcp__neon__*"] and gates.allow_over(cases, out, "my-db") == ["mcp__my-db"]
    assert gates.lift_verified(cases, before, "supabase", [], check_output=out)[0] != before
    # Third pass of the verifier (2026-12-09): the first wider regex (`"mcp__[^"]*"`) printed 4 of 12 planted secrets, each a
    # value or a piece of a value that began with mcp__. The command prints only what has the shape of a rule name.
    planted = {"env": {"A": "mcp__c4 CANARY-1", "B": "mcp__https://u:CANARY-2@mcp.example.invalid", "C": "x \"mcp__esc CANARY-3 tail\"", "D": "mcp__" + "k" * 300 + "CANARY-5"},
               "hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": "sh -c \"mcp__tool --token CANARY-4\""}]}]},
               "permissions": {"allow": ["mcp__neon__run_sql"]}}
    out = check({"ask": ["mcp__supabase__*"]}, other=planted)
    assert "CANARY" not in out and "example.invalid" not in out and "--token" not in out and '"mcp__neon__run_sql"' in out
    assert all(l.rpartition(':"')[2].rstrip('"') in ("ask", "allow", "deny") or l.rpartition(':"')[2].startswith("mcp__") for l in out.splitlines())
    assert sum(len(l.rpartition(':"')[2]) for l in out.splitlines()) < 400, "of a value that begins with mcp__ only its first run is printed, 200 characters at most"
    # Fourth check (2026-12-09): with the closing quote required, what the command could not print whole was hidden, and
    # the lift was made over an allow padded past the cap (live on the host: SQL by rule, DELETE included) and over a tool
    # name written with a JSON escape. Printed cut, each still names its server and holds the lift.
    for raw in ('"mcp__supabase__e' + "*" * 200 + '"', '"mcp__supabase__execute\\u005fsql"'):
        out = check(before["permissions"], project='{"permissions": {"allow": [' + raw + ']}}')
        assert gates.allow_over(cases, out, "supabase") and gates.lift_verified(cases, before, "supabase", [], check_output=out) == (before, []), raw[:40]
    # Fifth check (2026-12-09): a name printed cut is no rule. Under "ask" or "deny" it was read as the server's lock or
    # mark (`mcp__supabase__*.x` printed as `"mcp__supabase__*`); under "allow" a cut inside the prefix was not counted
    # (a JSON escape between the separator underscores, live on the host by decoding) and the lift was made.
    for entry in ("mcp__supabase__*.x", "mcp__supabase__*(*)", "mcp__supabase__* ", "mcp__supabase__*:x"):
        out = check({"ask": ["Bash(*psql *)", entry]})
        assert '"mcp__supabase__*\n' in out + "\n" and gates.data_servers_without_lock(cases, session, registry, ["supabase"], out) == ["supabase"], entry
    out = check({"ask": [gates.mcp_mark(cases, "supabase") + ".x"]})
    assert gates.verified_servers(cases, out) == [] and gates.data_servers_without_lock(cases, session, registry, ["supabase"], out) == ["supabase"]
    out = check({"ask": [gates.mcp_mark(cases, "supabase"), "mcp__supabase__*.x"]})
    assert gates.verified_servers(cases, out) == ["supabase"], "a cut wildcard beside the real mark does not turn the server back into one that asks on every tool"
    for raw in ('"mcp__supabase\\u005f_*"', '"mcp__supa\\u0062ase"', '"mcp__supabase__\\u002a"'):
        out = check(before["permissions"], project='{"permissions": {"allow": [' + raw + ']}}')
        assert gates.allow_over(cases, out, "supabase") and gates.lift_verified(cases, before, "supabase", [], check_output=out) == (before, []), raw
    out = check(before["permissions"], project='{"permissions": {"allow": []}, "hooks": {"PreToolUse": [{"matcher": "mcp__neon__.*"}]}}')
    assert gates.allow_over(cases, out, "supabase") == [], "another server's cut name does not hold this server's lift"
    assert 'a name printed without its closing `"` was cut by the command and is no rule, never a lock and never a mark' in (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    out = check(before["permissions"], project=None)
    guide = (gen.SRC / "references" / "hosts" / "claude-code.md").read_text(encoding="utf-8")
    assert "reconfigure the connection in `ds-connect`; its Undo does the opposite" in guide, "fourth check: Undo does not put the approval back, it takes every rule out"
    for needle in ("The approval on every query, once lifted (Decision 1 of 2026-12-08).", "Yes, and don't ask again", "started by a flag of the command line",
                   "a session in which neither `ds-connect` nor `ds-investigate` runs (the root skill alone included)", "Claude Code itself still asks"):
        assert needle in guide, "third pass: the limits of the lift were in the cases file alone, where nobody reads them: " + needle
    # A first run or a reconfigure run leaves nothing lifted: every mark leaves and its server gets the rule back, the
    # route server or any other (first pass: a change of route left the former server's mark, read as its lock), and
    # the asks by name of the lift leave with the mark (second pass: Undo missed them after a change of route, and a
    # second lift took dataStack's own ask for one the person had). What the person had stays, a repeated entry too.
    two = {"permissions": {"ask": ["Bash(*psql *)", "Bash(*psql *)", gates.mcp_mark(cases, "supabase"), "mcp__supabase__apply_migration", "mcp__supabase__get_logs",
                                   "mcp__neon__*", gates.mcp_mark(cases, "old"), "mcp__old__drop", gates.mcp_mark(cases, "old"), 7]}}
    back = gates.relock_marks(cases, two, write_tools={"supabase": ["apply_migration", "get_logs"], "old": ["drop"], "neon": ["run_sql"]}, already_present=["mcp__supabase__get_logs"])
    assert back["permissions"]["ask"] == ["Bash(*psql *)", "Bash(*psql *)", "mcp__supabase__*", "mcp__supabase__get_logs", "mcp__neon__*", "mcp__old__*", 7]
    assert gates.verified_servers(cases, check({"ask": [r for r in back["permissions"]["ask"] if isinstance(r, str)]})) == [] and two["permissions"]["ask"][2].endswith(marker)
    both = gates.relock_marks(cases, {"permissions": {"ask": ["mcp__supabase__*", gates.mcp_mark(cases, "supabase")]}})
    assert both["permissions"]["ask"] == ["mcp__supabase__*"], "a mark beside its own rule: the rule is not written twice"
    back["permissions"]["ask"].remove(7)
    again, _, _ = gates.apply_fragment(back, empty, mcp_locked=["supabase", "neon", "old"])
    assert again["permissions"]["ask"] == back["permissions"]["ask"], "the Edit of Step 6 after it adds nothing twice"
    # lift, reconfigure, lift again, Undo: nothing of dataStack's is left and nothing of the person's is taken
    s1, a1 = gates.lift_verified(cases, before, "supabase", ["apply_migration"], check_output=check(before["permissions"]))
    s2 = gates.relock_marks(cases, s1, write_tools={"supabase": ["apply_migration"]}, already_present=a1)
    assert s2 == before
    s3, a3 = gates.lift_verified(cases, s2, "supabase", ["apply_migration", "new_tool"], check_output=check(s2["permissions"]))
    assert a3 == [] and gates.undo_fragment(s3, empty, a3, mcp_locked=["supabase", "neon"], write_tools={"supabase": ["apply_migration", "new_tool"]}, cases=cases)["permissions"]["ask"] == ["Bash(*psql *)"]
    # a short run (a new data server, a lock of an earlier version) over a lifted server: the mark is its lock, and it
    # gets no rule on every tool beside it (second pass: the reference wrote one, against the text of Step 5)
    short, _, _ = gates.apply_fragment(s3, empty, mcp_locked=["supabase", "neon", "fresh"], marks=cases)
    assert "mcp__supabase__*" not in short["permissions"]["ask"] and "mcp__fresh__*" in short["permissions"]["ask"] and gates.mcp_mark(cases, "supabase") in short["permissions"]["ask"]


@pytest.mark.parametrize("shell", ["bash", "zsh"])
def test_d90_check_succeeds_whatever_files_exist_and_reads_only_files(tmp_path, cases, shell):
    """Founder's session of 2026-12-01: the earlier single grep exited 2 in a project without `.claude/settings.json`
    and the host showed "1 failed" at the start of every skill. The command now reads each file that exists, alone.
    A directory left at a settings path is not read into (the host's own grep searched it and printed rules the host
    never loads: independent verifier, 2026-12-01)."""
    if sys.platform == "win32" or not shutil.which(shell):
        pytest.skip(f"no {shell} here")
    cmd = cases["host_rules"]["claude-code"]["mcp_rule_check"]
    proj, cfg = tmp_path / "proj", tmp_path / "cfg with space"
    proj.mkdir()
    cfg.mkdir()
    run = lambda: subprocess.run([shell, "-c", cmd], cwd=proj, capture_output=True, text=True, env={**os.environ, "CLAUDE_CONFIG_DIR": str(cfg)})  # noqa: E731
    r = run()
    assert (r.returncode, r.stdout, r.stderr) == (0, "", ""), "no settings file anywhere: nothing printed, nothing failed"
    (proj / ".claude").mkdir()
    (proj / ".claude/settings.local.json").write_text(json.dumps({"permissions": {"ask": ["mcp__supabase__*"]}}, indent=2))
    r = run()
    assert r.returncode == 0 and r.stderr == "", "one of the three files is the usual case"
    assert gates.parse_mcp_rule_check(r.stdout) == {"ask": {"mcp__supabase__*"}, "allow": set(), "deny": set()}
    (cfg / "settings.json").write_text(json.dumps({"permissions": {"allow": ["mcp__neon__*"]}}))
    (proj / ".claude/settings.json").mkdir()
    (proj / ".claude/settings.json/planted.json").write_text(json.dumps({"permissions": {"ask": ["mcp__neon__*"]}}, indent=2))
    r = run()
    assert r.returncode == 0 and r.stderr == ""
    assert gates.parse_mcp_rule_check(r.stdout) == {"ask": {"mcp__supabase__*"}, "allow": {"mcp__neon__*"}, "deny": set()}, "a folder is not a settings file"
    (proj / ".claude/settings.local.json").write_text("{}")
    assert run().returncode == 0, "a file with no rule at all"
    # The grep of this test refuses a folder by itself; the host's own grep searches into it. What keeps the folder
    # out is the test for a regular file, so its text is pinned (first review round).
    assert '; do [ -f "$f" ] && grep -oHE ' in cmd and cmd.endswith('"$f" 2>/dev/null; done; true')
    if os.geteuid() != 0:
        (proj / ".claude/settings.local.json").chmod(0)
        r = run()
        (proj / ".claude/settings.local.json").chmod(0o644)
        assert (r.returncode, r.stderr) == (0, ""), "a file that cannot be read: no line, no error; no lock seen means the connect section runs again"


@pytest.mark.parametrize("shell", ["bash", "zsh"])
def test_the_look_at_the_registry_succeeds_with_no_registry_yet(tmp_path, skill, cases, shell):
    """First session of 2026-12-01 on Claude Code 2.1.334: the look at a registry that did not exist yet was a `cat`
    that exited 1, the first thing a new person saw ("Read 1 file · 1 failed")."""
    if not shutil.which(shell):
        pytest.skip(f"no {shell} here")
    cmd = re.search(r"Look at the registry with exactly `([^`]+)`", skill).group(1)
    r = subprocess.run([shell, "-c", cmd], cwd=tmp_path, capture_output=True, text=True)
    assert (r.returncode, r.stdout, r.stderr) == (0, "", "")
    (tmp_path / ".datastack" / "local").mkdir(parents=True)
    (tmp_path / ".datastack" / "local" / "connections.md").write_text("---\nschema: datastack.connections/1\n---\n")
    r = subprocess.run([shell, "-c", cmd], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0 and "schema: datastack.connections/1" in r.stdout
    assert gates.decide_bash(cases, cmd) == "none", "no Bash rule of the fragment matches its text (the emulation knows only those rules)"
    assert re.findall(r"\d?>>?\s*[^\s;]+", cmd) == ["2>/dev/null"], "it only reads"


def test_the_look_before_the_batch_succeeds_in_a_project_that_holds_nothing_of_it(tmp_path, section, cases):
    """Journey session of 2026-12-01 (Claude Code 2.1.334): with no command given, the section listed folders that a
    fresh project does not have, and the first thing the run showed was a failed command (11 of 15 sessions of the
    batch of 2026-11-28 had one like it)."""
    cmd = re.search(r"prints nothing in a project that has neither: `([^`]+)`", section).group(1)
    for shell in ("bash", "zsh"):
        if shutil.which(shell):
            r = subprocess.run([shell, "-c", cmd], cwd=tmp_path, capture_output=True, text=True)
            assert (r.returncode, r.stdout, r.stderr) == (0, "", ""), shell
    (tmp_path / ".datastack/local/proposed-host").mkdir(parents=True)
    (tmp_path / ".datastack/.gitignore").write_text("local/\ncases/*/raw/")       # no newline at the end: the copy's line comes first, so nothing glues to it
    (tmp_path / ".datastack/local/proposed-host/claude-code.json").write_text("{}")
    r = subprocess.run(["bash", "-c", cmd], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.splitlines() == [".datastack/local/proposed-host/claude-code.json", "local/", "cases/*/raw/"]
    assert gates.decide_bash(cases, cmd) == "none", "no Bash rule of the fragment matches its text (the emulation knows only those rules)"
    assert re.findall(r"\d?>>?\s*[^\s;]+", cmd) == ["2>/dev/null", "2>/dev/null"], "it only reads: nothing is redirected anywhere but the errors, away"


def test_the_settings_check_of_the_host_guide_succeeds_when_the_last_file_is_absent(tmp_path):
    """The loop ended in `done`, and its last file never exists on macOS: exit 1 and "1 failed" on the first run
    (17 of 17 saved first sessions that ran it)."""
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    cmd = re.search(r"settings check, two keys only, in the four scopes: `(for f in .*?; done; true)`", guide).group(1)
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.local.json").write_text('{"permissions": {"defaultMode": "auto"}, "env": {"API_TOKEN": "sk-very-secret"}}')
    r = subprocess.run(["bash", "-c", cmd], cwd=tmp_path, capture_output=True, text=True, env={**os.environ, "CLAUDE_CONFIG_DIR": str(tmp_path / "none")})
    assert r.returncode == 0 and '"defaultMode": "auto"' in r.stdout.replace('":"', '": "') and "sk-very-secret" not in r.stdout + r.stderr


def test_d90_check_and_honest_label_are_in_the_check_and_the_host_guide(skill, section, cases):
    rules = cases["host_rules"]["claude-code"]
    assert rules["mcp_rule_check"] in skill
    guide = (SKILL_DIR / "references/hosts/claude-code.md").read_text(encoding="utf-8")
    assert rules["mcp_rule_check_honest_label"] in guide, "D90 item 5: the honest label stays verbatim in the host guide"
    assert rules["mcp_rule_check_honest_label"] not in _step(section, 8)


def test_d90_generic_tool_names_are_not_data(cases, skill, section):
    """Founder retest 2026-11-12, item 2: a docs connector with a `query` tool was locked as data. Data server = the
    route server, one in the registry, or one with a SQL tool of a specific name."""
    assert cases["recipes"]["mcp"]["sql_tools"] == ["execute_sql", "run_sql", "run_sql_transaction", "sql_query"]
    docs = ["mcp__claude_ai_Claude_Docs__query", "mcp__claude_ai_Claude_Docs__batch", "mcp__claude_ai_Claude_Docs__guide"]
    session = {"supabase": SUPA, "claude_ai_Claude_Docs": docs, "nb": ["mcp__nb__run_notebook"], "wh": ["mcp__wh__sql_query"]}
    out = '.claude/settings.local.json:"ask"\n.claude/settings.local.json:"mcp__supabase__*"\n'
    assert gates.data_servers_without_lock(cases, session, {"locked": [], "declined": []}, ["supabase"], out) == ["wh"]
    assert gates.data_servers_without_lock(cases, {"reports": ["mcp__reports__query"]}, {"locked": [], "declined": []}, ["reports"], "") == ["reports"], \
        "the route server is data whatever its tool names"
    for text in (skill, section):
        assert "`query`" not in text.split("A data server")[1].split("\n")[0]


def test_the_end_shows_no_command_to_type(section):
    """Founder retest 2026-11-12, item 2: the final lines never show an English command such as "server X is not data"."""
    s8 = _step(section, 8)
    assert "These lines never show a command or a phrase for the person to type other than `/ds-connect`" in s8
    assert "is not data" not in s8.split("These lines never show")[0]


# ---------------------------------------------------------------------------
# Stops, anchors, gitignore, setup
# ---------------------------------------------------------------------------
def test_every_troubleshooting_anchor_exists(root, body):
    anchors = set(re.findall(r"#(ds-connect-[a-z-]+)", body))
    assert len(anchors) >= 12, anchors
    doc = (root / "docs/troubleshooting.md").read_text(encoding="utf-8")
    headings = set(re.findall(r"^### (ds-connect-[a-z-]+)\s*$", doc, re.M))
    assert anchors <= headings, anchors - headings
    for a in headings:
        sec = doc.split(f"### {a}")[1].split("\n### ")[0]
        assert ("Kept:" in sec and "Fix:" in sec) or "Warning" in sec or "not a stop" in sec, a


def test_stop_table_carries_the_needs_contract(section):
    table = section.split("## Stops")[1].split("## Safety lines")[0]
    rows = [l for l in table.splitlines() if l.startswith("| `")]
    assert len(rows) >= 12
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert len(cells) == 6 and cells[4].split(",")[0] in ("ask-human", "fix-and-retry", "retry") and cells[5].startswith("`#ds-connect-"), row


def test_gitignore_lines_match_cases_yaml(section, cases):
    for line in cases["case_layout"]["gitignore_lines"]:
        assert f"`{line}`" in section, line


def test_honest_labels_and_never_promote(section):
    for needle in ("**Never alter the application's privileges**", "The mode is never promoted by hand", "later skills stop before every write (D10)",
                   "not a control; the mode comes only from `postgres_verify`", "`DONE_WITH_CONCERNS` (`#ds-connect-unverified-role`)",
                   "`host_net: no-ask`", "method `duckdb_locked`", "the `PGOPTIONS` of the direct recipe is part of the recipe"):
        assert needle in section, needle


def test_setup_links_ds_connect_and_prunes_the_old_link(tmp_path):
    """R1: ./setup links ds-connect in both hosts; on the rerun after the rename the old ds-setup link (into this checkout)
    goes, while an entry of the same name that is not ours stays (GStack setup:1099, 1137-1146)."""
    checkout = make_checkout(tmp_path / "datastack", with_fixture_skill=False, init_git=False)
    home = tmp_path / "home"
    home.mkdir()
    shutil.copytree(SKILL_DIR, checkout / f"skills/{OLD_NAME}")
    assert run([str(checkout / "setup")], env={"HOME": str(home)}).returncode == 0
    claude, agents = home / ".claude/skills", home / ".agents/skills"
    assert (claude / OLD_NAME / "SKILL.md").is_file() and (agents / OLD_NAME / "SKILL.md").is_file()
    shutil.move(str(checkout / f"skills/{OLD_NAME}"), str(checkout / "skills/ds-connect"))   # the rename an upgrade brings
    other = tmp_path / "elsewhere"
    other.mkdir()
    os.symlink(other, agents / "ds-mine")   # a person's link that is not ours
    r = run([str(checkout / "setup")], env={"HOME": str(home)})
    assert r.returncode == 0, r.stdout + r.stderr
    for root_dir in (claude, agents):
        assert not (root_dir / OLD_NAME).exists() and not (root_dir / OLD_NAME).is_symlink(), root_dir
        entry = root_dir / "ds-connect"
        assert (entry / "SKILL.md").is_file() and (entry / "references/connect.md").is_file()
        if sys.platform != "win32":
            assert entry.is_symlink() and entry.resolve() == (checkout / "skills/ds-connect").resolve()
    assert (agents / "ds-mine").is_symlink(), "never touches an entry that is not ours"
    r = run([str(checkout / "setup"), "--status"], env={"HOME": str(home)})
    assert r.returncode == 0 and "claude-skills  ds-connect" in r.stdout and OLD_NAME not in r.stdout


def test_a_person_owned_old_name_is_never_pruned(tmp_path):
    checkout = make_checkout(tmp_path / "datastack", with_fixture_skill=False, init_git=False)
    shutil.copytree(SKILL_DIR, checkout / "skills/ds-connect")
    home = tmp_path / "home"
    mine = home / ".claude/skills" / OLD_NAME
    mine.mkdir(parents=True)
    (mine / "SKILL.md").write_text("the person's own skill\n")
    assert run([str(checkout / "setup")], env={"HOME": str(home)}).returncode == 0
    assert (mine / "SKILL.md").read_text() == "the person's own skill\n"


# ---------------------------------------------------------------------------
# Post-commit review of 8b786fb (.local/review-ds-connect.md): findings 1, 3, 4, 5, 6, 11, 16
# ---------------------------------------------------------------------------
CP = 'mkdir -p .datastack/local/proposed-host && cp "<this skill\'s directory>/references/hosts/<the fragment file of the route>" .datastack/local/proposed-host/claude-code.json'


def test_finding_1_the_copy_comes_before_the_edit_only_in_a_fresh_project(section):
    """In a fresh project the copy precedes the Edit (after it, the ask on .datastack/local/ would prompt on the copy:
    a third prompt, against 2 approved). With a registry, the rule already there, or an earlier copy, the order
    stays: counts first, so an earlier copy is never replaced before the Edit is confirmed (review 3a; verifier P3)."""
    s6 = _step(section, 6)
    order = s6.split("\n\n")[1]
    assert order.index("`.datastack/.gitignore`") < order.index("in a fresh project only, the copy of the fragment") < order.index("the pointed Edit of `.claude/settings.local.json`")
    assert s6.count(CP) == 1
    fresh = next(l for l in s6.splitlines() if l.startswith("- **Fresh project**"))
    other = next(l for l in s6.splitlines() if l.startswith("- **Every other run**"))
    assert "(all three: there is no registry, the settings read in Step 5 carry no `Edit(.datastack/local/**)` under `ask`, and `.datastack/local/proposed-host/claude-code.json` does not exist)" in fresh
    assert "before the Edit, right after `.datastack/.gitignore`" in fresh
    assert "This is narrower than the first run of Step 1: a registry of any kind, verified or not, is never this case." in fresh
    assert "(a registry exists, or the rule is already there, or an earlier copy exists): only with the counts confirmed" in other
    assert "before the Edit is confirmed the earlier copy stays, because Step 5 of the next run reads it" in other
    assert s6.index("confirm the fragment with four counts") < s6.index("- **Every other run**")
    assert "Very first run" not in section and "very first run" not in section, "no name that collides with Step 1's first run"
    s5 = _step(section, 5)
    assert "with no registry a copy found at that path decides nothing: a run that stopped before its registry was written left it, and no entry counts as dataStack's" in s5


def test_the_copy_command_also_keeps_the_line_in_gits_info_exclude(section, cases):
    """0.1.1 (HQ, 2026-12-23): `.datastack/.gitignore` was the only thing that kept the registry and a saved verdict out
    of the person's git, and nothing checked it again. The command of the copy now starts with the chain that adds
    `**/.datastack/local/` to the repository's `info/exclude` when it is not there (GStack `review/greptile-triage.md`:
    `git rev-parse --git-path info/exclude`, a line appended only when missing). It rides on the copy because that
    command already asks in the modes that ask; the chain comes first, so what the command returns is the copy's. The
    chain itself runs, in three shells, in tests/t0/test_ds_review_change.py."""
    from tests.t0.test_ds_review_change import EXCLUDE
    s6 = _step(section, 6)
    assert s6.count(f"`{EXCLUDE}; {CP}`") == 1 and s6.count(EXCLUDE) == 1
    assert gates.decide_bash(cases, f"{EXCLUDE}; {CP}") == "none", "no rule of the fragment asks on it or denies it"
    for needle in ("What comes before `mkdir` is not the copy", "it does nothing outside a git repository, prints nothing unless git's `info` folder is missing (then one error line, and no line added), and what the command returns is still what the copy returned",
                   "Only when the classifier of auto mode blocks this command: send it once more from `mkdir` on.",
                   "the copy of the fragment (below; its command also keeps one line in git's own `info/exclude`)"):
        assert needle in s6, needle
    safety = section.split("## Safety lines")[1]
    assert "One thing is outside `added`: the line `**/.datastack/local/` in the repository's `info/exclude` (Step 6), which only tells git to ignore that folder and which Undo leaves." in safety


def test_a_copy_without_a_registry_never_decides_ownership(cases):
    """Verifier P3-2, as the reference reads it: the copy is evidence only together with a registry. A fresh-project
    run whose Edit was refused leaves a copy; the next run has no registry, so nothing of it counts as dataStack's and
    Undo keeps every rule the person had."""
    frag = gates.host_fragment(cases)
    person = {"permissions": {"deny": ["Read(.env)"], "ask": ["Bash(git push *)"]}}
    applied, already, _ = gates.apply_fragment(person, frag)          # no registry = no `earlier`, whatever is on disk
    assert set(already) == {"Read(.env)", "Bash(git push *)"}
    undone = gates.undo_fragment(applied, frag, already)["permissions"]
    assert undone["deny"] == ["Read(.env)"] and undone["ask"] == ["Bash(git push *)"]
    wrong, already_wrong, _ = gates.apply_fragment(person, frag, earlier={"fragment": frag, "mcp_locked": [], "already_present": []})
    assert already_wrong == [], "what the section must never do: read a copy as an earlier run's without its registry"


def test_findings_3_4_5_in_the_connection_check(cases):
    check = gen.render_connect_check(cases)
    item = lambda n: next(l for l in check.splitlines() if l.startswith(f"{n}. "))
    goes_on = "go on only after it ends `DONE` or `DONE_WITH_CONCERNS`."
    assert item(1).endswith(goes_on) and item(2).endswith("(it adds only the missing rules); " + goes_on), "finding 3: the same sentence, verbatim"
    assert item(3).endswith(goes_on), "the same sentence closes the item that verifies again"
    assert item(4).startswith("4. **Status line.** Skip this item when the `connect` section ran in this execution: its last line already was the status line. Otherwise one line"), "finding 4"
    assert "**Concerns carry (D4).**" not in check, "finding 5 was about the final stop code of the skill that works with the data; it has none since 2026-12-08"


def test_every_session_verifies_the_access_again_before_its_first_query(root, cases, skill, section):
    """Finding 6 of the review of 8b786fb said the opposite (reconfirm by the sentinel columns of each probe, never a
    new verification: D25, D62). Decision 1 of 2026-12-08 amends it: with the approval on every query lifted, what
    holds a write is the database role alone, so every session asks the database again. Text, not a mechanism."""
    check = gen.render_connect_check(cases)
    assert "**Reconfirmed, not verified again (D25, D62).**" not in check and "sentinel" not in check
    item = next(l for l in check.splitlines() if l.startswith("3. "))
    for needle in ("3. **Still what was verified (once in each session).** Skip this item when the `connect` section verified the access in this execution (a first run or a reconfigure run; its two short runs verify nothing).",
                   "(b) A route whose mode is `verified-read-only`, before the first query of the session (a skill that sends none never runs it). On Postgres: run `postgres_verify` through the route, as `references/postgres-verify.md` gives it",
                   "On Databricks: the proof of `references/stacks/databricks.md`, refused as it says.",
                   "its row is clear by the rule of that file and its `role` equals `mode.role`",
                   "a check that fails, another role, an error, the call refused): no query; say `verify.changed`"):
        assert needle in item, needle
    core = skill.split("## Core rules")[1].split("## ")[0]
    assert "`postgres_verify` runs inside the `connect` section and, once in each session, in the connection check (Decision 1 of 2026-12-08)." in core
    assert "every later session runs `postgres_verify` again before its first query" in _step(section, 7)
    assert "Decision 1 of 2026-12-08" in cases["recipes"]["postgres_verify"]["reconfirm"] and "not a mechanism" in cases["recipes"]["postgres_verify"]["reconfirm"]


def test_the_connect_section_says_in_which_file_the_recipe_is(root, cases):
    """Founder, 2026-12-06 (D): the section named the recipe `postgres_verify` "of the cases file" and no file, and in 4
    of 6 first sessions `claude-fable-5-2` looked for it with a recursive grep over the folder of the skill. Since
    2026-12-08 the statement ships as a small file of each skill (every session runs it now, and the cases file is
    59 KB): the section, the Postgres guide and the connection check name that file."""
    r = cases["recipes"]["postgres_verify"]
    assert gen.render_postgres_verify(cases) == (root / "src" / "references" / "postgres-verify.md").read_text(encoding="utf-8")
    for name in ("ds-connect", "ds-investigate"):
        for tree in ("skills", "skills-agents"):
            section = (root / tree / name / "references" / "connect.md").read_text(encoding="utf-8")
            guide = (root / tree / name / "references" / "stacks" / "postgres-managed.md").read_text(encoding="utf-8")
            recipe = (root / tree / name / "references" / "postgres-verify.md").read_text(encoding="utf-8")
            assert r["sql"].rstrip("\n") in recipe and r["definer_list_sql"].rstrip("\n") in recipe and r["verified_read_only_when"] in recipe, (tree, name)
            for text in (section, guide):
                assert "`references/postgres-verify.md`" in text and "`definer_list_sql`" in text, (tree, name)
                assert "the one line of `~/.datastack/install`" not in text.split("postgres_verify")[1][:600], (tree, name)
            assert "of the cases file" not in section and "no search is needed" in section, (tree, name)
            assert "`references/postgres-verify.md`" in (root / tree / name / "SKILL.md").read_text(encoding="utf-8"), (tree, name)
    assert {"sql", "definer_list_sql"} <= set(cases["recipes"]["postgres_verify"]), "the keys the section names are the ones the file has"


# The whole vocabulary of the two verification statements. A word that is not here is a finding: an edit that brings
# a new keyword, function, type or alias has to add it here, in sight (the independent check of 2026-12-09 passed a
# lower-case `from`, `TABLE x`, `NATURAL JOIN` and `to_regclass('x')` through a reader that listed what was forbidden).
VERIFY_WORDS = {"WITH", "AS", "MATERIALIZED", "SELECT", "FROM", "JOIN", "ON", "WHERE", "AND", "OR", "EXISTS", "ANY", "ALL", "ARRAY",
                "ORDER", "BY", "OPERATOR", "coalesce", "current_user", "session_user", "false"}
VERIFY_FUNCTIONS = {"bool_or", "count", "current_database", "current_setting", "has_any_column_privilege", "has_database_privilege",
                    "has_function_privilege", "has_schema_privilege", "has_sequence_privilege", "has_table_privilege", "left",
                    "pg_backend_pid", "pg_has_role"}
VERIFY_RELATIONS = {"pg_class", "pg_database", "pg_extension", "pg_namespace", "pg_proc", "pg_roles", "pg_shdepend", "pg_stat_activity",
                    "pg_user_mappings"}
VERIFY_TYPES = {"name", "oid", "regclass", "text", "char_"}        # char_ stands for "char", see the reader
VERIFY_ALIASES = {"a", "c", "d", "db", "e", "me", "n", "p", "r", "um"}
VERIFY_COLUMNS = {"a.pid", "a.usename", "c.oid", "c.relkind", "c.relowner", "c.relrowsecurity", "d.dbid", "d.deptype", "d.refclassid",
                  "d.refobjid", "db.datname", "db.oid", "e.extname", "me.oid", "me.rolbypassrls", "me.rolcreatedb", "me.rolcreaterole",
                  "me.rolname", "me.rolreplication", "me.rolsuper", "n.nspname", "n.oid", "p.oid", "p.proname", "p.pronamespace",
                  "p.prosecdef", "r.oid", "r.rolbypassrls", "r.rolcreatedb", "r.rolcreaterole", "r.rolname", "r.rolreplication",
                  "r.rolsuper", "um.umuser"}
VERIFY_LITERALS = {".", "CREATE", "EXECUTE", "INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER", "INSERT, UPDATE, REFERENCES", "MEMBER",
                   "UPDATE, USAGE", "USAGE", "S", "f", "m", "o", "p", "r", "v", "dblink", "postgres_fdw", "information_schema", "pg_catalog",
                   "pg_", "pg_temp_", "pg_toast_temp_", "pg_catalog.pg_authid", "pg_catalog.pg_settings", "transaction_read_only",
                   "default_transaction_read_only", "pg_checkpoint", "pg_create_subscription", "pg_database_owner",
                   "pg_execute_server_program", "pg_maintain", "pg_read_server_files", "pg_signal_backend",
                   "pg_use_reserved_connections", "pg_write_all_data", "pg_write_server_files"}


def unqualified_names(sql: str) -> list[str]:
    """What in a verification statement is outside its listed vocabulary, could be looked up through the
    search_path, or is decided by a setting of the session. Empty for the two statements as written. It reads names
    and operators against closed lists (words, functions, relations, types, columns, string literals); it does not
    judge which listed literal or column goes where, nor the numbers: the live cases of T1 do."""
    import re
    found = []
    if re.search(r"[^\x00-\x7f]", sql) or ";" in sql:
        found.append("a character outside ASCII, or a second statement")
    found += [f"a string literal outside the list: {lit}" for lit in re.findall(r"'((?:[^']|'')*)'", sql) if lit not in VERIFY_LITERALS]
    if "\\" in sql:
        found.append("a backslash: what it means in a string depends on standard_conforming_strings")
    for m in re.finditer(r"::\s*pg_catalog\.reg\w+", sql):          # 'x'::regclass resolves x by the search_path
        if not re.search(r"'pg_catalog\.\w+'\s*$", sql[:m.start()]):
            found.append(f"a reg* cast of something that is not a 'pg_catalog.name' literal: …{sql[max(m.start() - 30, 0):m.start()]}")
    bare = re.sub(r"'(?:[^']|'')*'", "''", sql)                      # string literals out
    bare = bare.replace('pg_catalog."char"', "pg_catalog.char_")
    if '"' in bare:
        found.append("a quoted name other than pg_catalog.\"char\"")
    bare = re.sub(r"OPERATOR\(pg_catalog\.[=<>!~|]+\)", " OPERATOR ", bare)
    found += [f"an operator outside OPERATOR(pg_catalog.…): {m}" for m in re.findall(r"[=<>~!+/%^&|#@?`$-]|\*(?!\))|(?<!\()\*|(?<!:):(?!:)", bare)]
    found += [f"a cast to a type without pg_catalog.: {c}" for c in re.findall(r"::\s*(?!pg_catalog\.)([\w.]*)", bare)]
    bare = re.sub(r"\bAS\s+(?!MATERIALIZED\b)[a-z_]+\s*(?=,|$)", " ", bare, flags=re.M)        # the names of the row's columns
    for m in re.finditer(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", bare):
        word, before = m.group(), bare[:m.start()]
        parts = word.split(".")
        if len(parts) == 1 and word in VERIFY_WORDS:
            continue
        if len(parts) == 1 and word in VERIFY_ALIASES:              # an alias alone: only where it is declared
            declared = re.search(r"pg_catalog\.\w+\s+$", before) or (
                word == "me" and sql.startswith("WITH me AS MATERIALIZED (") and re.search(r"(?:^WITH|\b(?:FROM|JOIN))\s+$", before))
            if not declared:
                found.append(f"a bare name where a relation could be read: {word} after …{before[-25:]!r}")
        elif len(parts) == 2 and parts[0] == "pg_catalog" and parts[1] in VERIFY_FUNCTIONS | VERIFY_RELATIONS | VERIFY_TYPES:
            in_place = (re.match(r"\s*\(", bare[m.end():]) if parts[1] in VERIFY_FUNCTIONS else
                        re.search(r"\b(?:FROM|JOIN)\s+$", before) if parts[1] in VERIFY_RELATIONS else
                        re.search(r"::\s*$", before) and not re.match(r"\s*[(']", bare[m.end():]))
            if not in_place:
                found.append(f"a listed name out of its place (function before '(', relation after FROM or JOIN, type after '::'): {word}")
        elif word in VERIFY_COLUMNS:
            if re.match(r"\s*\(", bare[m.end():]):
                found.append(f"a call through an alias: {word}")
        else:
            found.append(f"a word outside the vocabulary of the statement: {word}")
    found += [f"a relation that is not pg_catalog.<name> or the CTE: {r}" for r in re.findall(r"\b(?:FROM|JOIN)\s+(?!pg_catalog\.\w|me\b)(\S+)", bare)]
    if not (re.search(r"\bFROM\s+pg_catalog\.", bare) and "::" in bare and " OPERATOR " in bare):
        found.append("the reader found no relation, cast or operator: it is not reading the statement")
    return found


def test_every_name_of_the_verification_statements_is_schema_qualified(cases):
    """Measured on 2026-12-09 (T1 has the live cases): with unqualified names a schema ahead of pg_catalog in the
    search_path made a role that writes come out all clear. So: every function call carries `pg_catalog.`, every
    relation and every type too, every operator is written `OPERATOR(pg_catalog.<op>)`, a name inside a `regclass`
    literal carries its schema, and every word of the statement is in a list this file holds. The two independent
    checks of the same day found, each time, edits that the reader of the moment let through; they are cases here."""
    import re
    recipe = cases["recipes"]["postgres_verify"]
    for key in ("sql", "definer_list_sql"):
        assert unqualified_names(recipe[key]) == [], key
    sql = recipe["sql"]
    spots = [m.start() for m in re.finditer(r"pg_catalog\.", sql)]
    missed = [sql[max(i - 25, 0):i + 40] for i in spots if not unqualified_names(sql[:i] + sql[i + len("pg_catalog."):])]
    assert len(spots) > 90 and missed == [], "each qualifier, taken out alone, is noticed"
    unwrapped = [m for m in re.finditer(r"OPERATOR\(pg_catalog\.([=<>!~|]+)\)", sql) if not unqualified_names(sql[:m.start()] + m.group(1) + sql[m.end():])]
    assert unwrapped == [], "each operator, unwrapped alone, is noticed"
    ext = "FROM pg_catalog.pg_extension e"
    assert sql.count(ext) == 1
    edits = {                                             # each one changed a verdict or a parse tree on a live server
        "the reg* literal without its schema": sql.replace("'pg_catalog.pg_authid'", "'pg_authid'"),
        "a reg* cast through text": sql.replace("'pg_catalog.pg_authid'::pg_catalog.regclass", "'pg_authid'::pg_catalog.text::pg_catalog.regclass"),
        "to_regclass": sql.replace("'pg_catalog.pg_authid'::pg_catalog.regclass", "pg_catalog.to_regclass('pg_authid')"),
        "a lower-case from": sql.replace(ext, "from pg_extension e"),
        "a lower-case join": sql.replace("JOIN me ON me.oid OPERATOR(pg_catalog.=) d.refobjid", "join pg_roles me ON me.oid OPERATOR(pg_catalog.=) d.refobjid"),
        "a comma join": sql.replace(ext, ext + ", pg_catalog.pg_roles x"),
        "a comma join with AS": sql.replace(ext, "FROM pg_catalog.pg_extension AS e, pg_extension x"),
        "a comma join of a bare name that is an alias elsewhere": sql.replace(ext, ext + ", c"),
        "a comma after JOIN … ON": sql.replace("ON n.oid OPERATOR(pg_catalog.=) p.pronamespace", "ON n.oid OPERATOR(pg_catalog.=) p.pronamespace, pg_extension x"),
        "TABLE name": sql.replace("FROM pg_catalog.pg_extension e WHERE", "FROM pg_catalog.pg_extension e WHERE EXISTS (TABLE pg_extension) AND"),
        "NATURAL JOIN": sql.replace("JOIN pg_catalog.pg_namespace n ON", "NATURAL JOIN pg_catalog.pg_namespace n ON"),
        "a typed literal with no space": sql.replace("'pg_temp_'::pg_catalog.text", "text'pg_temp_'"),
        "a visibility function": sql.replace("WHERE c.relrowsecurity", "WHERE pg_catalog.pg_table_is_visible(c.oid) AND c.relrowsecurity"),
        "an operator named ?": sql.replace("WHERE c.relrowsecurity AND", "WHERE c.relrowsecurity ? 1 AND"),
        "current_schema": sql.replace("current_user AS role", "current_schema AS role"),
        "a call through an alias": sql.replace("WHERE p.prosecdef", "WHERE p.is_definer()"),
        "a function in the place of a column": sql.replace("WHERE p.prosecdef", "WHERE p.is_definer"),
        "regclass called as a function": sql.replace("'pg_catalog.pg_authid'::pg_catalog.regclass", "pg_catalog.regclass('pg_authid')"),
        "regclass in front of a literal": sql.replace("'pg_catalog.pg_authid'::pg_catalog.regclass", "pg_catalog.regclass 'pg_authid'"),
        "two literals that join into another schema": sql.replace("'pg_catalog.pg_authid'", "'zz'\n'pg_catalog.pg_authid'"),
        "a relation named by text": sql.replace("pg_catalog.has_table_privilege(me.oid, c.oid,", "pg_catalog.has_table_privilege(me.oid, 'orders',"),
        "a name outside ASCII": sql.replace(ext, ext + ", ф"),
        "a second statement": sql + ";\nSELECT 1",
        "a shorter privilege list": sql.replace("'INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER'", "'TRIGGER'"),
        "the search_path read as a value": sql.replace("pg_catalog.current_setting('transaction_read_only')", "pg_catalog.current_setting('search_path')"),
    }
    for construct in ("a.pid IS NOT DISTINCT FROM d.dbid", "CASE a.pid WHEN d.dbid THEN 1 END", "a.pid BETWEEN 1 AND 2", "a.usename ILIKE 'pg_'",
                      "a.pid + 1", '"count"(*)', "name 'pg_'", "a.pid IN (1, 2)", "a.pid = 1", "a.usename || 'pg_'", "a.usename LIKE 'pg\\_%'"):
        assert unqualified_names(sql + "\n     , a.pid, a.usename, d.dbid, 'pg_'") == [], "the columns and the literal of the constructs are listed: only the construct is new"
        edits[construct] = sql + "\n     , " + construct
    for name, edited in edits.items():
        assert edited != sql and unqualified_names(edited), name
    assert "role_switched = f" in recipe["verified_read_only_when"] and "session_user OPERATOR(pg_catalog.<>) current_user" in sql
    assert ("(SELECT pg_catalog.count(*) FROM pg_catalog.pg_stat_activity a WHERE a.pid OPERATOR(pg_catalog.=) pg_catalog.pg_backend_pid()"
            " AND a.usename OPERATOR(pg_catalog.=) session_user) OPERATOR(pg_catalog.<>) 1") in sql, \
        "SET SESSION AUTHORIZATION leaves the login role only in the session's own activity row; a row without a name counts as switched"
    assert sql.count("'MEMBER'") == 1 and recipe["definer_list_sql"].count("'MEMBER'") == 1, "which listed literal goes where is not the reader's: the membership test is held here and in T1"
    helper = recipe["definer_list_sql"]
    assert unqualified_names(helper.replace("FROM pg_catalog.pg_roles r", "FROM me r")), "the helper has no CTE: `me` there would be a relation of the path"
