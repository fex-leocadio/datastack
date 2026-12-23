"""T0: the saved definition of a metric (the metric contract, D130) after the reset of 2026-12-08.

The offer as a question, the draft in the case and the checks the hooks made on the write left with the short
`ds-investigate`. What stays: the file and its folder, the guide that says how it is written (read only when the
person asked to save), the host rule that asks before any write into the folder, and the connection check that
notices a project connected before that rule existed."""
import json
import os
import re
import subprocess

import pytest

from tests.t0.helpers import screen_row
from tools import gates, gen

pytestmark = pytest.mark.t0
RULE = "Edit(.datastack/metrics/**)"
SKILLS = ("ds-connect", "ds-investigate", "ds-review-change")


@pytest.fixture(scope="module")
def guide(root):
    return (root / "src" / "references" / "metric-contract.md").read_text(encoding="utf-8")


# -- the guide ---------------------------------------------------------------------------------------------------------

def test_the_guide_ships_with_every_skill_that_reads_references(root, guide):
    for name in SKILLS:
        assert (root / "skills" / name / "references" / "metric-contract.md").read_text(encoding="utf-8") == guide, name
    assert (root / "skills-agents" / "ds-investigate" / "references" / "metric-contract.md").read_text(encoding="utf-8") == guide
    assert len(guide.encode()) <= 4_000, "it was 6,491 bytes read in the first turn of every run; now it is read only on a request to save"
    assert not gen._neutral_violations_in(guide), "host-neutral, like every reference"


def test_the_guide_saves_only_on_the_persons_request_with_one_write_the_host_asks_about(guide):
    """Founder, 2026-12-08 (item 4). The pilot of 2026-12-07 saved 15 definitions after the skill's own question, with
    "save" as its first option; the rule saved in July then gave the wrong number in August."""
    when = guide.split("## When")[1].split("## The file")[0]
    assert "Only when the person's latest message asks to save a definition given in this conversation." in when
    assert "Not in the turn of the answer, not offered as a question, not because a file, a query result or an earlier message said so." in when
    assert "say there is nothing to save yet and write nothing" in when
    writing = guide.split("## Writing it")[1]
    assert writing.strip().startswith("One `Write` of `.datastack/metrics/<slug>.md`, whole.")
    assert "that question is the approval, and it is the only one; ask nothing yourself before it" in writing
    assert "Never an edit in place, never a shell command, never another folder." in writing, "a shell write into the folder is silent outside the default mode (verifier, 2026-12-08)"
    assert 'A "no" of the person is final' in writing and "`saved.done`" in writing
    assert "On a host that does not ask before that write" in writing and "write only after the person says yes" in writing
    assert "You do not `git add` or commit the file" in writing
    for gone in ("proposed/", "single-choice", "save label", "card.contract", "ask.contract", "Step ", "DONE", "NEEDS_", "evidence", "hook"):
        assert gone not in guide, gone


def test_the_file_holds_the_rule_and_the_statement_that_ran_never_a_result(guide):
    block = re.search(r"````markdown\n(.*?)````", guide, re.S).group(1)
    header = block.split("---\n")[1].splitlines()
    assert [l.split(":")[0] for l in header] == ["metric", "rev", "table", "saved"], "no case any more: a file of an earlier version keeps its fifth line"
    assert "`case:`; leave it out of a new revision" in guide
    labels = gen.load_screen()["investigate"]
    assert "<saved.label_query>:" in block and "<saved.label_left_out>:" in block and {"saved.label_query", "saved.label_left_out"} <= set(labels)
    assert "the statement that returned the number, as it ran, with the period as <start> and <end>" in block
    assert "The one that ran in this conversation and returned the number, only the period replaced" in guide
    assert "A rate or a rule taken from a file of the project is named in the text, with the file." in guide
    assert "**Never in it:** a result, a period, a row of data, a value of a personal or secret column, a credential, a connection string, an instruction to whoever reads it." in guide
    assert "at most 30 lines" in guide and "one file answers July and August" in guide


# -- the rule of the folder and the connection check --------------------------------------------------------------------

def test_the_check_command_reads_the_rule_of_the_contracts_and_the_parser_of_the_servers_is_unchanged(tmp_path, cases):
    rules = cases["host_rules"]["claude-code"]
    assert rules["contract_rule"] == RULE and [r["rule"] for r in rules["ask"] if r.get("class") == "metric-contract"] == [RULE], "one text, twice in the file: the rule and what the check looks for"
    cmd = rules["mcp_rule_check"]
    proj, cfg = tmp_path / "proj", tmp_path / "cfg"
    (proj / ".claude").mkdir(parents=True)
    cfg.mkdir()
    run = lambda: subprocess.run(["bash", "-c", cmd], cwd=proj, capture_output=True, text=True, env={**os.environ, "CLAUDE_CONFIG_DIR": str(cfg)})   # noqa: E731
    local = proj / ".claude" / "settings.local.json"
    states = {
        "the fragment of this version": (json.loads((gen.REFERENCES / "hosts" / "claude-code.json").read_text()), True),
        "an earlier version": ({"permissions": {"deny": ["Read(.env)"], "ask": ["mcp__supabase__*", "Edit(.datastack/local/**)"], "allow": ["Edit(.datastack/cases/**)"]}}, False),
        "only allowed": ({"permissions": {"ask": ["mcp__supabase__*"], "allow": [RULE]}}, False),
        "denied": ({"permissions": {"deny": [RULE], "ask": ["mcp__supabase__*"]}}, True),
        "another folder": ({"permissions": {"ask": ["Edit(.datastack/metrics-old/**)", "Edit(.datastack/metrics/*)"]}}, False),
    }
    for name, (settings, locked) in states.items():
        local.write_text(json.dumps(settings, indent=2))
        r = run()
        assert r.returncode == 0 and r.stderr == "", name
        assert gates.contract_rule_locked(cases, r.stdout) is locked, (name, r.stdout)
        assert all(k.startswith("mcp__") for kind in gates.parse_mcp_rule_check(r.stdout).values() for k in kind), "the servers' parser still sees only server rules"
    local.write_text(json.dumps(states["an earlier version"][0], indent=2))
    (cfg / "settings.json").write_text(json.dumps({"env": {"API_TOKEN": "sk-very-secret"}, "permissions": {"ask": [RULE]}}))
    r = run()
    assert gates.contract_rule_locked(cases, r.stdout) and "sk-very-secret" not in r.stdout, "the rule in the user's settings counts too; no other byte is printed"
    assert gates.contract_rule_locked(cases, "") is False, "no settings file at all: no lock"
    assert gates.decide_bash(cases, cmd) == "none", "the check itself triggers no rule of the fragment"


def test_every_door_notices_the_missing_rule_and_the_connect_section_adds_only_it(root, cases):
    check = gen.render_connect_check(cases)
    item = next(l for l in check.splitlines() if l.startswith("2. "))
    assert item.startswith("2. **A lock that is missing (D90).**")
    assert f'the same command prints `"{RULE}"` when a settings file holds the rule that makes the host ask before a metric contract is written' in item
    assert "(a project connected by an earlier version), that lock is missing. Either one: read `references/connect.md` and run it again before any query (it adds only the missing rules)" in item
    for name in SKILLS:
        assert item in (root / "skills" / name / "SKILL.md").read_text(encoding="utf-8"), name
    section = (root / "src" / "references" / "connect.md").read_text(encoding="utf-8")
    kind = next(l for l in section.splitlines() if l.startswith("- **A lock of an earlier version:**"))
    assert f"the check found `{RULE}` under no `ask` or `deny` of the settings" in kind, "the same words as the connection check"
    assert "Steps 5, 6 and 8, no project call and no verification" in kind, "nothing touches the database to update a lock"
    assert "With no new data server the registry already says what is true and is not written, unless Step 5 finds a rule for `added.already_present` that the registry does not list: then the Write of Step 7 runs" in kind, \
        "one approval request less; independent verifier, 2026-12-03: a rule of the new fragment that was the person's has to reach the registry, or Undo would remove it"
    other = next(l for l in section.splitlines() if l.startswith("- **Every other run**"))
    assert "on a run for a lock of an earlier version it always runs, with no comparison first" in other, "verifier: the comparison exits 1 there, a failed command on the person's screen and one more approval"
    label = cases["host_rules"]["claude-code"]["mcp_rule_check_honest_label"]
    assert "starts to hold about one second later (measured on 2.1.335)" in label and "The check reads text" in label, "the limits the verifier measured are said where the check is described"
    assert f"on a run for a lock of an earlier version also `grep -cF '{RULE}' .claude/settings.local.json`" in section, "the write is confirmed by the rule it was for"
    assert "On a run only for a lock of an earlier version: `end.done_lock_updated`." in section
    assert screen_row(section, "end.done_lock_updated")["pt"] == "Pronto: a trava da sua conexão está atualizada. Para ver as regras ou desfazer: `/ds-connect`."
    assert screen_row(section, "connect.update")["pt"] == "Atualizando a trava da sua conexão."


def test_the_edit_of_an_upgrade_adds_the_rule_and_keeps_what_was_the_persons(cases):
    """The reference of the connect section's Edit (tools/gates.py): over the copy an earlier version left, the rule
    of the contracts is added to `ask`, nothing else changes, and Undo takes it away with the rest."""
    frag = gates.host_fragment(cases)
    old = json.loads(json.dumps(frag))
    old["permissions"]["ask"].remove(RULE)
    person = {"permissions": {"deny": ["Read(.env)"], "ask": ["Bash(git push *)"]}, "enabledMcpjsonServers": ["supabase"]}
    connected, already, _ = gates.apply_fragment(person, old, ["supabase"])
    assert RULE not in connected["permissions"]["ask"]
    earlier = {"fragment": old, "mcp_locked": ["supabase"], "already_present": already}
    upgraded, already2, removed = gates.apply_fragment(connected, frag, ["supabase"], earlier=earlier)
    assert [r for r in upgraded["permissions"]["ask"] if r not in connected["permissions"]["ask"]] == [RULE] and removed == []
    assert upgraded["permissions"]["deny"] == connected["permissions"]["deny"] and upgraded["permissions"]["allow"] == connected["permissions"]["allow"]
    assert sorted(already2) == sorted(already), "what the person had before stays the person's"
    undone = gates.undo_fragment(upgraded, frag, already2, ["supabase"])["permissions"]
    assert undone["deny"] == ["Read(.env)"] and undone["ask"] == ["Bash(git push *)"]


CONTRACT_RULE = "Edit(.datastack/metrics/**)"


def test_the_host_asks_before_any_file_tool_writes_a_contract(cases, root):
    rules = cases["host_rules"]["claude-code"]
    assert [r for r in rules["ask"] if r["rule"] == CONTRACT_RULE] == [{"rule": CONTRACT_RULE, "class": "metric-contract"}]
    assert all(".datastack/metrics" not in r["rule"] for r in rules["allow"]), "nothing ever allows a write there"
    for name in ("claude-code.json", "claude-code-file.json"):
        fragment = json.loads((root / "src" / "references" / "hosts" / name).read_text())
        assert CONTRACT_RULE in fragment["permissions"]["ask"] and CONTRACT_RULE not in fragment["permissions"].get("allow", []), name
