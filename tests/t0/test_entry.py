"""T0: the way in (step 3 of the plan to v0.0.1): the root skill, the descriptions the host lists, the first step the
installer prints, the hand-over from the first connection to the first door, and the sentence that says how to unlock.

Decisions: D44 (the root skill carries the name of the checkout), D77 (the first door), D95 (the connection first),
D96 (screen text from the catalog), D120 as amended on 2026-11-29 (the root is an index that routes by rule; no hook),
and the founder's decisions of 2026-12-02 and 2026-12-04. What a model does with these texts is the E2E's to say
(`tests/e2e/entry_sessions.py`); these tests pin the lines that can never be missing or wrong.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.e2e import counters
from tests.t0.helpers import make_checkout, run, screen_row, setup_args, setup_dirs
from tools import gates, gen

pytestmark = pytest.mark.t0
symlinks = pytest.mark.skipif(sys.platform == "win32", reason="symlink install is not the Windows path (D55: copies)")

PACKAGE = gen.package_skills(gen.SKILLS)
QUOTED = re.compile(r'"([^"]+)"')


def description(name: str) -> str:
    path = gen.ROOT / "SKILL.md" if name == gen.ROOT_SKILL else gen.SKILLS / name / "SKILL.md"
    return str(gen.split_frontmatter(path.read_text(encoding="utf-8"))[0]["description"])


@pytest.fixture(scope="module")
def root_skill() -> str:
    return (gen.ROOT / "SKILL.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# A4: the root skill routes by rule, with the Skill tool; its one hook is the refusal every skill declares (HQ, 2026-12-08)
# ---------------------------------------------------------------------------
ROOT_HOOK = 'test -x "$HOME/.datastack/bin/ds-hook" && test ! -e "$HOME/.datastack/hooks-off" || exit 0; exec bash "$HOME/.datastack/bin/ds-hook" reads'


def test_the_root_is_rendered_small_and_carries_only_its_four_keys(root_skill):
    fm, body = gen.split_frontmatter(root_skill)
    assert list(fm) == ["name", "description", "license", "hooks"] and fm["name"] == "datastack" == gen.ROOT_SKILL, "D44; no allowed-tools: it reads no file"
    # HQ, 2026-12-08: one rule, every skill of dataStack holds a shell read of a secret back from the moment it loads.
    # The root has one rendering (it is the checkout itself), so its command also leaves when setup --no-hooks ran.
    assert fm["hooks"] == {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": ROOT_HOOK, "timeout": 25}]}]}
    assert body.startswith(gen.HEADER)
    assert len(root_skill.splitlines()) <= gen.ROOT_MAX_LINES and len(root_skill) <= 8000, "a router: it must cost little to load before the skill that works"
    assert "Core rules" not in body and "Before you stop (checklist)" not in body and "references/" not in body, "it runs nothing: no core, no checklist, no reference"
    assert gen.neutral_body_violations(root_skill) == [], "D16 adj. 4"


def test_the_root_has_one_rule_per_skill_of_the_package_and_names_no_other(root_skill):
    body = gen.split_frontmatter(root_skill)[1]
    route = body.split("## Route")[1].split("\n## ")[0]
    rules = re.findall(r"^\d\. \*\*.*?: `(ds-[a-z-]+)`", route, re.M)
    assert sorted(rules) == PACKAGE, "every skill that ships has its rule in the front door, and only those"
    assert rules == ["ds-connect", "ds-review-change", "ds-investigate"], ("three skills since 2026-12-20 (HQ and Fex): the connection first, then the review "
                                                                           "of a change (a diff is named, so it is tried before the open question), then the question; there is no catch-all")
    named = set(re.findall(r"`(ds-[a-z-]+)`", body)) | set(re.findall(r"`/(ds-[a-z-]+)`", body))
    assert named == set(PACKAGE), "a skill that does not ship is never named"
    assert "Route only to the skills of this package: " + ", ".join(f"`{n}`" for n in PACKAGE) in body


RULES = [
    "1. **The connection itself** (connect or switch the database, see or undo what the connection locked, the status of the connection): `ds-connect`.",
    "2. **A change to a query or a dbt model, to review before it is merged** (a diff, a branch or a pull request, and what it does to a number): `ds-review-change`.",
    "3. **A question about the business that the data answers, or a number that looks wrong** (\"how much\", \"how many\", \"what was the total\", "
    "two figures that do not match, a total that looks strange): `ds-investigate`.",
]


def test_what_each_rule_of_the_root_says_is_pinned_word_for_word(root_skill):
    """The founder's definition of 2026-12-08 (D1 as amended): the root is the index of two skills. A request that is
    neither the connection nor a question about the business is answered by the model itself, with no skill named
    for it, so the two rules are pinned whole and nothing of what left is named."""
    body = gen.split_frontmatter(root_skill)[1]
    route = body.split("## Route")[1].split("\n## ")[0]
    assert [line for line in route.splitlines() if re.match(r"\d\. ", line)] == RULES
    assert "The first rule that fits decides, with no question first:" in route
    assert not re.search(r"x-ray|raio-x|discovery|first door", body, re.I), "nothing of what left v0.0.1 is named, in the text or in the index"
    assert ("Sends a business question or a number that looks wrong to ds-investigate, a change to a query to review before the merge to ds-review-change "
            "and the connection to ds-connect; anything else it leaves to you.") in description(gen.ROOT_SKILL)


def test_the_root_loads_the_skill_itself_and_asks_nothing(root_skill):
    body = gen.split_frontmatter(root_skill)[1]
    assert "Load that skill with the Skill tool (on a host without that tool, the way that host loads a skill), in this same turn" in body
    assert "passing only the request in the person's words, nothing added and nothing left out." in body
    assert "Write no text before the call, and never a command for the person to type." in body
    assert "ask no question of your own" in body and "with no question first" in body
    assert "AskUserQuestion" not in body and "single-choice question" not in body
    assert ("- **The person asks what dataStack does or which skills it has, or typed the command with no request:** answer with the index and nothing else, "
            "in the language of their message: `index.title`, then `index.investigate`, `index.review-change` and `index.connect`, one per line. Those four lines are the whole answer: "
            "nothing before them and nothing after, and no question.") in body
    assert ("- **Anything else** (a request about data that no rule fits, code, a text): answer it directly, as you would if this skill had not loaded. "
            "Name no skill for it.") in body, "D1 as amended on 2026-12-08: the model answers alone, with no mention of a skill to come"
    prose = body.split("**Screen text**")[0]                                     # the catalog's table apart
    assert "Stop with `DONE`" not in prose and "stop code" not in prose, "the root carries no core: it has no stop code to write"
    assert "You run no query and ask no question of your own" in body


def test_the_root_index_comes_from_the_catalog_with_one_line_per_skill(root_skill):
    screen = gen.load_screen()["root"]
    assert sorted(k for k in screen if k != "index.title") == sorted("index." + n[3:] for n in PACKAGE), "one index line per skill of the package"
    for name in PACKAGE:
        row = screen_row(root_skill, "index." + name[3:])
        assert row and all(text.startswith(f"`/{name}`: ") for text in row.values()), name
    assert screen_row(root_skill, "index.title")["pt"].startswith("O que o dataStack faz hoje.")
    for words in ("previs", "forecast", "pronóstico", "migra"):
        assert not any(words in text.lower() for row in screen.values() for text in row.values()), "the index promises only what ships (D113)"


def test_no_router_by_hook_is_registered(root):
    """D120 as amended on 2026-11-29: in v0.0.1 the root routes by its own text; the hook waits until it can be measured."""
    for rel in ("setup", "bin/ds-hook", "bin/ds-hook-lib.sh", "bin/ds-hook-guard.sh", "SKILL.md", "SKILL.md.tmpl"):
        assert "UserPromptSubmit" not in (root / rel).read_text(encoding="utf-8"), rel
    assert list(gen.split_frontmatter((root / "SKILL.md.tmpl").read_text(encoding="utf-8"))[0]["hooks"]) == ["PreToolUse"], "its one hook refuses a read; it routes nothing"


def test_the_generator_refuses_a_root_that_forgets_a_skill_or_carries_the_core():
    tmpl = (gen.ROOT / "SKILL.md.tmpl").read_text(encoding="utf-8")
    assert gen.render_root(tmpl, PACKAGE) == (gen.ROOT / "SKILL.md").read_text(encoding="utf-8")
    with pytest.raises(gen.GenError, match="no rule for"):
        gen.render_root(tmpl, PACKAGE + ["ds-plan-model"])
    with pytest.raises(gen.GenError, match="it only routes"):
        gen.render_root(tmpl.replace("# datastack\n", "# datastack\n\n<!-- ds:nucleus -->\n", 1), PACKAGE)
    with pytest.raises(gen.GenError, match="may not"):
        gen.render_root(tmpl.replace("license: MIT\n", "license: MIT\nallowed-tools: [Read]\n", 1), PACKAGE)
    with pytest.raises(gen.GenError, match="hooks must be a mapping"):
        gen.render_root(tmpl.split("hooks:\n")[0] + "---\n" + tmpl.split("\n---\n", 1)[1], PACKAGE)
    with pytest.raises(gen.GenError, match="its hook is `ds-hook reads`"):
        gen.render_root(tmpl.replace('ds-hook" reads', 'ds-hook" arm', 1), PACKAGE)
    with pytest.raises(gen.GenError, match="its hook is `ds-hook reads`"):
        gen.render_root(tmpl.replace(' && test ! -e "$HOME/.datastack/hooks-off"', "", 1), PACKAGE)
    with pytest.raises(gen.GenError, match="timeout"):
        gen.render_root(tmpl, PACKAGE, hook_timeout_min=26)
    with pytest.raises(gen.GenError, match="must be named"):
        gen.render_root(tmpl.replace("name: datastack\n", "name: ds-root\n", 1), PACKAGE)
    moved = tmpl.replace("two figures that do not match, a total that looks strange): `ds-investigate`.", "two figures that do not match, a total that looks strange).", 1)
    moved = moved.replace("\n## When no skill is loaded\n", "\nA mention that is not a rule: `ds-investigate`.\n\n## When no skill is loaded\n", 1)
    assert "): `ds-investigate`." not in moved and "`ds-investigate`" in moved, "the name is still in the template, in no numbered rule"
    with pytest.raises(gen.GenError, match=r"no rule for: \['ds-investigate'\]"):
        gen.render_root(moved, PACKAGE)
    with pytest.raises(gen.GenError, match="not host-neutral"):
        gen.render_root(tmpl.replace("## When no skill is loaded\n", "## When no skill is loaded\n\nAsk with AskUserQuestion.\n", 1), PACKAGE)
    with pytest.raises(gen.GenError, match="at most 1024 characters"):
        gen.render_root(tmpl.replace("It runs no query and asks nothing itself.", "It runs no query and asks nothing itself. " + "x" * 1024, 1), PACKAGE)
    with pytest.raises(gen.GenError, match="at most 60 lines"):
        gen.render_root(tmpl.replace("## When no skill is loaded\n", "## When no skill is loaded\n" + "\nline\n" * 30, 1), PACKAGE)


def _tree_with_root(tmp_path):
    """A tree as the generator sees one: `skills/<name>/SKILL.md.tmpl` and a root template beside `skills/`."""
    skills = tmp_path / "tree" / "skills"
    for name in PACKAGE:
        (skills / name).mkdir(parents=True)
        (skills / name / "SKILL.md.tmpl").write_text((gen.SKILLS / name / "SKILL.md.tmpl").read_text(encoding="utf-8"), encoding="utf-8")
    (skills.parent / "SKILL.md.tmpl").write_text((gen.ROOT / "SKILL.md.tmpl").read_text(encoding="utf-8"), encoding="utf-8")
    return skills


def test_the_generator_refuses_a_skill_named_as_the_root_and_reports_a_root_without_template(tmp_path):
    skills = _tree_with_root(tmp_path)
    assert gen.generate(skills) and (skills.parent / "SKILL.md").read_text(encoding="utf-8") == (gen.ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert gen.generate(skills, check=True) == []
    (skills / "datastack").mkdir()
    (skills / "datastack" / "SKILL.md.tmpl").write_text((gen.SKILLS / "ds-connect" / "SKILL.md.tmpl").read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(gen.GenError, match="clashes with the root skill"):
        gen.generate(skills, check=True)
    shutil.rmtree(skills / "datastack")
    (skills.parent / "SKILL.md.tmpl").unlink()             # the template is gone: the generated root is an orphan `setup` would go on installing
    assert [Path(p).name for p in gen.generate(skills, check=True)] == ["SKILL.md"] and (skills.parent / "SKILL.md").exists(), "--check reports and writes nothing"
    generated = (skills.parent / "SKILL.md").read_text(encoding="utf-8")
    out = tmp_path / "elsewhere" / "skills"
    assert gen.generate(skills, out_dir=out) and (skills.parent / "SKILL.md").read_text(encoding="utf-8") == generated, "with an output directory nothing beside the sources is touched"
    assert not (out.parent / "SKILL.md").exists(), "and nothing is written outside the directory given"
    assert [Path(p).name for p in gen.generate(skills)] == ["SKILL.md"] and not (skills.parent / "SKILL.md").exists()
    for theirs in ("# a file of the person's own, with no generator header\n", "# notes\n\nThe generated files open with this line:\n" + gen.HEADER + "\n"):
        (skills.parent / "SKILL.md").write_text(theirs)
        assert gen.generate(skills) == [] and (skills.parent / "SKILL.md").read_text() == theirs, "only this generator's own output is ever removed"


def test_rendering_another_tree_into_an_output_directory_never_touches_a_root_beside_it(tmp_path):
    """`tools/gen.py --skills-dir tests/fixtures/skills --out-dir out` once removed the real root: the template was
    looked for beside the sources and the orphan beside the output."""
    out = tmp_path / "checkout" / "skills"
    out.mkdir(parents=True)
    root = out.parent / "SKILL.md"
    root.write_text((gen.ROOT / "SKILL.md").read_text(encoding="utf-8"), encoding="utf-8")
    for check in (True, False, False):
        gen.generate(gen.ROOT / "tests" / "fixtures" / "skills", out_dir=out, check=check)
        assert root.read_text(encoding="utf-8") == (gen.ROOT / "SKILL.md").read_text(encoding="utf-8")
    skills = _tree_with_root(tmp_path)
    root.write_text("# a root of the person's own\n")
    gen.generate(skills, out_dir=out)
    assert root.read_text() == "# a root of the person's own\n", "a tree with a root template does not write its root outside the directory given"
    assert not (skills.parent / "SKILL.md").exists(), "nor beside its sources: with an output directory the root is only checked"
    (skills.parent / "SKILL.md.tmpl").write_text((gen.ROOT / "SKILL.md.tmpl").read_text(encoding="utf-8").replace("name: datastack\n", "name: ds-root\n", 1), encoding="utf-8")
    with pytest.raises(gen.GenError, match="must be named"):
        gen.generate(skills, out_dir=out)                  # still rendered, so a broken root never passes unseen
    theirs = "---\nname: mine\n---\n\ntext\n\n---\n" + gen.HEADER + "\n"
    (skills.parent / "SKILL.md.tmpl").unlink()
    gen.generate(skills)                                   # the first run in place writes the skills of this tree
    (skills.parent / "SKILL.md").write_text(theirs)
    assert gen.generate(skills) == [] and (skills.parent / "SKILL.md").read_text() == theirs, "the header after a rule further down is a quotation, not our file"


# ---------------------------------------------------------------------------
# A2: what the host lists for each skill
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("name", PACKAGE + [gen.ROOT_SKILL])
def test_each_description_opens_with_use_when_and_carries_what_a_person_says(name):
    """gstack: a description that does not open by saying when to use the skill never opened it (CHANGELOG.md,
    [1.94.22.0], 252 trials), and the list Claude Code loads shows the when-clause first ([1.100.0.0])."""
    text = description(name)
    assert text.startswith("Use when "), text[:60]
    assert len(text) <= 1024, "Codex, Gemini and Copilot refuse a longer one"
    lead = text.split('"')[0]
    assert len(lead) <= 200, f"the when-clause before the first phrase is {len(lead)} characters: a list cut short must still hold it"
    phrases = QUOTED.findall(text)
    assert len(phrases) >= 4 and len(set(phrases)) == len(phrases)
    pt = [p for p in phrases if counters.looks_portuguese(p) or re.search(r"[ãçéêíóúâ]|\b(meu|meus|esse|está|você|faz|bate)\b", p)]
    assert len(pt) >= 2 and len(phrases) - len(pt) >= 2, f"phrases in Portuguese and in English: {phrases}"
    for phrase in phrases:
        assert phrase == phrase.strip() and len(phrase) <= 48, phrase
        assert phrase[0] == phrase[0].lower(), f"written as a person types it: {phrase}"
        assert "/" not in phrase and not re.search(r"\bds-[a-z]", phrase), f"what a person says, never the name of a command: {phrase}"


def test_the_phrases_of_one_skill_are_not_the_phrases_of_another():
    seen: dict[str, str] = {}
    for name in PACKAGE + [gen.ROOT_SKILL]:
        for phrase in QUOTED.findall(description(name)):
            key = " ".join(phrase.lower().split())
            assert key not in seen, f"{phrase!r} is in {seen.get(key)} and in {name}"
            seen[key] = name
    assert len({description(n).split('"')[0] for n in PACKAGE + [gen.ROOT_SKILL]}) == len(PACKAGE) + 1, "no two when-clauses alike"


def test_the_descriptions_promise_only_what_ships():
    for name in PACKAGE + [gen.ROOT_SKILL]:
        assert not re.search(r"forecast|previs", description(name), re.I), f"{name}: D113, the forecast is not part of the promise"
    assert "only reads" in description("ds-investigate") and "saves a definition only when asked" in description("ds-investigate")
    assert "never reads .env" in description("ds-connect")
    assert "It runs no query and asks nothing itself." in description(gen.ROOT_SKILL) and "anything else it leaves to you" in description(gen.ROOT_SKILL)
    for name in PACKAGE + [gen.ROOT_SKILL]:
        assert not re.search(r"discovery|x-ray|raio-x", description(name), re.I), f"{name}: names what left v0.0.1 (founder, 2026-12-08)"


# ---------------------------------------------------------------------------
# A3: the first connection made through ds-connect goes on to the first door
# ---------------------------------------------------------------------------
HAND_OVER = ("the connection check above already ran the section, as a first run. It ended in a stop: stop with it. It ended `DONE` or `DONE_WITH_CONCERNS`: the person is "
             "connected. After the lines of the section write one more line, the last of the turn, `next.ask` (HQ, 2026-12-08: someone who just connected is told "
             "what to do next), and no stop code (HQ, 2026-12-27: the end of a connection is the result, a warning when there is one, the status line and the next step). When they wrote a question about their business besides the request to connect, load `ds-investigate` instead "
             "with the Skill tool (on a host without that tool, the way that host loads a skill) in this same turn, passing only that question in their words; from there "
             "the rules of that skill are the ones that hold. No question of your own and never a command for the person to type.")


def test_a_first_connection_through_ds_connect_ends_there_or_hands_the_question_over():
    """2026-12-08 (the reset of v0.0.1): the first door left, so a first connection through `ds-connect` ends with the
    section's stop; only a question about the business typed with the request to connect is handed to `ds-investigate`."""
    skill = (gen.SKILLS / "ds-connect" / "SKILL.md").read_text(encoding="utf-8")
    step1 = skill.split("## Step 1: what the person wants")[1].split("**See the rules.**")[0]
    assert "ds-investigate" in PACKAGE, "the skill it hands over to ships with it"
    first = step1.split("- **Not registered:**")[1].split("\n- **")[0]
    assert "It ended in a stop: stop with it." in first, "a connection that did not land is never followed by another skill"
    assert first.strip() == HAND_OVER, "pinned whole: no menu of this skill follows a first connection"
    # HQ, 2026-12-27: a run of this skill that finished shows no stop code; a stop that needs the person still does
    assert "**A run that finished shows no stop code**" in step1 and "A stop that needs the person (`NEEDS_*`, `BLOCKED`) is written" in step1
    row = gen.load_screen()["ds_connect"]["next.ask"]
    assert all("`/ds-investigate`" in row[lang] for lang in ("en", "pt", "es")), "the next step, named, in each language"
    # HQ, 2026-12-22: the end of a connection also names the review, for who came to review a change
    assert all("`/ds-review-change`" in row[lang] and row[lang].index("`/ds-investigate`") < row[lang].index("`/ds-review-change`") for lang in ("en", "pt", "es"))
    assert "ds-review-change" in PACKAGE, "the second skill it names ships with it"
    assert row["pt"] == ("Agora é só fazer uma pergunta sobre os seus dados: digite `/ds-investigate` e a pergunta, com as suas palavras. "
                         "Para revisar uma mudança numa query antes do merge, digite `/ds-review-change` e o que mudou.")
    assert not re.search(r"x-ray|raio-x|discovery|first door", skill, re.I), "nothing of what left v0.0.1 is named"
    assert step1.count("- **") == 3 and step1.split("- **Registered:**")[1].startswith(" after the status line, one question:"), "the menu is only for a project already registered"
    short = step1.split("- **A data server without a lock, or a lock of an earlier version:**")[1].split("\n- **")[0]
    assert "stop with the stop code it ended with" in short and "ds-investigate" not in short, "only a first connection can hand a question over"
    assert skill.count("Skill tool") == 1
    section = (gen.SKILLS / "ds-connect" / "references" / "connect.md").read_text(encoding="utf-8")
    assert "Run through `ds-connect`: that skill says what comes next." in section and "end there" not in section


# ---------------------------------------------------------------------------
# A3: the four commands of the connect section that ended in failure in an ordinary state
# (docs/design/pendencias.md, 2026-12-01; forms from the independent verification of 2026-12-04)
# ---------------------------------------------------------------------------
EXISTS = "if [ -e .claude/settings.local.json ] || [ -L .claude/settings.local.json ]; then echo 'file yes'; else echo 'file no'; fi"
PREFIX = "git rev-parse --show-prefix 2>/dev/null; true"
NAMES = "[ -f .env.example ] && grep -oE '^[[:space:]]*(export[[:space:]]+)?[A-Za-z_][A-Za-z0-9_]*=' .env.example 2>/dev/null; true"
SAME = 'cmp -s "<this skill\'s directory>/references/hosts/<the fragment file of the route>" .datastack/local/proposed-host/claude-code.json 2>/dev/null && echo same; true'


def test_the_four_commands_are_in_the_section_in_the_form_that_always_succeeds(cases):
    section = (gen.SKILLS / "ds-connect" / "references" / "connect.md").read_text(encoding="utf-8")
    for command in (EXISTS, PREFIX, NAMES, SAME):
        assert f"exactly `{command}`" in section, command
        assert gates.decide_bash(cases, command) == "none", "no rule of the lock asks or refuses it"
    assert "`git rev-parse --show-prefix 2>/dev/null` " not in section and ".env.example` (read-only" not in section and "exits 0;" not in section
    assert "the copy is skipped only when that prints `same`; anything else, nothing printed included, and the copy runs" in section, "it fails toward copying"
    assert "Only the line `file no` means there is no such file" in section, "it fails toward the stop"
    assert ('**Commands as written.** A command this section gives after "exactly" is sent alone, in one call, with no other command joined to it by `;`, `&&` or a pipe') in section
    for shown in ("shows on the person's screen as a failed command",):
        assert shown not in section, "the reason that stopped being true left with the form"


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX shell")
@pytest.mark.parametrize("shell", ["/bin/bash", "/bin/zsh"])
def test_the_four_commands_end_in_success_in_every_ordinary_state(tmp_path, shell):
    if not os.path.exists(shell):
        pytest.skip(f"no {shell}")
    def sh(command: str, cwd) -> tuple[int, str]:
        r = subprocess.run([shell, "-c", command], cwd=cwd, capture_output=True, text=True, env={"PATH": os.environ["PATH"], "HOME": str(tmp_path)})
        return r.returncode, r.stdout
    bare = tmp_path / "bare"                      # no repository, no settings file, no .env.example, no copy
    bare.mkdir()
    skill = tmp_path / "skill" / "references" / "hosts"
    skill.mkdir(parents=True)
    (skill / "claude-code.json").write_text('{"permissions": {}}\n')
    same = SAME.replace("<this skill's directory>/references/hosts/<the fragment file of the route>", str(skill / "claude-code.json"))
    assert sh(EXISTS, bare) == (0, "file no\n") and sh(PREFIX, bare) == (0, "") and sh(NAMES, bare) == (0, "") and sh(same, bare) == (0, "")
    full = tmp_path / "full"                      # a repository, everything in place, the session started below the root
    (full / ".claude").mkdir(parents=True)
    (full / ".datastack" / "local" / "proposed-host").mkdir(parents=True)
    (full / "app").mkdir()
    (full / ".claude" / "settings.local.json").write_text("{}\n")
    (full / ".env.example").write_text("DATABASE_URL=\nexport  NEXT_PUBLIC_NAME=x\n# note\n")
    (full / ".datastack/local/proposed-host/claude-code.json").write_text('{"permissions": {}}\n')
    subprocess.run(["git", "init", "-q", str(full)], check=True, capture_output=True)
    assert sh(EXISTS, full) == (0, "file yes\n") and sh(PREFIX, full) == (0, "\n") and sh(PREFIX, full / "app") == (0, "app/\n")
    assert sh(NAMES, full) == (0, "DATABASE_URL=\nexport  NEXT_PUBLIC_NAME=\n") and sh(same, full) == (0, "same\n")
    (full / ".datastack/local/proposed-host/claude-code.json").write_text('{"permissions": {"ask": []}}\n')
    assert sh(same, full) == (0, ""), "an earlier copy that differs: nothing printed, so the copy runs"
    # what is in the file's place and is not a file to read: never "file no", and never a name printed
    (full / ".claude" / "settings.local.json").unlink()
    (full / ".claude" / "settings.local.json").symlink_to(full / "nowhere")
    assert sh(EXISTS, full) == (0, "file yes\n"), "a dangling link is not a missing file"
    (full / ".claude" / "settings.local.json").unlink()
    (full / ".claude" / "settings.local.json").mkdir()
    assert sh(EXISTS, full) == (0, "file yes\n"), "an empty folder in its place is not a missing file (a plain `ls` printed nothing)"
    (full / ".env.example").unlink()
    (full / ".env.example").mkdir()
    (full / ".env.example" / ".env").write_text("SECRET_KEY=abc\n")
    assert sh(NAMES, full) == (0, ""), "a folder named .env.example is not walked into"


# ---------------------------------------------------------------------------
# H2: whoever is held by the missing rule of the metric contracts reads how to unlock
# ---------------------------------------------------------------------------
RULE = "Edit(.datastack/metrics/**)"


def test_the_two_unlock_sentences_are_in_the_catalog_and_say_how_to_unlock():
    screen = gen.load_screen()
    # The second sentence (`stop.contract_lock`, said by the investigation when the hook would not open a case) left
    # with the case and the hooks of the investigation on 2026-12-08: the connection step is the one place a person is held.
    refused = screen["connect"]["stop.lock_refused"]
    assert "stop.contract_lock" not in screen["investigate"]
    for row, opening in ((refused, {"en": "To unlock: run `/ds-connect` and accept the change to `.claude/settings.local.json`",
                                    "pt": "Para destravar: rode `/ds-connect` e aceite a alteração de `.claude/settings.local.json`",
                                    "es": "Para destrabar: ejecuta `/ds-connect` y acepta el cambio en `.claude/settings.local.json`"}),):
        for lang, start in opening.items():
            text = row[lang]
            assert text.startswith(start), "the way out comes first"
            assert "<host>" in text and text.count(". ") == 0 and text.endswith("."), f"one sentence: {text}"
            assert not counters.jargon_in(text, lang), f"no word of the machinery: {counters.jargon_in(text, lang)}"
            assert f'the line `"{RULE}"`' in row["en"] and f'`"{RULE}"`' in text, "the way out that works whatever refused the write: the line itself, as the file holds it"
    assert "or, when <host> does not let that change through, add the line" in refused["en"] and "to the `ask` list of `permissions` in that file yourself" in refused["en"]
    assert "ou, quando o <host> não deixar essa alteração passar, acrescente você a linha" in refused["pt"] and "na lista `ask` de `permissions` desse arquivo" in refused["pt"]
    assert "en la lista `ask` de `permissions` de ese archivo" in refused["es"], "a list named `ask` outside `permissions` is one the host does not read"


def test_the_line_the_sentences_tell_the_person_to_add_is_the_rule_the_connection_check_looks_for(cases, tmp_path):
    """The sentence is true only if doing what it says unlocks: with nothing but that line in the `ask` list of
    `permissions`, the check every door runs finds the rule of the saved definitions and the door goes on. (Until
    2026-12-08 a hook of the investigation looked for it too, with a JSON reader; it left with the case. The check
    reads text, so it does not tell an `ask` list outside `permissions` from the one the host reads: a limit, in
    docs/design/pendencias.md.)"""
    assert RULE == cases["host_rules"]["claude-code"]["contract_rule"]
    (tmp_path / ".claude").mkdir()
    settings = tmp_path / ".claude" / "settings.local.json"
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home"), "CLAUDE_CONFIG_DIR": str(tmp_path / "home" / ".claude")}      # never the settings of whoever runs the test
    def held() -> bool:
        r = subprocess.run(["bash", "-c", cases["host_rules"]["claude-code"]["mcp_rule_check"]], cwd=tmp_path, capture_output=True, text=True, env=env)
        assert r.returncode == 0 and r.stderr == "", r.stderr
        return gates.contract_rule_locked(cases, r.stdout)
    settings.write_text('{"permissions": {"deny": ["Edit(.claude/settings.local.json)"]}}\n')
    assert not held(), "without the line the door runs the connection step again"
    settings.write_text('{"permissions": {"deny": ["Edit(.claude/settings.local.json)"], "ask": [' + f'"{RULE}"' + ']}}\n')
    assert held(), "with the line added by hand it goes on"


def test_the_refusal_names_the_sentence_at_every_place_a_person_can_be_held(root):
    section = (root / "src/references/connect.md").read_text(encoding="utf-8")
    step6 = section.split("## Step 6")[1].split("## Step 7")[0]
    assert ("On a run for a lock of an earlier version, what that stop tells the person to do is `stop.lock_refused`, with the host's name: "
            "the one sentence that says how to unlock, whatever refused the write (a rule of the person's, a mode that never asks, the person). "
            "That stop is short, six lines of text at most, that sentence being one of them: the stop code; one sentence saying what was written, or that nothing was, and that nothing was queried; "
            "that sentence, once and whole (it already says what is missing, what to do and who does it: never again in other words, as a list or under labels); "
            "and one last line with `recovery:` and the anchor. "
            "Only when the stop comes through the block below (the classifier of auto mode) the way out said is `recovery.way_out` and not this sentence.") in step6
    assert step6.count("`recovery.way_out`") == 2 and step6.count("`stop.lock_refused`") == 1, "one sentence per cause: the two never compete"
    # In the investigation the place is the connection check it carries (item 2: a lock that is missing runs the
    # section again); the paragraph on a refusal of the hook left with the hooks of the investigation (2026-12-08).
    skill = (gen.SKILLS / "ds-investigate" / "SKILL.md").read_text(encoding="utf-8")
    assert "**When the host refuses a call or holds your ending,**" not in skill and "2. **A lock that is missing (D90).**" in skill
    assert screen_row(section, "stop.lock_refused")
    # No hook says that sentence since 2026-12-08: the one that refused to open a case without the rule left with the case.
    hooks = "".join((root / "bin" / name).read_text(encoding="utf-8") for name in ("ds-hook", "ds-hook-guard.sh", "ds-hook-lib.sh"))
    assert "stop.lock_refused" not in hooks and "stop.contract_lock" not in hooks and "so the case was not opened" not in hooks
    docs = (root / "docs/troubleshooting.md").read_text(encoding="utf-8")
    assert "ds-investigate-" not in docs, "the messages of the earlier investigation left with it"
    assert docs.count(f'`"{RULE}"`') == 1, "the anchor of the connection step gives the line itself"


# ---------------------------------------------------------------------------
# A1 and the root entry: what the installer leaves and says
# ---------------------------------------------------------------------------
@pytest.fixture
def checkout(tmp_path):
    dest = make_checkout(tmp_path / "datastack")
    (dest / "SKILL.md").write_text((gen.ROOT / "SKILL.md").read_text(encoding="utf-8"), encoding="utf-8")
    return dest


@pytest.fixture
def dirs(tmp_path):
    return setup_dirs(tmp_path)


def _first_step(lang: str) -> str:
    return gen.load_screen()["setup"]["first.step"][lang]


def test_the_first_step_names_the_skill_that_answers_and_what_to_type():
    for lang in gen.SCREEN_LANGS:
        text = _first_step(lang)
        assert text.count("/ds-investigate") == 2 and "`" not in text, "plain text for a terminal: the command, then one example of it"
        assert not re.search(r"/ds-(?!investigate)", text) and "/datastack" not in text, "one first step: the question (the skill connects on first use)"
        assert not counters.jargon_in(text, lang)
    assert "quanto entrou em julho" in _first_step("pt"), "the example is a question about the business, as a person asks it"


@pytest.mark.parametrize("env, lang", [({"LC_ALL": "C"}, "en"), ({"LC_ALL": "pt_BR.UTF-8"}, "pt"), ({"LC_ALL": "", "LANG": "es_ES.UTF-8"}, "es"),
                                         ({"LC_ALL": "", "LC_MESSAGES": "pt_PT.UTF-8", "LANG": "en_US.UTF-8"}, "pt"), ({"LC_ALL": "", "LANG": ""}, "en")])
def test_the_installer_says_the_first_step_once_in_the_language_of_the_shell(checkout, dirs, env, lang):
    r = run([str(checkout / "setup"), *setup_args(dirs)], env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    lines = r.stdout.rstrip("\n").splitlines()
    assert lines[-1] == _first_step(lang), "the last line of the first install, word for word the catalog's"
    assert lines[-2] == "" and "/reload-skills" in lines[-3]
    assert (dirs["state"] / "first-step-shown").is_file()
    again = run([str(checkout / "setup"), *setup_args(dirs)], env=env)
    assert again.returncode == 0 and "/ds-discovery" not in again.stdout, "once: an upgrade does not repeat it (gstack: .welcome-seen)"


def test_an_install_with_a_problem_does_not_say_the_first_step(checkout, dirs):
    foreign = dirs["claude"] / "ds-fixture-probe"
    foreign.mkdir(parents=True)
    (foreign / "SKILL.md").write_text("the person's own skill\n")
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode != 0 and "/ds-discovery" not in r.stdout and not (dirs["state"] / "first-step-shown").exists()


@symlinks
def test_a_checkout_that_lives_elsewhere_gets_the_root_entry_as_a_link_to_itself(checkout, dirs):
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    entry = dirs["claude"] / "datastack"
    assert entry.is_symlink() and entry.resolve() == checkout.resolve() and (entry / "SKILL.md").is_file()
    assert not (dirs["agents"] / "datastack").exists(), "the Agent Skills root is not given the checkout: a host that walks it would find every skill twice"
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert re.search(r"^ok\s+claude-skills\s+datastack \(the root skill\)$", status.stdout, re.M), status.stdout
    again = run([str(checkout / "setup"), *setup_args(dirs)])
    assert again.returncode == 0 and entry.is_symlink() and entry.resolve() == checkout.resolve(), "idempotent, and never removed as a stale skill"
    entry.unlink()
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert status.returncode == 1 and re.search(r"^fail\s+claude-skills\s+datastack, the root skill", status.stdout, re.M)


@symlinks
def test_the_documented_clone_is_its_own_root_entry(tmp_path):
    """The install line: the checkout is `<skills>/datastack` (D44, D46). Nothing is linked over it."""
    skills = tmp_path / "home" / ".claude" / "skills"
    skills.mkdir(parents=True)
    clone = make_checkout(skills / "datastack")
    (clone / "SKILL.md").write_text((gen.ROOT / "SKILL.md").read_text(encoding="utf-8"), encoding="utf-8")
    d = {"claude": skills, "agents": tmp_path / "agents", "state": tmp_path / "state"}
    r = run([str(clone / "setup"), *setup_args(d)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert clone.is_dir() and not clone.is_symlink() and (clone / "setup").is_file()
    assert (skills / "ds-fixture-probe").is_symlink()
    assert run([str(clone / "setup"), "--status", *setup_args(d)]).returncode == 0


def _tree(path) -> list:
    """Every entry under `path` with what it is and what it holds, links not followed."""
    if path.is_symlink():
        return [("link", os.readlink(path))]
    if not path.is_dir():
        return [("file", path.read_bytes())] if path.exists() else [("missing",)]
    return sorted((str(p.relative_to(path)), "link" if p.is_symlink() else "dir" if p.is_dir() else "file", os.readlink(p) if p.is_symlink() else b"" if p.is_dir() else p.read_bytes())
                  for p in path.rglob("*"))


@pytest.mark.parametrize("state", ["plain directory", "marker of another checkout", "link to another folder", "dangling link", "plain file", "marker that is a link"])
@pytest.mark.parametrize("copy", [False, True])
def test_a_root_entry_that_is_not_this_checkout_is_left_alone_and_reported(checkout, dirs, tmp_path, state, copy):
    """`install_root_entry` removes one thing only: a real directory whose marker file names this checkout. Everything
    else at that path is the person's (or another checkout's) and stays byte for byte, in link and in copy mode."""
    if state in ("link to another folder", "dangling link", "marker that is a link") and sys.platform == "win32":
        pytest.skip("symlinks")
    theirs = dirs["claude"] / "datastack"
    theirs.parent.mkdir(parents=True)
    other = tmp_path / "another-checkout"
    other.mkdir()
    (other / "SKILL.md").write_text("another checkout\n")
    (other / "keep.txt").write_text("the person's file\n")
    if state == "link to another folder":
        theirs.symlink_to(other)
    elif state == "dangling link":
        theirs.symlink_to(tmp_path / "nowhere")
    elif state == "plain file":
        theirs.write_text("a file of the person's\n")
    else:
        theirs.mkdir()
        (theirs / "SKILL.md").write_text("another checkout\n")
        (theirs / "keep.txt").write_text("the person's file\n")
        if state == "marker of another checkout":
            (theirs / ".datastack-owned").write_text(str(other) + "\n")
        elif state == "marker that is a link":
            (tmp_path / "marker").write_text(str(checkout) + "\n")
            (theirs / ".datastack-owned").symlink_to(tmp_path / "marker")
    before, before_other = _tree(theirs), _tree(other)
    r = run([str(checkout / "setup"), *(["--copy"] if copy else []), *setup_args(dirs)])
    assert r.returncode != 0 and "is not this checkout" in r.stderr, r.stdout + r.stderr
    assert _tree(theirs) == before and _tree(other) == before_other, "nothing removed, nothing written through it"
    assert "/ds-discovery" not in r.stdout
    status = run([str(checkout / "setup"), "--status", *(["--copy"] if copy else []), *setup_args(dirs)])
    assert status.returncode == 1 and re.search(r"^fail\s+claude-skills\s+datastack, the root skill, is not this checkout", status.stdout, re.M), "the status says what the install said"
    assert _tree(theirs) == before


def test_a_copy_install_gets_the_root_as_one_file_with_our_marker(checkout, dirs):
    r = run([str(checkout / "setup"), "--copy", *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    entry = dirs["claude"] / "datastack"
    assert entry.is_dir() and not entry.is_symlink()
    assert sorted(p.name for p in entry.iterdir()) == [".datastack-owned", "SKILL.md"], "never a copy of the whole checkout"
    assert (entry / "SKILL.md").read_text(encoding="utf-8") == (checkout / "SKILL.md").read_text(encoding="utf-8")
    (checkout / "SKILL.md").write_text("changed\n")
    again = run([str(checkout / "setup"), "--copy", *setup_args(dirs)])
    assert again.returncode == 0 and (entry / "SKILL.md").read_text() == "changed\n", "our own copy is refreshed, and is not taken for a stale skill"
    assert "gone" not in again.stdout, "refreshed by install_root_entry, never removed first as a skill that left the checkout"
    assert run([str(checkout / "setup"), "--status", "--copy", *setup_args(dirs)]).returncode == 0


@pytest.mark.skipif(sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0), reason="needs a directory the user cannot write to")
@pytest.mark.parametrize("copy", [False, True])
def test_a_root_entry_that_could_not_be_written_is_a_problem_not_an_ok(checkout, dirs, copy):
    r = run([str(checkout / "setup"), *(["--copy"] if copy else []), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    entry = dirs["claude"] / "datastack"
    shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
    os.chmod(dirs["claude"], 0o555)
    try:
        again = run([str(checkout / "setup"), *(["--copy"] if copy else []), *setup_args(dirs)])
    finally:
        os.chmod(dirs["claude"], 0o755)
    assert again.returncode != 0 and "the root skill there" in again.stderr and f"ok    {entry}" not in again.stdout, again.stdout + again.stderr


def test_a_checkout_with_no_root_skill_leaves_another_checkouts_copy_of_the_root_alone(tmp_path, dirs):
    plain = make_checkout(tmp_path / "plain")                  # no SKILL.md at its root
    theirs = dirs["claude"] / "datastack"
    theirs.mkdir(parents=True)
    (theirs / "SKILL.md").write_text("another checkout's root\n")
    (theirs / ".datastack-owned").write_text(str(tmp_path / "another-checkout") + "\n")
    before = _tree(theirs)
    run([str(plain / "setup"), "--copy", *setup_args(dirs)])
    assert _tree(theirs) == before, "removed as a stale skill only when the marker names this checkout"
    (theirs / ".datastack-owned").write_text(str(plain) + "\n")
    r = run([str(plain / "setup"), "--copy", *setup_args(dirs)])
    assert not theirs.exists() and "gone" in r.stdout, "its own copy of a root it no longer has does leave"
