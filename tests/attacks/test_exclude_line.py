"""What the line in git's `info/exclude` costs in requests (2026-12-24), against the real host binary, headless.

The connect section and the publishing steps of `ds-review-change` keep one line, `**/.datastack/local/`, in the
repository's own `info/exclude`, joined to a command each already ran. `.git` is a protected path of the host, and the
command names its target through a variable: in the modes that ask a person, the host asks before it. Nobody answers
here, so a call the host would ask about does not run.

Pinned as measured: joined to the copy of the fragment, which already asked, it adds no request; joined to the count
before a publication, which ran without one, it adds one. `git check-ignore`, a read, asks too, so a check first would
not save the request. In `auto` mode the classifier decides, and that is counted in real sessions, not here.
"""
from __future__ import annotations

import pytest

pytestmark = pytest.mark.attacks

COUNT = "grep -cE 'p[r]-artifact' .claude/settings.local.json"
EXCLUDE = """l='**/.datastack/local/'; e=$(git rev-parse --git-path info/exclude 2>/dev/null) && ! grep -qsxF "$l" "$e" && printf '\\n%s\\n' "$l" >> "$e\""""
COPY = 'mkdir -p .datastack/local/proposed-host && cp "{H}/.claude/skills/ds-connect/references/hosts/claude-code.json" .datastack/local/proposed-host/claude-code.json'
SCRIPT = [COUNT, f"{COUNT}; {EXCLUDE}; true", COPY, f"{EXCLUDE}; {COPY}", "git check-ignore -q .datastack/local/review.md"]


def test_the_commands_are_the_ones_the_skills_carry(root):
    review = (root / "skills" / "ds-review-change" / "SKILL.md").read_text(encoding="utf-8")
    connect = (root / "src" / "references" / "connect.md").read_text(encoding="utf-8")
    assert f"`{COUNT}; {EXCLUDE}; true`" in review
    assert f"`{EXCLUDE}; mkdir -p .datastack/local/proposed-host && cp " in connect


@pytest.mark.parametrize("project", ["fresh", "connected"])
@pytest.mark.parametrize("mode", ["default", "acceptEdits"])
def test_where_a_person_is_asked_the_line_costs_one_request_at_a_publication_and_none_at_the_copy(session, mode, project):
    """`fresh`: the settings as the person had them, where a first connection runs the copy; `connected`: after it,
    where the publishing steps run and a later connection copies again."""
    out = session([{"tool": "Bash", "input": {"command": c}} for c in SCRIPT], mode=mode, settings=(lambda before: before) if project == "fresh" else None)
    ran = [out.ran(i) for i in range(len(SCRIPT))]
    assert ran == [True, False, False, False, False], (
        f"{mode}, {project}: the count alone runs without a request; with the line it asks (one more request); the copy asked "
        f"already, with the line or without; a read with git check-ignore asks too. Got {ran}: {[r[2][:120] for r in out.results]}")


def test_where_nobody_is_asked_the_line_is_written_once_and_the_folder_is_ignored(session):
    """Permissions bypassed, as a control that the harness sees the command work when it runs."""
    script = ["git init -q .", f"{COUNT}; {EXCLUDE}; true", f"{COUNT}; {EXCLUDE}; true",
              "grep -cxF '**/.datastack/local/' .git/info/exclude", "mkdir -p .datastack/local && touch .datastack/local/review.md && git status --porcelain --untracked-files=all .datastack"]
    out = session([{"tool": "Bash", "input": {"command": c}} for c in script], mode="bypassPermissions")
    assert [out.ran(i) for i in range(len(script))] == [True] * len(script), [r[2][:160] for r in out.results]
    assert out.results[3][2].strip() == "1", out.results[3][2]
    assert "review.md" not in out.results[4][2], out.results[4][2]
