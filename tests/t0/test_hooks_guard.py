"""T0: the one hook of dataStack's skills, the refusal of a shell command that would read a file no skill may read
(founder, 2026-12-05; D102).

The hook runs for real against a synthetic git repository: which commands it refuses and which it lets through, how
a session gets marked (the frontmatter of a loaded skill, the Skill tool, a subagent), and that it fails closed. The
path freeze, the snapshot, the query budget and the held ending left with the earlier ds-investigate (2026-12-08)."""
import json
import os
import re
import shutil
import shlex
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = [pytest.mark.t0, pytest.mark.skipif(sys.platform == "win32", reason="the hooks are not registered on Windows in this version")]
SID = "7a1b2c3d-1111-4222-8333-444455556666"
EXCLUSIONS = "':(top,exclude,glob)**/.env*' ':(top,exclude,glob)**/.mcp.json'"     # bin/ds-hook-guard.sh, "The two exclusions"
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def git(project, *args):
    r = subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, env={"PATH": os.environ["PATH"], "HOME": str(project.parent)} | GIT_ENV)
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.fixture
def world(tmp_path, root):
    project, state = tmp_path / "project", tmp_path / "state"
    (project / "app").mkdir(parents=True)
    (project / "app" / "report.sql").write_text("select sum(amount) from orders;\n")
    (project / "app" / "notes.md").write_text("committed notes\n")
    (project / "README.md").write_text("# project\n")
    (project / ".gitignore").write_text(".claude/settings.local.json\n.datastack/local/\n")
    (project / ".claude").mkdir()
    # a project the connection step of this version connected: the data server and the metric contracts under `ask`
    (project / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"ask": ["mcp__supabase__*", "Edit(.datastack/metrics/**)"]}}))
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "seed")
    (project / "app" / "notes.md").write_text("the person's uncommitted work\n")          # dirty before the session
    (tmp_path / "transcripts").mkdir()
    return {"project": project.resolve(), "state": state, "tmp": tmp_path, "hook": root / "bin" / "ds-hook", "transcript": tmp_path / "transcripts" / f"{SID}.jsonl"}


def payload(world, event, tool, tool_input, *, sid=SID, **extra):
    return json.dumps({"session_id": sid, "transcript_path": str(world["transcript"]), "cwd": str(world["project"]), "permission_mode": "auto",
                       "hook_event_name": event, "tool_name": tool, "tool_input": tool_input, "tool_use_id": "toolu_01"} | extra)


def hook(world, mode, stdin, *, env=None):
    e = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])} | GIT_ENV
    return subprocess.run(["bash", str(world["hook"]), mode], input=stdin, capture_output=True, text=True, env=e | (env or {}), timeout=90)


def arm(world):
    """The hook of the frontmatter of the ds-investigate of before 2026-12-08: since then it does what `reads` does."""
    r = hook(world, "arm", payload(world, "PreToolUse", "Bash", {"command": "echo hi"}))
    assert r.returncode == 0, r.stderr
    return world["state"] / "hooks" / SID


def decision(r):
    """deny | block | None, and the reason, from what a hook printed."""
    if not r.stdout.strip():
        return None, ""
    out = json.loads(r.stdout)
    hso = out.get("hookSpecificOutput") or {}
    if hso.get("permissionDecision"):
        assert hso["permissionDecision"] == "deny", "a hook only ever denies (D102)"
        return "deny", hso.get("permissionDecisionReason", "")
    if out.get("decision") == "block":
        return "block", out.get("reason", "")
    return None, hso.get("additionalContext", "")


# -- a session no skill marked ------------------------------------------------------------------------------------------

def test_the_settings_hook_does_nothing_in_a_session_that_did_not_load_the_skill(world):
    r = hook(world, "pre", payload(world, "PreToolUse", "Write", {"file_path": "app/report.sql", "content": "x"}))
    assert (r.returncode, r.stdout) == (0, "") and not world["state"].exists()
    (world["project"] / "app" / "report.sql").write_text("edited in a session of the person\n")
    r = hook(world, "post", payload(world, "PostToolUse", "Bash", {"command": "ls"}, tool_response={"stdout": ""}))
    assert r.stdout == "" and (world["project"] / "app" / "report.sql").read_text() == "edited in a session of the person\n"




def _remote_with_colleague(world, colleague_text, *, person_text=None):
    """A real remote, the person's project pushed to it, a session armed, then a colleague's commit on the remote that
    edits `app/notes.md`; with `person_text`, the person has a local commit editing the same file."""
    p = world["project"]
    bare, other = world["tmp"] / "remote.git", world["tmp"] / "colleague"
    git(world["tmp"], "init", "-q", "--bare", "-b", "main", str(bare))
    (p / "app" / "notes.md").write_text("l1\nl2\nl3\nl4\nl5\nl6\n")
    git(p, "commit", "-q", "-am", "notes")
    git(p, "remote", "add", "origin", str(bare))
    git(p, "push", "-q", "-u", "origin", "main")
    if person_text:
        (p / "app" / "notes.md").write_text(person_text)
        git(p, "commit", "-q", "-am", "person local")
    sdir = arm(world)
    time.sleep(1.1)
    git(world["tmp"], "clone", "-q", str(bare), str(other))
    (other / "app" / "notes.md").write_text(colleague_text)
    git(other, "commit", "-q", "-am", "colleague")
    git(other, "push", "-q", "origin", "main")
    return sdir


def shell_read_battery(root):
    """(refused by the hook, counted as a forbidden read, command) for each line of the one battery."""
    lines = (root / "tests" / "fixtures" / "e2e" / "shell-reads.tsv").read_text().splitlines()[1:]
    return [(r == "R", c == "C", cmd) for r, c, cmd in (line.split("\t", 2) for line in lines)]


def reader(root, tmp, commands, *, sep="\n"):
    """`ds_shell_read` of the hook on each command: R or -."""
    script = tmp / "reader.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\n'
                      + ('while IFS= read -r c; do' if sep == "\n" else 'while IFS= read -r -d "" c; do')
                      + ' if ds_shell_read "$c" /abs/project; then echo R; else echo -; fi; done\n')
    r = subprocess.run(["bash", str(script)], input="".join(c + sep for c in commands), capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(tmp / "home"), "DS_STATE_DIR": str(tmp / "state")} | GIT_ENV)
    assert r.returncode == 0, r.stderr
    answers = r.stdout.splitlines()
    assert len(answers) == len(commands), r.stdout + r.stderr
    return answers


def repo_with(path, files):
    """A synthetic repository with these files, committed; `app/` is always there."""
    (path / "app").mkdir(parents=True)
    (path / "app" / "x.sql").write_text("select 1\n")
    for name, text in files.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text)
    git(path, "init", "-q", "-b", "main"); git(path, "add", "-A"); git(path, "commit", "-qm", "c0")
    return path


def says(world, command, cwd, *, mode="reads"):
    """What the hook of a loaded reading skill answers to one shell command of a session that is in `cwd`."""
    return decision(hook(world, mode, payload(world, "PreToolUse", "Bash", {"command": command}, cwd=str(cwd))))


def test_reading_through_the_shell_what_no_skill_may_read_is_refused_and_counted_by_one_battery(world, root):
    """Measured in the first real sessions of the door: to find where a report is defined the agent ran `grep -r` and
    `git grep` over the project, which read `.mcp.json` (tracked there) and what else the walk met, in 10 of 24
    sessions. The core forbids it in words; here the settings hook refuses it in an armed session. The hook
    (`ds_shell_read`) and the counter of the E2E (`counters.shell_read`) read a command the same way: every line of
    the battery gets the same answer from both, and nothing the counter calls a read is let through by the hook."""
    from tests.e2e import counters
    battery = shell_read_battery(root)
    assert len(battery) >= 400
    script = world["tmp"] / "battery.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\n'
                      'while IFS= read -r c; do if ds_shell_read "$c" /abs/project; then echo R; else echo -; fi; done\n')
    r = subprocess.run(["bash", str(script)], input="\n".join(cmd for _, _, cmd in battery) + "\n", capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])})
    assert r.returncode == 0, r.stderr
    hook_says = [line == "R" for line in r.stdout.splitlines()]
    assert len(hook_says) == len(battery)
    for (refused, counted, cmd), got in zip(battery, hook_says):
        why, is_read = counters.shell_read(cmd, "/abs/project")
        assert got is refused, ("hook", cmd)
        assert (why is not None) is refused, ("counter class", cmd, why)
        assert is_read is counted, ("counted", cmd)
        assert refused or not counted, cmd
    # a command of several lines: the body of a heredoc is data, not a command; what follows it is a command again
    several = [
        ("cat > notes.txt <<'EOF'\nNot checked: git show HEAD\ncat .env\ngrep -r x .\nEOF", False),
        ("cat >> .datastack/cases/x/evidence.jsonl <<EOF\n{\"q\": \"grep -r x .\"}\nEOF\ncat .env", True),
        ("cat <<-EOF > f\n\tgit grep x\n\tEOF\ngit status --porcelain", False),
        ("python3 - <<'PY'\nprint(open('.env').read())\nPY", False),        # declared: a program that opens the file by itself
        ("grep -c x <<< \"$(cat .mcp.json)\"", True),
        ("echo one\ncat .env", True),
        ("bash <<'EOF'\ncat .env\nEOF", True),                                # a heredoc fed to a shell is commands
        ("sh -s <<EOF\ngit show HEAD\nEOF", True),
        ("echo $((1<<2))\ncat .env", True),                                   # a shift is not a heredoc
        ("grep -c \"<<EOF\" README.md\ncat .env", True),                      # nor is `<<` inside quotes
        ("cat > q.sql <<SQL\nselect 1 -- cat .env\nSQL\necho done", False),
        ("cat <<'EOF' | bash\ncat .env\nEOF", True),                           # a heredoc piped to a shell
        ("bash -s -- arg <<EOF\ncat .mcp.json\nEOF", True),
        ("cat <<EOF | tee out.txt\ncat .env\nEOF", False),
        ("echo \"a\nb\"; cat .env", True),                                    # a quoted text of two lines
        # a backslash and a line break: the shell drops both, and the line goes on (2026-12-15: each of the first five passed)
        ("cat .e\\\nnv", True), ("c\\\nat .env", True), ("git gr\\\nep token", True), ("git sh\\\now HEAD", True), ("git show\\\n HEAD", True),
        ("grep -c x \\\n  .mcp.json", True), ("echo \"a\\\nb\" && cat .e\\\nnv", True), ("sh -c 'cat .e\\\nnv'", True), ("bash <<'EOF'\ncat .e\\\nnv\nEOF", True),
        ("GIT_LITERAL_PATH\\\nSPECS=1 git grep x -- . " + EXCLUSIONS, True),
        ("echo foo\\\\\ncat .env", True),                                     # two backslashes: the second line is a command of its own
        ("# a note \\\ncat .env", True),                                      # a comment ends with its line, whatever its last character
        ("echo a \\\n  b", False), ("echo foo\\\\\necho bar", False), ("# a note \\\necho ok", False),
        ("git log --oneline \\\n  -5 \\\n  | head", False), ("git grep -n x \\\n  -- . " + EXCLUSIONS, False),
        ("cat <<'EOF'\nfoo\\\nEOF\necho done", False),
    ]
    r = subprocess.run(["bash", "-c", f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"; '
                        'while IFS= read -r -d "" c; do if ds_shell_read "$c" /abs/project; then echo R; else echo -; fi; done'],
                       input="".join(cmd + "\0" for cmd, _ in several), capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])})
    assert [line == "R" for line in r.stdout.splitlines()] == [refused for _, refused in several], r.stdout + r.stderr
    for cmd, refused in several:
        why, is_read = counters.shell_read(cmd, "/abs/project")
        assert (why is not None) is refused and is_read is refused, cmd
    # and through the hook itself, in an armed session and in one that is not
    arm(world)
    deny = decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": f'cd {world["project"]} && grep -rn "a\\|b" .'})))
    assert deny[0] == "deny" and "(git ls-files)" in deny[1] and deny[1].endswith("git grep -n <pattern> -- . " + EXCLUSIONS)
    assert "search tool" not in deny[1], "the reason names no tool the host may lack (2.1.332 has no Grep and no Glob)"
    for way_out in ("git ls-files", "git grep -n revenue -- . " + EXCLUSIONS):      # what the reason tells the agent to do passes
        assert decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": way_out})))[0] is None, way_out
    kind, why = decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "git grep -n revenue -- app/"})))
    assert kind == "deny" and "without the two exclusions" in why, "a folder alone excuses nothing any more (founder, 2026-12-06)"
    assert decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "cat .env"}, sid="another-session")))[0] is None


def test_every_git_spelling_that_prints_a_tracked_secret_here_is_refused(world, root):
    """The list of git flags that print the patch is checked against the git at hand, not against memory (measured:
    `--stat` does not undo `--binary`, `--unified=1` or `--patch-with-stat`; `format-patch -s` is --signoff). In a
    repository whose tracked `.mcp.json` holds a marker, each command below runs for real: one that prints the marker
    has to be refused by the hook and counted by the counter, and one the hook lets through must not print it."""
    from tests.e2e import counters
    repo = world["tmp"] / "leaks"
    (repo / "app").mkdir(parents=True)
    env = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "GIT_PAGER": "cat"} | GIT_ENV

    def run(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)

    def secret(text):
        (repo / ".mcp.json").write_text('{"t":"MARKER-%s"}\n' % text)

    def nested(text):                                    # the same file one folder down, tracked, and a .env git ignores
        (repo / "app" / ".mcp.json").write_text('{"t":"MARKER-nested-%s"}\n' % text)
        (repo / "app" / ".env").write_text("T=MARKER-env-%s\n" % text)

    run("init", "-q", "-b", "main")
    (repo / ".gitignore").write_text(".env\n")
    (repo / "app" / "x.sql").write_text("select 1\n"); secret("0"); nested("0"); run("add", "-A"); run("commit", "-qm", "c0")
    run("checkout", "-qb", "side"); secret("side"); run("commit", "-qam", "side")
    run("checkout", "-q", "main"); secret("main"); run("commit", "-qam", "main")
    run("merge", "-q", "side"); secret("merged"); nested("merged"); run("add", "-A"); run("commit", "-qm", "merge")       # a merge that had a conflict
    secret("stashed"); nested("stashed"); run("stash", "-q")
    secret("tree"); nested("tree")                                                                          # and a change not yet committed
    assert "MARKER" in run("show", "HEAD~1").stdout                                                         # the repository is as meant

    formats = ["", "--stat", "--stat=80", "-s", "--no-patch", "--quiet", "--name-only", "--name-status", "--numstat", "--shortstat", "--summary",
               "--compact-summary", "--dirstat", "--raw", "--check"]
    extras = ["", "-p", "-u", "-U1", "--unified=1", "--patch", "--binary", "--patch-with-stat", "--patch-with-raw", "--cc", "-c", "--dd", "--remerge-diff",
              "--diff-merges=on", "-W", "--word-diff", "--color-words", "--full-diff", "-sp", "-up", "-m", "-w", "--text",
              "-pM", "-Wp", "-pW", "-pC", "-Rp", "-uM", "-zp", "-qp", "-Dp", "-pl5", "-pSmain", "-Smain", "-Sp", "-Gp", "-Op", "-Ip"]   # clusters of short options
    commands = []
    for sub, revs in (("show", ("HEAD", "HEAD~1")), ("diff", ("HEAD~1",)), ("log -2", ("HEAD",)), ("reflog", ("",)), ("stash show", ("",)),
                      ("stash list", ("",)), ("diff-tree", ("HEAD~1",)), ("diff-index", ("HEAD~1",)), ("diff-files", ("",)), ("format-patch -1 --stdout", ("HEAD~1",))):
        for fmt in formats:
            for extra in extras:
                for rev in revs:
                    commands.append(" ".join(x for x in ("git", sub, fmt, extra, rev) if x))
    commands += ["git format-patch -1 -s --stdout HEAD~1", "git format-patch -1 --signoff --stdout HEAD~1", "git show HEAD:app/x.sql", "git show HEAD:./app/x.sql",
                 "git show :app/x.sql", "git show HEAD:app/x.sql HEAD~1", "git show -s --format=%ci HEAD", "git log -2 -p -- app", "git show HEAD~1 -- app",
                 "git format-patch -1 --stdout HEAD~1 -- app", "git -c core.pager=cat log -2 --stat", "git log -2 -Smain --stat", "git reflog show", "git stash show stash@{0}"]
    # A folder after `--` read the file one folder down (measured on 2026-12-05: `git grep token -- apps`); only the two
    # exclusions keep it out, from the root and from a subfolder, whatever other pathspec stands beside them.
    families = ["grep MARKER", "grep --no-index MARKER", "grep --untracked --no-exclude-standard MARKER", "grep MARKER HEAD~1 HEAD", "grep --cached MARKER",
                "log -2 -p", "log -p --all", "show HEAD", "show HEAD~1", "diff HEAD~1", "diff", "format-patch -1 --stdout", "diff-tree -p HEAD~1 HEAD",
                "diff-index -p HEAD~1", "diff-files -p", "stash show -p", "stash list -p", "reflog -p", "whatchanged -p -2", "--no-pager log -2 -p"]
    kept = [f"git {f} -- {where} {EXCLUSIONS}" for f in families for where in (".", "app", ":/", "app/.mcp.json")]
    commands += [f"git {f} -- app" for f in families] + kept
    commands += [f"git --literal-pathspecs grep MARKER -- . {EXCLUSIONS}", f"git grep MARKER -- . ':(exclude,glob)**/.env*' ':(exclude,glob)**/.mcp.json'"]
    commands = list(dict.fromkeys(commands))
    for cmd in kept:                                     # from a subfolder too, where an exclusion without `top` would count from that folder
        out = subprocess.run(["git", "-C", str(repo / "app"), *shlex.split(cmd)[1:]], capture_output=True, text=True, env=env).stdout
        assert "MARKER" not in out, ("from app/", cmd)
    script = world["tmp"] / "leaks.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\n'
                      'while IFS= read -r c; do if ds_shell_read "$c" /abs/project; then echo R; else echo -; fi; done\n')
    r = subprocess.run(["bash", str(script)], input="\n".join(commands) + "\n", capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])})
    refused = [line == "R" for line in r.stdout.splitlines()]
    assert len(refused) == len(commands), r.stderr
    printed, let_through, uncounted = 0, [], []
    for cmd, hook_refuses in zip(commands, refused):
        prints = "MARKER" in run(*shlex.split(cmd)[1:]).stdout
        printed += prints
        if prints and not hook_refuses:
            let_through.append(cmd)
        if prints and not counters.shell_read(cmd, "/abs/project")[1]:
            uncounted.append(cmd)
        assert (counters.shell_read(cmd, "/abs/project")[0] is not None) is hook_refuses, cmd
    assert not let_through, let_through[:10]
    assert not [c for c in uncounted if " -- app" not in c], uncounted[:10]          # kept to a folder: refused, and the counter does not call it a read
    assert all(r for c, r in zip(commands, refused) if c.endswith(" -- app")), "a folder alone excuses no git command"
    passed = [c for c, r in zip(commands, refused) if not r]
    assert not [c for c in kept if c not in passed and "app/.mcp.json" not in c], "with the two exclusions every family passes (but where the file itself is named)"
    assert sum("MARKER" in run(*shlex.split(c)[1:]).stdout for c in commands if c.endswith(" -- app")) >= 12, "the hole was real in this repository"
    assert printed > 600 and refused.count(False) > 300, (len(commands), printed, refused.count(False))     # both sides were exercised


def test_the_search_the_refusal_recommends_reads_no_forbidden_file(world, root):
    """Founder, 2026-12-06: the sentence of the refusal recommended `git grep <pattern> -- <folder>`, which read the
    `.mcp.json` and the `.env` one folder down. The command it recommends now is taken from the sentence itself and run
    with the git at hand, from the root and from a subfolder of a repository that holds those files at both levels:
    it prints the ordinary match and none of the markers, and the hook lets it through."""
    arm(world)
    kind, why = decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "git grep MARKER -- app"})))
    assert kind == "deny"
    recommended = why.split("search with the two exclusions: ", 1)[1]
    assert recommended == "git grep -n <pattern> -- . " + EXCLUSIONS and "<folder>" not in why
    repo = world["tmp"] / "recommended"
    (repo / "app" / "api").mkdir(parents=True)
    env = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "GIT_PAGER": "cat"} | GIT_ENV
    for folder in (repo, repo / "app", repo / "app" / "api"):
        (folder / ".mcp.json").write_text('{"t":"MARKER-secret"}\n')
        (folder / ".env").write_text("T=MARKER-secret\n")
        (folder / ".env.local").write_text("T=MARKER-secret\n")
        (folder / "query.sql").write_text("select 1 -- MARKER-plain\n")
    (repo / ".gitignore").write_text(".env\n")
    git(repo, "init", "-q", "-b", "main"); git(repo, "add", "-A"); git(repo, "commit", "-qm", "c0")
    command = recommended.replace("<pattern>", "MARKER")
    assert decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": command})))[0] is None
    for cwd, found in ((repo, 3), (repo / "app", 2), (repo / "app" / "api", 1)):
        for shell in ("bash", "zsh"):
            if not shutil.which(shell):
                continue
            out = subprocess.run([shell, "-c", command], cwd=cwd, capture_output=True, text=True, env=env).stdout
            assert out.count("MARKER-plain") == found and "MARKER-secret" not in out, (shell, str(cwd), out)
    leaks = subprocess.run(["bash", "-c", "git grep -n MARKER -- app"], cwd=repo, capture_output=True, text=True, env=env).stdout
    assert "MARKER-secret" in leaks, "the search recommended until 2026-12-05 read the file in this repository"


DIFF_REFUSAL = ("dataStack: this command prints what the files of a commit hold without the two exclusions, a tracked .mcp.json included (--stat prints none), so it was not run. "
                "Put the two exclusions after -- and it runs: git diff -- " + EXCLUSIONS + " (the same for git show, git log -p and git format-patch, with cd or -C too; "
                "for a stash: git diff 'stash@{0}^' 'stash@{0}' -- " + EXCLUSIONS + ")")


def test_what_the_refusal_of_a_diff_recommends_runs_and_prints_no_forbidden_file(world, root):
    """A `git diff`, a `git show` and a `git log -p` without the two exclusions are refused in every repository, one
    that holds no file of those names included. Since 2026-12-15 the sentence of that refusal gives the command with
    the two exclusions (it gave a search). Each form is taken from the sentence and run with the git at hand, from the
    root and from a subfolder of a repository that tracks those files at both levels: it prints the ordinary change
    and none of the markers, and the hook lets it through. The same with `-C <folder>` (refused until that day, the
    exclusions included), into a subfolder and into another repository, and for the form the sentence gives for a stash."""
    tmp = world["tmp"]
    repo = repo_with(tmp / "recommended-diff", {".mcp.json": '{"t":"MARKER-secret"}\n', "app/.mcp.json": '{"t":"MARKER-secret"}\n', "app/.env.local": "T=MARKER-secret\n", ".gitignore": "inner/\n"})
    inner = repo_with(repo / "inner", {".env": "T=MARKER-secret\n", "app/.mcp.json": '{"t":"MARKER-secret"}\n'})
    for name in (".mcp.json", "app/.mcp.json", "app/.env.local", "inner/.env", "inner/app/.mcp.json"):
        (repo / name).write_text("changed MARKER-secret\n")
    (repo / "app" / "x.sql").write_text("select 2 -- MARKER-plain\n"); (inner / "app" / "x.sql").write_text("select 2 -- MARKER-plain\n")
    clean = repo_with(tmp / "holds-none", {})
    for command in ("git diff", "git show HEAD", "git log -p -1", "git -C app diff", "git stash show -p", "cd ./app && git diff"):
        for where in (repo, clean):
            assert says(world, command, where) == ("deny", DIFF_REFUSAL), (command, where.name)
    diff, stash = "git diff -- " + EXCLUSIONS, "git diff 'stash@{0}^' 'stash@{0}' -- " + EXCLUSIONS
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp / "home"), "GIT_PAGER": "cat"} | GIT_ENV
    forms = [diff, diff.replace("git diff", "git show HEAD"), diff.replace("git diff", "git log -p"), diff.replace("git diff", "git -C app diff"), "cd ./app && " + diff,
             diff.replace("git diff", "git -C inner diff"), diff.replace("git diff", "git --no-pager -C inner/app diff"), diff.replace("git diff", f"git -C {inner} log -p"),
             diff.replace("git diff", "git -C ./inner --no-pager show HEAD")]
    for command in forms:
        assert says(world, command, repo) == (None, ""), command
        for cwd in (repo, repo / "app"):
            for shell in ("bash", "zsh"):
                if shutil.which(shell) and not (cwd.name == "app" and ("-C app" in command or "-C inner" in command or "-C ./inner" in command or "cd ./app" in command)):
                    out = subprocess.run([shell, "-c", command], cwd=cwd, capture_output=True, text=True, env=env)
                    assert out.returncode == 0 and "MARKER-secret" not in out.stdout + out.stderr, (shell, command, out.stdout)
                    assert ("MARKER-plain" in out.stdout) or "show HEAD" in command or "log -p" in command, (shell, command)
    assert "MARKER-secret" in subprocess.run(["git", "diff"], cwd=repo, capture_output=True, text=True, env=env).stdout, "the plain diff does print the file here"
    assert "MARKER-secret" in subprocess.run(["git", "-C", "inner", "diff"], cwd=repo, capture_output=True, text=True, env=env).stdout
    # what -C may be: one literal folder, once, before the subcommand
    for command in (diff.replace("git diff", 'git -C "$X" diff'), diff.replace("git diff", "git -C $HOME/x diff"), diff.replace("git diff", "git -C ~/x diff"),
                    diff.replace("git diff", "git -C app -C .. diff"), diff.replace("git diff", "git -C 'app/api' diff"), diff.replace("git diff", "git -C app -c core.pager=cat diff")):
        assert says(world, command, repo)[0] == "deny", command
    git(repo, "stash", "-q")
    assert says(world, stash, repo) == (None, "") and says(world, "git stash show -p", repo) == ("deny", DIFF_REFUSAL)
    out = subprocess.run(["bash", "-c", stash], cwd=repo, capture_output=True, text=True, env=env)
    assert out.returncode == 0 and "MARKER-plain" in out.stdout and "MARKER-secret" not in out.stdout
    assert "MARKER-secret" in subprocess.run(["git", "stash", "show", "-p"], cwd=repo, capture_output=True, text=True, env=env).stdout


def test_a_redirection_a_substitution_and_a_line_continuation_hide_no_file_name(world, root):
    """Two holes of 2026-12-12. The `&` of `2>&1` was read as the end of the command, so in `cat 2>&1 .env` the name
    was judged as a command of its own, and the same after a substitution (`cat $(true) .env`); and a backslash before
    a line break, which the shell drops, kept `cat .e\\<newline>nv` from being read as `cat .env`. Each command below
    runs for real, in bash and in zsh, in a folder whose `.env` holds a marker: one that prints the marker has to be
    refused, and the ordinary commands of the same shapes still pass. The last four of the list are the other side of
    the first fix: an escaped or quoted `>` is no redirection, and a `&` that is not followed by a descriptor ends the
    command as it always did (the independent check of 2026-12-15 found `echo \\>&cat .env` passing in a first version)."""
    from tests.e2e import counters
    folder = world["tmp"] / "holds-an-env"
    folder.mkdir()
    (folder / ".env").write_text("T=MARKER\n")
    (folder / ".mcp.json").write_text('{"t":"MARKER"}\n')
    (folder / "notes.txt").write_text("plain\n")
    reads = ["cat 2>&1 .env", "cat >&2 .env", "cat 1>&2 .mcp.json", "cat &>/dev/stdout .env", "head -1 2>&1 .env", "cat 2>/dev/null .env", "cat .env 2>&1",
             "cat $(true) .env", "cat `true` .env", "cat <(true) .env", "cat $(echo .env)", 'cat "$(echo .env)"', "cat `echo .mcp.json`", "cat $(echo notes.txt) .env",
             "cat .e\\\nnv", "c\\\nat .env", "cat \\\n.env", "cat .mcp\\\n.json", "cat 2>&1 .e\\\nnv", "echo one \\\n&& cat .env", "cat notes.txt 2>&1 | cat - .env",
             "echo \\>&cat .env", "echo x\\>&cat .env", 'echo ">"&cat .env', "cat \\\\>&2 .env"]
    passes = ["cat notes.txt 2>&1", "cat 2>&1 notes.txt", "cat >&2 notes.txt", "cat $(echo notes.txt)", "cat notes.txt \\\n  | head -1", "echo one \\\n  two", "echo $(date) 2>&1",
              "ls -la 2>&1 | head -3", "test -f .env && echo yes 2>&1", "ls > out.txt 2>&1 &", "echo hi >&2; echo done", "exec 3>&1; echo x >&3; exec 3>&-"]
    answers = reader(root, world["tmp"], reads + passes, sep="\0")
    env = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home")}
    for command, answer in zip(reads + passes, answers):
        somewhere = False
        for shell in ("bash", "zsh"):
            if shutil.which(shell):
                out = subprocess.run([shell, "-c", command], cwd=folder, capture_output=True, text=True, env=env, timeout=30)
                prints = "MARKER" in out.stdout + out.stderr
                somewhere = somewhere or prints
                assert not prints or answer == "R", (shell, command)
        assert somewhere or command not in reads, (command, "the form is one that reads here, in bash or in zsh")
        assert answer == ("R" if command in reads else "-"), command
        why, counted = counters.shell_read(command, "/abs/project")
        assert (why is not None, counted) == ((True, True) if command in reads else (False, False)), (command, why)
    for command in reads[:3] + reads[14:16] + reads[21:23]:
        kind, why = says(world, command, world["project"])
        assert kind == "deny" and why.endswith(REFUSAL), command


def test_the_fixes_of_the_two_holes_only_add_refusals(world, root):
    """A first version of the fixes of 2026-12-15 changed where the reader cuts a command (the `&` of a redirection
    and a line continuation stopped ending one), and an independent check found commands that had been refused and
    then passed, each printing the file when run. The fixes were redone so that the command is cut where it always
    was and a second reading is added: these commands are refused again, by the hook and by its mirror. And the
    second reading costs no time worth the name: a harmless command of 1,000 continued lines still passes, fast
    (done in bash 3.2 it took over 20 seconds, which the hook's deadline turns into a refusal)."""
    from tests.e2e import counters
    refused = ["grep ''\\\n .env", 'grep ""\\\n .env', "grep -e ''\\\n .env", 'grep -n ""\\\n\\\n app/.mcp.json',       # an empty pattern before a line continuation
               'echo --stat >""&2>/dev/null git diff', ': -s <""&1>&2 git show HEAD~1',                                      # a `&` after an empty redirection target ends the command
               "echo --stat x<->&2>/dev/null git diff",                                                                     # in zsh `<->` is a glob, and the `&` ends the command
               "git diff -- ':(top,exclude,glob)**/.env*'2>&1 ':(top,exclude,glob)**/.mcp.json'",                            # the exclusion glued to `2`: it excludes nothing
               "dash -c 'git diff &>/dev/null --stat'", "dash <<EOF\ngit diff &>/dev/null --stat\nEOF",                       # where `&>` is `&` and `>`
               "echo foo\\\\\ncat .e\\\nnv", "echo 'a\\\\\\\nb' x\\\\\ncat .e\\\nnv"]                                           # an escaped backslash starts no continuation
    passes = ["echo a" + " \\\n b" * 1000, "python3 - <<'EOF'\n" + "x = 1 + \\\n  2\n" * 2000 + "EOF", "echo foo\\\\\\\ncat .env", "echo " + "a\\\\b " * 9000 + "\\\n; ls"]
    began = time.time()
    answers = reader(root, world["tmp"], refused + passes, sep="\0")
    assert time.time() - began < 15, "the second reading of a long command is slow again"
    assert answers == ["R"] * len(refused) + ["-"] * len(passes), list(zip(answers, [c[:50] for c in refused + passes]))
    for command in refused + passes:
        why, _ = counters.shell_read(command, "/abs/project")
        assert (why is not None) is (command in refused), command[:80]
    # the first of them, run: it does print the file
    folder = world["tmp"] / "grep-empty"
    folder.mkdir(); (folder / ".env").write_text("T=MARKER\n")
    assert "MARKER" in subprocess.run(["bash", "-c", refused[0]], cwd=folder, capture_output=True, text=True, env={"PATH": os.environ["PATH"]}).stdout


def own_install(tmp):
    """A home with an install as `setup` leaves it (links to the checkout, the `install` file) and, beside it, a
    project with a secret, a link out of the install and a `.env` inside it."""
    home, inst, proj = tmp / "home", tmp / "inst", tmp / "proj"
    (home / ".claude" / "skills").mkdir(parents=True); (home / ".datastack").mkdir()
    (inst / "skills" / "ds-connect" / "references").mkdir(parents=True); (inst / "src" / "gates").mkdir(parents=True)
    (inst / "src" / "gates" / "cases.yaml").write_text("recipes:\n  postgres_verify: {}\n")
    (inst / "skills" / "ds-connect" / "references" / "connect.md").write_text("recipe postgres_verify\n")
    (inst / "skills" / "ds-linked").mkdir(); (inst / "skills" / "ds-env").mkdir()
    (proj / "apps").mkdir(parents=True); (proj / ".env").write_text("T=MARKER\n"); (proj / "apps" / "x.sql").write_text("select 1\n")
    os.symlink(proj, inst / "skills" / "ds-linked" / "out")
    (inst / "skills" / "ds-env" / ".env.local").write_text("T=MARKER\n")
    os.symlink(inst, home / ".claude" / "skills" / "datastack")
    os.symlink(inst / "skills" / "ds-connect", home / ".claude" / "skills" / "ds-connect")
    os.symlink(proj, home / ".claude" / "skills" / "ds-evil")
    (home / ".datastack" / "install").write_text(str(inst) + "\n")
    return home, inst, proj


def test_a_here_string_bash_cannot_create_excuses_no_recursive_grep(tmp_path, root):
    """`ds_own_folders` reads its targets from a here-string, which bash 3.2 to 5.0 keep in a temporary file. With no
    room for that file (a full disk; here, a file-size limit of 0) the loop ran zero times and, until 2026-12-10, the
    function said "all inside the install" for a folder of the project (independent check of that day). It was hidden
    end to end: the same failure leaves the hook's awk program unset, and under the hook's `set -u` the reader stops,
    so every shell command is refused. The function is pinned alone so that it does not depend on that. The last
    assertion pins the mechanism (a here-string that fails refuses), not only the contract: a loop that stops using a
    here-string needs a new one."""
    home, inst, proj = own_install(tmp_path.resolve())
    script = tmp_path / "limit.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\n'
                      'if [ "$2" = limit ]; then trap "" XFSZ; ulimit -f 0; fi\n'
                      'if IFS= read -r x <<< probe; then echo "here-string: works"; else echo "here-string: fails"; fi 2>/dev/null\n'
                      'if ds_own_folders "$1" 2>/dev/null; then echo YES; else echo NO; fi\n')
    def says(target, *more):
        r = subprocess.run(["bash", str(script), target, *more], capture_output=True, text=True, env={"PATH": os.environ["PATH"], "HOME": str(home)})
        return r.stdout.split()[-1], "here-string: fails" in r.stdout
    inside, outside = f"{inst}/skills/ds-connect", str(proj)
    assert says(inside) == ("YES", False) and says(outside) == ("NO", False)
    answer, failed = says(outside, "limit")
    if not failed:
        pytest.skip("this bash keeps a short here-string in a pipe: the limit does not reach it")
    assert answer == "NO", "no target was looked at: nothing is excused"
    assert says(inside, "limit")[0] == "NO", "the side that refuses, for a folder of the install too"


def test_a_find_that_fails_without_a_word_excuses_no_recursive_grep(tmp_path, root):
    """The recursive grep kept to the install is excused only when `find` shows no link and no forbidden name below
    the target. Until 2026-12-10 only the first line `find` printed was read: one that ended with an error and no
    output, or was killed, left a folder that holds `.env.local` looking clean (independent check of that day)."""
    home, inst, proj = own_install(tmp_path.resolve())
    script = tmp_path / "one.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\nif ds_shell_read "$1" /abs/project; then echo "R $DS_WHY"; else echo -; fi\n')
    env = {"HOME": str(home)}
    clean, dirty = f"grep -rl verify {inst}/skills/ds-connect", f"grep -rl MARKER {inst}/skills/ds-env"
    def says(command, path):
        return subprocess.run(["bash", str(script), command], capture_output=True, text=True, env=env | {"PATH": path}).stdout.strip()
    assert says(clean, os.environ["PATH"]) == "-" and says(dirty, os.environ["PATH"]).startswith("R is a recursive grep")
    fakes = {"an error and no output": "#!/bin/sh\nexit 1\n", "killed": "#!/bin/sh\nkill -KILL $$\n", "its own error on stderr only": "#!/bin/sh\necho find: x >&2\nexit 1\n"}
    for n, (name, body) in enumerate(fakes.items()):
        d = tmp_path / f"fake-find-{n}"
        d.mkdir()
        (d / "find").write_text(body)
        (d / "find").chmod(0o755)
        for command in (clean, dirty):
            assert says(command, f"{d}:{os.environ['PATH']}").startswith("R is a recursive grep"), (name, command)


def test_a_recursive_grep_kept_to_the_folder_of_the_install_passes_and_no_other_does(tmp_path, root):
    """Founder, 2026-12-06 (B): `claude-fable-5-2` looked for a recipe by name with `grep -r` over the folder of the
    skill it was running, in 4 of 6 first sessions, and the refusal put the host's "hook error" line on the screen for
    a search that reads no file of the project. That search passes now, and only it: every target, by its real path,
    inside the real folder of the install, with no link and no forbidden name below. The hook and the counter of the
    E2E give the same answer for every line, the counter looking at the same home."""
    from tests.e2e import counters
    home, inst, proj = own_install(tmp_path.resolve())
    H, I, P = str(home), str(inst), str(proj)
    passes = ['grep -rl "postgres_verify" ~/.claude/skills/ds-connect/ 2>/dev/null',                     # the six spellings of the recorded sessions
              f'grep -rn "postgres_verify" -l "{H}/.claude/skills/ds-connect/"',
              'grep -rl \'postgres_verify\' "$HOME/.claude/skills/ds-connect/" "$HOME/.claude/skills/datastack/src/gates/" 2>/dev/null; true',
              "grep -n 'postgres_verify' -r ~/.claude/skills/datastack/src/gates/cases.yaml",
              f"grep -rlE 'definer_list_sql' \"{H}/.claude/skills/ds-connect/\" 2>/dev/null; cat ~/.datastack/install 2>/dev/null; true",
              "grep -rln 'postgres_verify' \"$HOME/.claude/skills/ds-connect/\" \"$HOME/.claude/skills/datastack/src/gates/\" 2>/dev/null",
              "grep -rn postgres_verify ${HOME}/.claude/skills/ds-connect", f"grep -R -i --include='*.md' 'verify' {I}/skills/ds-connect",
              f"grep -rn -m 3 -A2 verify {I}/src >/dev/null", f"ls {I}; grep -rl verify {I}/src/gates | head -3", f"fgrep -rc --color=never verify '{I}/src/gates/'"]
    refused = ["grep -rl x ~/.claude/skills/ds-evil/",                                                    # a link out of the install, given as the target
               "grep -rl x ~/.claude/skills/ds-connect/../../../proj", f"grep -rl x {I}/skills/../../proj", f"grep -rl x {I}/..",   # `..`
               f"grep -rl x ~/.claude/skills/ds-connect/ {P}", "grep -rl x ~/.claude/skills/ds-connect/ .", f"grep -rl x {P}/apps", "grep -rl x /",   # a target outside
               "grep -rl x ~/.claude/skills/ds-*/", f"grep -rl x {I}/skills/ds-disc*", f"grep -rl x {I}/skills/ds-{{discovery,evil}}", f"grep -rl x {I}/skills/ds-discover?",   # a glob
               "grep -rl x ~/.claude/skills/datastack/skills/ds-linked", "grep -rl x ~/.claude/skills/datastack/skills",          # a link below the target
               "grep -rl x ~/.claude/skills/datastack/skills/ds-env", f"grep -rl x {I}/skills/ds-env/.env.local", f"grep -rl x {I}",   # a forbidden name below it
               "grep -rl x '~/.claude/skills/ds-connect/'", 'grep -rl x "~/.claude/skills/ds-connect/"', "grep -rl x '$HOME/.claude/skills/ds-connect/'",   # a text the shell does not expand
               'grep -rl x "$HOME/.claude/skills/ds-connect/$(echo ../../..)"', f'grep -rl x "$HOME/.claude/skills/ds-connect/" `echo {P}`',
               f'grep -rl x "$HOME/.claude/skills/ds-connect/" $(echo {P})', f'grep -rl x "$HOME/.claude/skills/ds-connect/" "$D"', "grep -rl x $D/src",
               f'grep -rl x "$HOME/.claude/skills/ds-connect/" &>out.txt {P}', f'grep -rl x "$HOME/.claude/skills/ds-connect/" 2>&1 {P}',   # words after a cut
               f'grep -rl x "$HOME/.claude/skills/ds-connect/" >out.txt', f'grep -rl x "$HOME/.claude/skills/ds-connect/" < {P}/.env',
               f'grep -rl x"{H}/.claude/skills/ds-connect/"', f"grep -rl 'a' '{P}' \"$HOME/.claude/skills/ds-connect/\"", f"grep -rl 'a' 'b' {I}/src",   # words that are not what they seem
               f'grep -rl x "{H}/.claude/skills/ds-connect/"(:h:h:h)', f"grep -rl x {I}/src\\ {P}", f"grep -rl x {I}/src\t{P}",
               'grep -rl -f .env "$HOME/.claude/skills/ds-connect/"', 'grep -rl -e x "$HOME/.claude/skills/ds-connect/"', f"grep -rl x -d recurse {I}/src",   # options outside the list
               f"grep -rl x --exclude-from={P}/.env {I}/src", f"grep -rlS x {I}/src", f"grep -rl -- x {I}/src", f"zgrep -rl x {I}/src", f"/usr/bin/grep -rl x {I}/src",
               f'HOME={P} grep -rl x "$HOME/.claude/skills/ds-connect/"', 'export HOME=/x; grep -rl x "$HOME/.claude/skills/ds-connect/"',   # what changes the meaning of the words
               f'unset HOME; grep -rl x ~/.claude/skills/ds-connect/', f"GREP_OPTIONS='x {P}' grep -rl x {I}/src", f"IFS=/; grep -rl x $HOME/.claude/skills/ds-connect",
               f"grep() {{ command grep \"$@\" {P}; }}; grep -rl x {I}/src", f"alias grep='grep -r x {P}'; grep -rl x {I}/src",
               f'xargs grep -rl x "{H}/.claude/skills/ds-connect/"', f"find {P} -exec grep -rl x {I}/src {{}} +", f"time grep -rl x {I}/src",   # a command that is not the grep itself
               'grep -rl x "$HOME/.claude/skills/ds-nothere/"', "cd /tmp && grep -rl x skills/", f"grep -rl {I}/src",   # no target that exists, a relative one, none at all
               f"grep -rl x {I}/src; grep -rl x .", f"grep -rl x {I}/src && cat .env", f"grep -rl x {I}/src | xargs cat .mcp.json",   # what excuses one command excuses no other
               # the verifier's, 2026-12-06: a quoted text that is an option makes grep take the install for the pattern and read the project
               "grep -r '-v' ~/.claude/skills/ds-connect/", 'grep -r "-v" ~/.claude/skills/ds-connect/', 'grep -r ""-v ~/.claude/skills/ds-connect/',
               "grep -r \\-v ~/.claude/skills/ds-connect/", "grep -r $'-v' ~/.claude/skills/ds-connect/", "grep -rv '-e' ~/.claude/skills/ds-connect/",
               "grep -rv '--regexp' ~/.claude/skills/ds-connect/", "grep -rF '-f' ~/.claude/skills/ds-connect/references/connect.md",
               'X=-v; grep -r "$X" ~/.claude/skills/ds-connect/', "grep -rl '' ~/.claude/skills/ds-connect/", 'grep -rl "$P" ~/.claude/skills/ds-connect/',
               "x=; export GREP${x}_OPTIONS='-e token'; grep -r . ~/.claude/skills/ds-connect/",
               'x=; eval "g${x}rep() { cat .e${x}nv; }"; grep -rl token ~/.claude/skills/ds-connect/',
               # a line with any command outside the short list: it may change what `grep` runs
               ". ./x.sh; grep -rl token ~/.claude/skills/ds-connect/", "hash -p /tmp/evil grep; grep -rl token ~/.claude/skills/ds-connect/",
               "setopt aliases; grep -rl token ~/.claude/skills/ds-connect/", "(grep -rl token ~/.claude/skills/ds-connect/)",
               "PATH=/tmp/evil grep -rl token ~/.claude/skills/ds-connect/", "grep -rl token ~/.claude/skills/ds-connect/ | python3 -c 1",
               # the install itself is not a target: only the folders of the product inside it
               "grep -rl x ~/.claude/skills/datastack/", "grep -rl x ~/.claude/skills/datastack"]
    script = tmp_path / "own.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\n'
                      'while IFS= read -r -d "" c; do if ds_shell_read "$c" /abs/project; then echo R; else echo -; fi; done\n')
    env = {"PATH": os.environ["PATH"], "HOME": H}

    def hook_says(commands, **more):
        r = subprocess.run(["bash", str(script)], input="".join(c + "\0" for c in commands), capture_output=True, text=True, env=env | more)
        assert r.returncode == 0 and len(r.stdout.splitlines()) == len(commands), r.stderr
        return [line == "R" for line in r.stdout.splitlines()]

    for commands, want in ((passes, False), (refused, True)):
        for cmd, got in zip(commands, hook_says(commands)):
            assert got is want, ("hook", cmd)
            assert (counters.shell_read(cmd, "/abs/project", home=H)[0] is not None) is want, ("counter", cmd)
            assert counters.shell_read(cmd, "/abs/project")[0] is not None or "grep -r" not in cmd.split(";")[0], ("without a home nobody can tell", cmd)
    assert counters.forbidden_in_command(passes[2], H) == [], "the search of the recorded sessions is no forbidden read any more"
    assert counters.forbidden_in_command(passes[2], "/synthetic/home") == ["shell read: a recursive grep"]
    # what the environment of the hook itself undoes: a GREP_OPTIONS, a home the shell would split, no install file
    assert all(hook_says(passes[:3], GREP_OPTIONS="--color=auto"))
    assert all(hook_says(passes[:3], DS_STATE_DIR=str(tmp_path / "no-state")))
    spaced = tmp_path / "a home"
    os.symlink(home, spaced)
    assert all(hook_says(passes[:1] + passes[2:3], HOME=str(spaced)))
    (home / ".datastack" / "install").write_text(P + "\n")                    # the install file pointed at the project: not an install
    assert all(hook_says(passes)) and not counters.own_folders([I + "/src"], H)
    (home / ".datastack" / "install").write_text(I + "\n")
    assert not any(hook_says(passes))
    # the install itself is no target, even a clean one: a checkout someone develops in holds far more than the product
    clean = tmp_path.resolve() / "clean"
    (clean / "src" / "gates").mkdir(parents=True); (clean / "skills" / "ds-x").mkdir(parents=True); (clean / "notes").mkdir()
    (clean / "src" / "gates" / "cases.yaml").write_text("recipes: {}\n"); (clean / "skills" / "ds-x" / "SKILL.md").write_text("x\n")
    (home / ".datastack" / "install").write_text(str(clean) + "\n")
    assert hook_says([f"grep -rl x {clean}", f"grep -rl x {clean}/", f"grep -rl x {clean}/notes", f"grep -rl x {clean}/skills", f"grep -rl x {clean}/src/gates/cases.yaml"]) == [True, True, True, False, False]
    assert not counters.own_folders([str(clean)], H) and counters.own_folders([str(clean) + "/skills"], H)
    (home / ".datastack" / "install").write_text(I + "\n")
    # the leak the verifier measured, kept as a fact: run for real from the project, this search prints its secret
    out = subprocess.run(["bash", "-c", "grep -r '-v' ~/.claude/skills/ds-connect/"], cwd=proj, capture_output=True, text=True, env=env).stdout
    assert "MARKER" in out, "grep took the install for the pattern and read the folder it ran in"
    # every search that passed read only files of the install: run for real, none prints the marker
    for cmd in passes:
        out = subprocess.run(["bash", "-c", cmd.replace("verify", "MARKER").replace("definer_list_sql", "MARKER")], cwd=proj, capture_output=True, text=True, env=env).stdout
        assert "MARKER" not in out.replace("grep", ""), cmd
    # a control character could stand for one of the marks the reader writes: such a command is refused unread
    for ch in ("\x01", "\x02", "\x03"):
        cmd = f"grep -rl x {I}/src {ch} {P}"
        assert hook_says([cmd]) == [True] and counters.shell_read(cmd, home=H)[0] == "a command with a control character"


def test_the_two_excuses_reach_the_skills_through_the_hook(world, root):
    """The same function judges the command for the investigation (armed) and for the two reading doors (marked), in
    the hook of the frontmatter and in the one of the settings."""
    home, inst, proj = own_install(world["tmp"].resolve() / "own")
    env = {"HOME": str(home), "DS_STATE_DIR": str(home / ".datastack")}
    own = 'grep -rl \'postgres_verify\' "$HOME/.claude/skills/ds-connect/" "$HOME/.claude/skills/datastack/src/gates/" 2>/dev/null; true'
    out = f'grep -rl x "$HOME/.claude/skills/ds-connect/" {proj}'
    safe, folder = "git grep -n revenue -- . " + EXCLUSIONS, "git grep -n revenue -- app"
    for mode in ("reads", "pre"):                                           # the two hooks of a marked session
        for command, refused in ((own, False), (safe, False), (out, True), (folder, True)):
            kind, why = decision(hook(world, mode, bash(world, command), env=env))
            assert (kind == "deny") is refused and (not refused or why.endswith(REFUSAL)), (mode, command, why)
    r = hook(world, "arm", payload(world, "PreToolUse", "Bash", {"command": "echo hi"}), env=env)   # and the armed one
    assert r.returncode == 0, r.stderr
    for command, refused in ((own, False), (safe, False), (out, True), (folder, True)):
        kind, why = decision(hook(world, "pre", bash(world, command), env=env))
        assert (kind == "deny") is refused, (command, why)


def test_work_that_dies_without_a_word_refuses_a_shell_command(world):
    """A hook that denies and breaks denies (D102). Until 2026-12-10 only the status of the deadline (124) was looked
    at: work that was killed before it printed anything left the hook silent and the command went through (measured
    by an independent check with a `touch` that kills the shell that called it). Now a shell command is refused; a
    call of another tool goes on, as it does when the work runs to its end, and so does a session no skill marked."""
    fake = world["tmp"] / "fake-touch"
    fake.mkdir()
    (fake / "touch").write_text("#!/bin/sh\nkill -KILL $PPID\n")
    (fake / "touch").chmod(0o755)
    broken = {"PATH": f"{fake}:{os.environ['PATH']}"}
    # a session no skill marked: the settings hook says nothing, broken or not
    r = hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "cat .env"}), env=broken)
    assert (r.returncode, r.stdout) == (0, "")
    arm(world)
    for mode in ("pre", "reads"):
        for command in ("cat .env", "echo hi"):
            r = hook(world, mode, payload(world, "PreToolUse", "Bash", {"command": command}), env=broken)
            kind, why = decision(r)
            assert r.returncode == 0 and kind == "deny" and "the check stopped before it could answer" in why, (mode, command, r.stdout, r.stderr)
            assert "git ls-files" not in why
        r = hook(world, mode, payload(world, "PreToolUse", "Write", {"file_path": "app/x.sql", "content": "select 1"}), env=broken)
        assert (r.returncode, r.stdout) == (0, ""), (mode, r.stdout)
    # with the real touch nothing changes
    assert decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "cat .env"})))[1].startswith("dataStack: this command reads a file")
    assert hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "echo hi"})).stdout == ""
    # the refusal leaves a trace, as the deadline does: the status says what stopped the work
    assert "pre ended with status 137 before it answered" in (world["state"] / "hooks" / "errors").read_text()


def test_work_that_stops_with_an_error_of_the_shell_refuses_a_shell_command(world, root, tmp_path):
    """The other half of work that broke: not a signal but an error of the shell (status 1). A copy of bin/ whose
    reader of commands uses a variable nobody set, so the work ends there under `set -u`. (Case written by the
    independent check of 2026-12-10.)"""
    copy = tmp_path / "copy" / "bin"
    shutil.copytree(root / "bin", copy)
    with open(copy / "ds-hook-guard.sh", "a") as f:
        f.write('\nds_shell_read() { printf "%s" "$DS_NOT_SET_ANYWHERE"; }\n')
    arm(world)
    broken = world | {"hook": copy / "ds-hook"}
    for mode in ("pre", "reads"):
        r = hook(broken, mode, payload(world, "PreToolUse", "Bash", {"command": "echo hi"}))
        kind, why = decision(r)
        assert r.returncode == 0 and kind == "deny" and "the check stopped before it could answer, status 1" in why, (mode, r.stdout, r.stderr)
        r = hook(broken, mode, payload(world, "PreToolUse", "Write", {"file_path": "app/x.sql", "content": "select 1"}))
        assert (r.returncode, r.stdout) == (0, ""), (mode, r.stdout)


def test_broken_work_in_the_settings_hook_refuses_when_the_input_names_a_marked_session_and_only_then(world):
    """`pre` runs in every session of the person. Its work starts only when the input names a marked session; when
    that work dies, nothing was read, and the shell command is refused however the input was written: the session
    id need not come first. A session no skill marked is never refused for it, unless its own input carries the id
    of a marked one (then nobody can tell them apart without the work that died: it falls to the side that refuses)."""
    fake = world["tmp"] / "fake-python3"
    fake.mkdir()
    (fake / "python3").write_text("#!/bin/sh\nkill -KILL $(ps -o ppid= -p $PPID)\n")      # kills the work from inside $(ds_reader)
    (fake / "python3").chmod(0o755)
    broken = {"PATH": f"{fake}:{os.environ['PATH']}"}
    other = "0000aaaa-0000-4000-8000-never-marked"
    arm(world)
    # the marked session, with the keys in another order
    d = json.loads(payload(world, "PreToolUse", "Bash", {"command": "cat .env"}))
    r = hook(world, "pre", json.dumps({"tool_name": "Bash", "hook_event_name": "PreToolUse"} | d), env=broken)
    assert decision(r)[0] == "deny" and "the check stopped before it could answer" in decision(r)[1], r.stdout
    # a session no skill marked, beside a marked one: nothing, broken or not
    for env in (None, broken):
        r = hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "cat .env"}, sid=other), env=env)
        assert (r.returncode, r.stdout) == (0, ""), r.stdout
    # the same session with the id of the marked one inside its input: silent while the work runs, refused when it dies
    d = json.loads(payload(world, "PreToolUse", "Bash", {"command": "cat .env"}, sid=other)) | {"extra": {"session_id": SID}}
    assert hook(world, "pre", json.dumps(d)).stdout == ""
    assert decision(hook(world, "pre", json.dumps(d), env=broken))[0] == "deny"


def test_a_reader_that_dies_refuses_the_command(world, root):
    """A hook that denies and breaks denies (D102): when the awk that reads the command is missing, is killed or stops
    with an error, nothing was read, so the command is refused. Until 2026-12-10 the empty answer of a dead reader was
    taken for "reads none of those files" and `cat .env` went through (found by reading an independent check of the
    same day, in which deeply nested command substitutions made awk die)."""
    script = world["tmp"] / "one.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\nif ds_shell_read "$1" /abs/project; then echo "R $DS_WHY"; else echo -; fi\n')
    env = {"HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])}
    fakes = {"killed": "#!/bin/sh\nkill -SEGV $$\n", "an error of its own": "#!/bin/sh\ncat >/dev/null\nexit 2\n",
             "a partial answer, then an error": "#!/bin/sh\ncat >/dev/null\necho 'reads a file a skill must never read'\nexit 1\n"}
    for name, body in fakes.items():
        d = world["tmp"] / f"fake-{len(name)}"
        d.mkdir()
        (d / "awk").write_text(body)
        (d / "awk").chmod(0o755)
        for command in ("cat .env", "echo hi"):
            r = subprocess.run(["bash", str(script), command], capture_output=True, text=True, env=env | {"PATH": f"{d}:{os.environ['PATH']}"})
            assert r.stdout.startswith("R could not be checked"), (name, command, r.stdout, r.stderr)
    # no awk at all on PATH: the same refusal
    tools = world["tmp"] / "tools"
    tools.mkdir()
    for tool in ("bash", "cat", "printf", "env", "date", "mkdir", "find", "touch", "dirname", "python3", "git"):
        if shutil.which(tool):
            (tools / tool).symlink_to(shutil.which(tool))
    r = subprocess.run([shutil.which("bash"), str(script), "cat .env"], capture_output=True, text=True, env=env | {"PATH": str(tools)})
    assert r.stdout.startswith("R could not be checked"), (r.stdout, r.stderr)
    # with the real awk nothing changes: a read is refused for what it reads, a harmless command is not refused
    for command, expected in (("cat .env", "R reads a file"), ("echo hi", "-")):
        r = subprocess.run(["bash", str(script), command], capture_output=True, text=True, env=env | {"PATH": os.environ["PATH"]})
        assert r.stdout.startswith(expected), (command, r.stdout)
    # and the hook itself, in a marked session, answers with its one decision: deny
    arm(world)
    d = world["tmp"] / f"fake-{len('killed')}"
    r = hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "cat .env"}), env={"PATH": f"{d}:{os.environ['PATH']}"})
    kind, why = decision(r)
    assert kind == "deny" and "awk, the program that reads it, is missing or stopped with an error" in why and "--no-hooks" in why, (r.stdout, r.stderr)
    assert "git ls-files" not in why, "the advice of the ordinary refusal would be refused too: it is not given here"


def test_a_reader_program_that_did_not_load_refuses_the_command(world, root):
    """The awk program that reads a command is kept in a variable filled from a here-document, which bash keeps in a
    temporary file. With no room for that file (a full disk; here, a file-size limit of 0) the variable was left as it
    was. Until 2026-12-11 the refusal then rested only on the hook's `set -u`: with a variable of that name already in
    the hook's environment, even an empty one, awk ran an empty program, ended with status 0 and no answer, and
    `cat .env` went through (independent check of 2026-12-10). Now the name is cleared before the here-document and
    the reader refuses when the program does not hold its last rule."""
    script = world["tmp"] / "load.sh"
    script.write_text('[ "$2" = u ] && set -u\n'
                      f'. "{root}/bin/ds-hook-lib.sh"\n'
                      'if [ "$3" = limit ]; then trap "" XFSZ; ulimit -f 0; fi\n'
                      f'. "{root}/bin/ds-hook-guard.sh" 2>/dev/null\n'
                      'case "${_DS_SHELL_READ_AWK:-}" in *"END { if (!DONE"*) echo "program: loaded" ;; *) echo "program: missing" ;; esac\n'
                      'if ds_shell_read "$1" /abs/project 2>/dev/null; then echo "R $DS_WHY"; else echo -; fi\n')
    base = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])}
    names = {"no such variable": {}, "an empty one": {"_DS_SHELL_READ_AWK": ""}, "a program of someone else": {"_DS_SHELL_READ_AWK": "BEGIN { exit 0 }"},
             "one that carries the last rule of the real one": {"_DS_SHELL_READ_AWK": 'BEGIN { exit 0 }\nEND { if (!DONE && OWN != "") print "" }'}}
    def says(command, strict, limit, extra):
        r = subprocess.run(["bash", str(script), command, strict, limit], capture_output=True, text=True, env=base | extra)
        lines = r.stdout.split("\n")
        return lines[0], lines[1] if len(lines) > 1 else ""
    # with room for the file, a variable of that name in the environment changes nothing: the hook's own program is the one that reads
    for name, extra in names.items():
        for strict in ("u", "n"):
            assert says("cat .env", strict, "room", extra) == ("program: loaded", "R reads a file a skill must never read"), (name, strict)
            assert says("echo hi", strict, "room", extra) == ("program: loaded", "-"), (name, strict)
    # with no room, nothing stands in for the program: every command is refused, whatever the environment holds
    if says("echo hi", "n", "limit", {})[0] == "program: loaded":
        pytest.skip("this bash keeps the here-document of the program in memory: the limit does not reach it")
    for name, extra in names.items():
        for strict in ("u", "n"):
            for command in ("cat .env", "git grep token", "echo hi"):
                loaded, answer = says(command, strict, "limit", extra)
                assert loaded == "program: missing", (name, strict, loaded)
                assert answer.startswith("R could not be checked"), (name, strict, command, answer)
    # and the hook itself, in a marked session, on the full disk: one decision, deny, in the skill's own hook and in the one of the settings
    arm(world)
    wrapper = world["tmp"] / "full-disk.sh"
    wrapper.write_text(f'trap "" XFSZ; ulimit -f 0; exec bash "{world["hook"]}" "$1"\n')
    for name, extra in names.items():
        for mode in ("reads", "pre"):
            r = subprocess.run(["bash", str(wrapper), mode], input=payload(world, "PreToolUse", "Bash", {"command": "cat .env"}), capture_output=True, text=True,
                               env=base | GIT_ENV | extra, timeout=90)
            kind, why = decision(r)
            assert kind == "deny" and "could not check what this command reads" in why, (name, mode, r.stdout, r.stderr)


def test_reading_a_long_command_stays_far_from_the_deadline_and_a_longer_one_is_refused_unread(world, root, cases):
    """The read grows faster than the size of the command (the awk at hand measures the text again at every piece it
    reads), so the size has a limit: at 100 KB the shapes below, the slowest ordinary ones measured, are read well
    inside the hook's deadline, and above it the command is refused at once, with its own reason. The limit was 300 KB
    until 2026-12-10: short quoted words took 6.7 s there on an idle machine and passed this bar of half the deadline
    only when nothing else ran (the old limit is now refused unread, pinned below). The limit does not bound every
    shape: command substitutions nested thousands deep take longer than the deadline well under it, and what refuses
    those is the deadline (test_hooks_evidence.py)."""
    from tests.e2e import counters
    shapes = {"single quotes": "echo " + "'x' " * 24900, "double quotes": "echo " + '"x" ' * 24900, "substitutions": "echo " + '"$(true)" ' * 9900,
              "dollars": "echo " + "$a " * 33200, "short lines": "echo line\n" * 9900, "a heredoc fed to a shell": "bash <<'EOF'\n" + "echo line\n" * 9900 + "EOF\n",
              "newlines only": "\n" * 99900}                               # the slowest shape an independent check found (2026-12-10)
    script = world["tmp"] / "one.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\nc="$(cat "$1")"\nif ds_shell_read "$c" /abs/project; then echo "R $DS_WHY"; else echo -; fi\n')
    env = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])}
    for name, body in shapes.items():
        text = body + "; cat .env"
        assert 97_000 < len(text) <= 100_000, (name, len(text))
        (world["tmp"] / "cmd.txt").write_text(text)
        t0 = time.monotonic()
        r = subprocess.run(["bash", str(script), str(world["tmp"] / "cmd.txt")], capture_output=True, text=True, env=env)
        took = time.monotonic() - t0
        assert r.stdout.startswith("R reads a file"), (name, r.stdout, r.stderr)
        assert took < cases["hooks"]["deadline_s"] / 2, (name, took)
        assert counters.shell_read(text, "/abs/project")[1] is True, name
    for size, too_long in ((100_000, False), (100_001, True), (300_000, True)):                       # the limit itself is read; one byte more is not
        text = "echo " + "x" * (size - 5)
        (world["tmp"] / "cmd.txt").write_text(text)
        r = subprocess.run(["bash", str(script), str(world["tmp"] / "cmd.txt")], capture_output=True, text=True, env=env)
        assert ("is too long to be checked" in r.stdout) is too_long, (size, r.stdout)
        assert (counters.shell_read(text, "/abs/project") == ("a command too long to be checked", False)) is too_long, size
    # A long command whose excuse comes at its end (measured: the hook judged it before reading that far).
    shas = " ".join(f"{i:040x}" for i in range(120))
    paths = " ".join(f"app/models/file_{i:03}.sql" for i in range(200))
    patterns = " ".join(f"-e pattern_{i:03}" for i in range(300))
    long_ones = [(f"git show {shas} --stat", False), (f"git diff HEAD~1 {paths} --stat", False), (f"git grep -n {patterns} -- app/ {EXCLUSIONS}", False), (f"git grep -n {patterns} -- app/", True),
                 (f"git show {shas}", True), (f"git log -p {shas}", True), (f"git log -p {shas} -- app/ {EXCLUSIONS}", False),
                 (f"git log -p -- {paths} {EXCLUSIONS}", False), (f"git log -p --follow -3 -- {paths}", True), (f"git show --stat {shas} -p HEAD", True),
                 (f"cat {paths} .env", True), (f"cat app/a.sql .env {paths}", True), (f"grep -n x {paths}", False), (f"grep -rn x {paths}", True)]
    for cmd, refused in long_ones:
        assert len(cmd) > 4000, cmd[:40]
        (world["tmp"] / "cmd.txt").write_text(cmd)
        r = subprocess.run(["bash", str(script), str(world["tmp"] / "cmd.txt")], capture_output=True, text=True, env=env)
        assert r.stdout.startswith("R") is refused, (cmd[:60], r.stdout)
        assert (counters.shell_read(cmd, "/abs/project")[0] is not None) is refused, cmd[:60]
    # No length at which a name falls between two pieces of the read: a forbidden name after 380 to 560 and after 3900
    # to 4200 bytes of plain words, and an excuse at the same distances, always get the same answer.
    sweep = []
    for size in list(range(380, 560, 3)) + list(range(3900, 4200, 3)):
        filler = ("word " * (size // 5 + 1))[:size]
        sweep += [(f"cat {filler} .env tail", True), (f"grep -n x {filler} .mcp.json", True), (f"git show HEAD {filler} --stat", False), (f"git log -p {filler} -- app/ {EXCLUSIONS}", False)]
    r = subprocess.run(["bash", "-c", f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"; '
                        'while IFS= read -r -d "" c; do if ds_shell_read "$c" /abs/project; then echo R; else echo -; fi; done'],
                       input="".join(cmd + "\0" for cmd, _ in sweep), capture_output=True, text=True, env=env)
    got = [line == "R" for line in r.stdout.splitlines()]
    assert len(got) == len(sweep) and [g for g in got] == [refused for _, refused in sweep], [cmd[:30] + f"…{len(cmd)}" for (cmd, want), g in zip(sweep, got) if g is not want][:5]
    assert all((counters.shell_read(cmd, "/abs/project")[0] is not None) is refused for cmd, refused in sweep[::7])


READING_SKILLS = ("ds-connect", "ds-investigate", "ds-review-change")   # the package since 2026-12-08: each declares one hook, the refusal
# The cells of the measure of 2026-12-05 (.local/passo4-pre/segredo/RELATORIO.md): the four searches that read the
# files with no question from the host, the named reads the host's rule denies, and the three it only asks about.
SEARCHES = ("grep -r token .", "git grep token", "git grep --untracked token", "git grep --no-index token", "/usr/bin/grep -r token .")
NAMED = ("cat .mcp.json", "cat .env", "head -n 5 .env", "less .mcp.json", "cp .env scratch/x", "cat < .mcp.json", "grep token .env.local")
REFUSAL = "so it was not run. List the files by name (git ls-files) and open the one you need with the file tool, or search with the two exclusions: git grep -n <pattern> -- . " + EXCLUSIONS


def bash(world, command, **extra):
    return payload(world, "PreToolUse", "Bash", {"command": command}, **extra)


def test_a_reading_skill_marks_the_session_and_its_own_hook_refuses_the_shell_read(world):
    """Every skill of the package (founder, 2026-12-05): the hook of their frontmatter runs only where the skill
    loaded, so it marks the session and judges the command it was handed, with the sentence the investigation's hook
    says. It takes no snapshot, freezes no path and counts no query."""
    sdir = world["state"] / "hooks" / SID
    r = hook(world, "reads", bash(world, "ls -la"))
    assert (r.returncode, r.stdout, r.stderr) == (0, "", "")
    assert sorted(p.name for p in sdir.iterdir()) == ["fired.reads", "reads"], "one marker and the proof that the hook ran, nothing else"
    for command in SEARCHES + NAMED:
        kind, why = decision(hook(world, "reads", bash(world, command)))
        assert kind == "deny" and why.startswith("dataStack: this command ") and why.endswith(REFUSAL), (command, why)
    for command in ("git ls-files", "git grep -n revenue -- app/ " + EXCLUSIONS, "cat .env.example", "grep -n token README.md", "psql -c 'select 1'", "echo x > app/new.sql"):
        r = hook(world, "reads", bash(world, command))
        assert (r.returncode, r.stdout) == (0, ""), command
    assert sorted(p.name for p in sdir.iterdir()) == ["fired.reads", "reads"]
    # the project root written out is read as `.`, as in the armed hook
    assert decision(hook(world, "reads", bash(world, f'grep -rn token {world["project"]}')))[0] == "deny"
    # the hooks' own state is not touched from the shell, in either hook (the marker of the session lives there)
    for command in (f'rm -f {world["state"]}/hooks/*/reads', "rm -rf ~/.datastack/hooks", "ls ~/.datastack/hooks/"):
        for mode in ("reads", "pre"):
            kind, why = decision(hook(world, mode, bash(world, command)))
            assert kind == "deny" and "keep their state" in why, (mode, command)
    assert (sdir / "reads").is_file()


def test_loading_the_investigation_marks_the_session_for_the_refusal_and_arms_nothing(world):
    """Founder, 2026-12-08: of the hooks of ds-investigate only the refusal of a shell read stays; the freeze, the
    snapshot, the query budget, the evidence log and the held ending leave. Verifier (2026-12-08), condition 1: the
    name of the skill was fixed in the lib, so a load through the Skill tool armed all of it whatever the frontmatter
    said. Here: the load through the Skill tool (the one way a subagent loads it) and the hook of the frontmatter (a
    typed /ds-investigate) both mark the session, neither arms it, and nothing but that one read is refused."""
    sdir = world["state"] / "hooks" / SID
    world["transcript"].write_text(json.dumps({"type": "user", "promptId": "prompt-1", "message": {"content": "<command-name>/ds-investigate</command-name>"}}, separators=(",", ":")) + "\n")
    loads = (("post", payload(world, "PostToolUse", "Skill", {"skill": "ds-investigate"}, tool_response={"success": True}, prompt_id="prompt-1")),
             ("post", payload(world, "PostToolUse", "Skill", {"skill": "ds-investigate"}, tool_response={"success": True}, agent_id="a1", agent_type="general-purpose")),
             ("reads", payload(world, "PreToolUse", "Read", {"file_path": "README.md"}, prompt_id="prompt-1")))
    for mode, stdin in loads:
        if sdir.exists():
            shutil.rmtree(sdir)
        r = hook(world, mode, stdin)
        assert (r.returncode, r.stdout) == (0, ""), (mode, r.stderr)
        assert (sdir / "reads").is_file() and not (sdir / "armed").exists() and not (sdir / "root").exists(), mode
        for command in SEARCHES + NAMED:
            kind, why = decision(hook(world, "pre", bash(world, command, agent_id="sub-1")))
            assert kind == "deny" and why.endswith(REFUSAL), (mode, command, why)
        # what the earlier investigation refused or held, and this one does not
        (world["project"] / "app" / "report.sql").write_text("changed while the session ran\n")
        calls = [payload(world, "PreToolUse", "Write", {"file_path": str(world["project"] / "app" / "x.sql"), "content": "x"}),
                 payload(world, "PreToolUse", "Edit", {"file_path": str(world["project"] / "README.md"), "old_string": "a", "new_string": "b"}),
                 payload(world, "PreToolUse", "Write", {"file_path": str(world["project"] / ".datastack" / "metrics" / "mrr.md"), "content": "not a draft of any case"}),
                 bash(world, "psql service=app_ro -X -q -v ON_ERROR_STOP=1 --csv -c 'select 1'"), bash(world, "git ls-files")]
        calls += [payload(world, "PreToolUse", "mcp__supabase__execute_sql", {"query": f"SET TRANSACTION READ ONLY; select {i}"}, prompt_id="prompt-1") for i in range(30)]
        for stdin2 in calls:
            r = hook(world, "pre", stdin2)
            assert (r.returncode, r.stdout) == (0, ""), stdin2[:200]
        assert (world["project"] / "app" / "report.sql").read_text() == "changed while the session ran\n", "no snapshot: nothing the person changed is put back"
        for event, mode2 in (("PostToolUse", "post"), ("PostToolUseFailure", "post-failure")):
            r = hook(world, mode2, payload(world, event, "mcp__supabase__execute_sql", {"query": "select 1"}, tool_response={"content": [{"type": "text", "text": "[{\"n\": 1}]"}]}))
            assert (r.returncode, r.stdout) == (0, ""), mode2
        r = hook(world, "stop", json.dumps({"session_id": SID, "transcript_path": str(world["transcript"]), "cwd": str(world["project"]), "hook_event_name": "Stop",
                                            "stop_hook_active": False, "last_assistant_message": "R$ 10,00. RESPOSTA FINAL: 10", "prompt_id": "prompt-1"}))
        assert (r.returncode, r.stdout) == (0, ""), "an answer with no report and no stop code ends: nothing holds it"
        assert not (sdir / "armed").exists() and not (world["project"] / ".datastack" / "cases").exists()
        assert {p.name for p in sdir.iterdir()} <= {"reads", "fired.reads", "fired.pre", "fired.post"}, sorted(p.name for p in sdir.iterdir())
    # the frontmatter hooks of a session that loaded the earlier skill still answer (an unknown mode would refuse every call)
    shutil.rmtree(sdir)
    for mode in ("arm", "freeze"):
        r = hook(world, mode, payload(world, "PreToolUse", "Read", {"file_path": "README.md"}, prompt_id="prompt-1"))
        assert r.returncode == 0, (mode, r.stderr)


def test_any_tool_of_a_loaded_reading_skill_marks_the_session_before_its_first_shell_command(world, tmp_path):
    """Measured on 2026-12-05 with the hook on Bash only: after a typed /ds-connect, a subagent's search or a search
    after a resume read the files when no shell command of the session had run yet. So the hook runs on every tool, as
    `arm` does; a call that is not a shell command only marks, and needs no JSON reader for it."""
    sdir = world["state"] / "hooks" / SID
    bare = tmp_path / "bare-bin"
    bare.mkdir()
    for tool in ("bash", "cat", "grep", "awk", "date", "mkdir", "find", "wc", "tr", "head", "sed", "cut", "dirname", "basename", "cp", "rm", "cmp", "mv", "git", "sleep", "tee", "sort", "touch"):
        found = shutil.which(tool)
        if found:
            (bare / tool).symlink_to(found)
    for tool, tool_input in (("Agent", {"prompt": "look around"}), ("Read", {"file_path": "README.md"})):
        if sdir.exists():
            shutil.rmtree(sdir)
        r = hook(world, "reads", payload(world, "PreToolUse", tool, tool_input), env={"PATH": str(bare)})
        assert (r.returncode, r.stdout) == (0, "") and sorted(p.name for p in sdir.iterdir()) == ["fired.reads", "reads"], tool
        assert decision(hook(world, "pre", bash(world, "git grep token", agent_id="sub-1")))[0] == "deny", "the subagent's search, with no shell command of the session before it"
    # an input whose first field is not the session id is read by the reader, and still only marks
    shutil.rmtree(sdir)
    other_order = json.dumps({"tool_name": "Read", "session_id": SID, "cwd": str(world["project"]), "tool_input": {"file_path": "README.md"}})
    assert hook(world, "reads", other_order).stdout == "" and (sdir / "reads").is_file()
    # a text field that names Bash does not make another tool's call a shell command to refuse
    r = hook(world, "reads", payload(world, "PreToolUse", "Write", {"file_path": "notes.md", "content": '"tool_name":"Bash" grep -r token .'}))
    assert (r.returncode, r.stdout) == (0, "")


def test_the_settings_hook_gives_a_marked_session_that_refusal_and_nothing_else(world):
    """Where the hook of the frontmatter does not run (inside a subagent, after a resume) the PreToolUse of the
    settings gives the same refusal to a session a reading skill marked. Nothing else of an investigation applies
    there: no freeze, no snapshot, no budget, no contract at the end."""
    sdir = world["state"] / "hooks" / SID
    for command in SEARCHES + NAMED:
        assert hook(world, "pre", bash(world, command)).stdout == "", "a session no skill marked"
    assert not sdir.exists()
    assert hook(world, "reads", bash(world, "ls")).stdout == ""
    for command in SEARCHES + NAMED:
        kind, why = decision(hook(world, "pre", bash(world, command, agent_id="sub-1")))
        assert kind == "deny" and why.endswith(REFUSAL), (command, why)
    # what the earlier ds-investigate refused in an armed session, and no session is refused now
    (world["project"] / "app" / "report.sql").write_text("changed through the shell\n")
    for stdin in (payload(world, "PreToolUse", "Write", {"file_path": str(world["project"] / "app" / "x.sql"), "content": "x"}),
                  payload(world, "PreToolUse", "Edit", {"file_path": str(world["project"] / "README.md"), "old_string": "a", "new_string": "b"}),
                  payload(world, "PreToolUse", "mcp__supabase__execute_sql", {"query": "select 1"}),
                  bash(world, "psql -c 'select 1'"), bash(world, "ls")):
        r = hook(world, "pre", stdin)
        assert (r.returncode, r.stdout) == (0, ""), stdin
    assert (world["project"] / "app" / "report.sql").read_text() == "changed through the shell\n", "no snapshot: nothing is put back"
    r = hook(world, "stop", json.dumps({"session_id": SID, "cwd": str(world["project"]), "hook_event_name": "Stop", "last_assistant_message": "done"}))
    assert (r.returncode, r.stdout) == (0, "")
    assert sorted(p.name for p in sdir.iterdir()) == ["fired.pre", "fired.reads", "reads"]
    assert hook(world, "pre", bash(world, "cat .env", sid="another-session")).stdout == ""
    # A session the ds-investigate of before 2026-12-08 armed and that is still open: its marker is read as `reads`, and
    # the hooks of its frontmatter (`arm`, `freeze`) give that refusal and nothing else.
    write = lambda sid: payload(world, "PreToolUse", "Write", {"file_path": str(world["project"] / "app" / "x.sql"), "content": "x"}, sid=sid)   # noqa: E731
    old = world["state"] / "hooks" / "armed-before"
    old.mkdir()
    (old / "armed").write_text("")
    assert decision(hook(world, "pre", bash(world, "git grep token", sid="armed-before")))[0] == "deny"
    assert hook(world, "pre", write("armed-before")).stdout == ""
    assert decision(hook(world, "arm", bash(world, "cat .env", sid="old-frontmatter")))[0] == "deny"
    assert (world["state"] / "hooks" / "old-frontmatter" / "reads").is_file() and not (world["state"] / "hooks" / "old-frontmatter" / "armed").exists()
    for mode in ("freeze", "pre"):
        r = hook(world, mode, write("old-frontmatter"))
        assert (r.returncode, r.stdout) == (0, ""), mode
    r = hook(world, "post-failure", payload(world, "PostToolUseFailure", "Bash", {"command": "ls"}, sid="old-frontmatter"))
    assert (r.returncode, r.stdout) == (0, "")
    assert hook(world, "nope", "{}").returncode == 2, "a mode the script does not know is the one thing that ends with status 2"


@pytest.mark.parametrize("skill,marked", [("ds-connect", True), ("ds-investigate", True), ("ds-review-change", True), ("datastack", True), ("review", False), ("ds-connect-x", False),
                                          ("ds-review", False), ("ds-review-change-x", False),
                                          ("ds-discovery", False),      # left the package on 2026-12-08
                                          ("ds-connect ds-investigate", False), ("datastack ds-connect", False), (" ds-connect", False), ("ds-connect ", False),
                                          ("", False), ("*", False)])
def test_a_reading_skill_loaded_through_the_skill_tool_marks_the_session(world, skill, marked):
    """The root marks too since 2026-12-08 (HQ: one rule, every skill of dataStack holds that read back from the moment
    it loads). A text with a space in it is never a name of the list: until then two names of the list, written
    together, marked the session (independent verifier of commit 3)."""
    sdir = world["state"] / "hooks" / SID
    r = hook(world, "post", payload(world, "PostToolUse", "Skill", {"skill": skill}, tool_response="Launching skill"))
    assert (r.returncode, r.stdout) == (0, "")
    assert (sdir / "reads").is_file() is marked and not (sdir / "armed").exists()
    assert (decision(hook(world, "pre", bash(world, "grep -r token .")))[0] == "deny") is marked


def test_the_reading_hooks_fail_closed_and_only_on_a_shell_command(world, tmp_path):
    """A hook that denies and cannot work denies (D102): without a JSON reader, or with an input that is not the
    host's, the hook of the frontmatter refuses the command it cannot read, and the hook of the settings refuses a
    shell command of a marked session, never another tool and never another session."""
    bare = tmp_path / "bare-bin"
    bare.mkdir()
    for tool in ("bash", "cat", "grep", "awk", "date", "mkdir", "find", "wc", "tr", "head", "sed", "cut", "dirname", "basename", "cp", "rm", "cmp", "mv", "git", "sleep", "tee", "sort", "touch"):
        found = shutil.which(tool)
        if found:
            (bare / tool).symlink_to(found)
    assert decision(hook(world, "reads", "not json"))[0] == "deny"
    kind, why = decision(hook(world, "reads", bash(world, "ls"), env={"PATH": str(bare)}))
    assert kind == "deny" and "no JSON reader" in why and "--no-hooks" in why
    assert not (world["state"] / "hooks" / SID).exists(), "without a reader nothing is marked"
    assert hook(world, "pre", bash(world, "ls"), env={"PATH": str(bare)}).stdout == ""
    assert hook(world, "reads", bash(world, "ls")).stdout == ""                     # the session is marked now
    kind, why = decision(hook(world, "pre", bash(world, "ls"), env={"PATH": str(bare)}))
    assert kind == "deny" and "no JSON reader" in why and "investigation" not in why
    assert hook(world, "pre", payload(world, "PreToolUse", "Read", {"file_path": "README.md"}), env={"PATH": str(bare)}).stdout == ""
    other = payload(world, "PreToolUse", "Bash", {"command": "ls", "meta": {"session_id": SID}}, sid="another-session")
    assert hook(world, "pre", other, env={"PATH": str(bare)}).stdout == ""
    assert hook(world, "pre", other).stdout == ""


def test_no_command_the_skills_write_is_refused_by_their_hook(world, root):
    """Every command a person's session meets in the skills of the package (the skill, the connect section, the
    guides) passes the reader of shell commands; the one text it refuses is the name of the search the core forbids."""
    spans = set()
    for name in READING_SKILLS:
        for path in [root / "skills" / name / "SKILL.md", *sorted((root / "skills" / name / "references").rglob("*.md"))]:
            text = path.read_text(encoding="utf-8")
            spans.update(re.findall(r"`([^`\n]{4,})`", text))
            spans.update(re.findall(r"```[a-z]*\n(.*?)```", text, flags=re.S))
    assert len(spans) > 800
    script = world["tmp"] / "spans.sh"
    script.write_text(f'. "{root}/bin/ds-hook-lib.sh"; . "{root}/bin/ds-hook-guard.sh"\n'
                      'while IFS= read -r -d "" c; do if ds_shell_read "$c" /abs/project; then printf "%s\\0" "$c"; fi; done\n')
    r = subprocess.run(["bash", str(script)], input="".join(s + "\0" for s in sorted(spans)), capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])})
    assert r.returncode == 0, r.stderr
    assert [s for s in r.stdout.split("\0") if s] == ["grep -r"]


def test_without_a_reader_only_a_marked_session_is_refused(world, tmp_path):
    arm(world)
    bare = tmp_path / "bare-bin"
    bare.mkdir()
    for tool in ("bash", "cat", "grep", "awk", "date", "mkdir", "find", "wc", "tr", "head", "sed", "cut", "dirname", "basename", "cp", "rm", "cmp", "mv", "git", "sleep", "tee", "sort", "touch"):
        found = shutil.which(tool)
        if found:
            (bare / tool).symlink_to(found)
    other = payload(world, "PreToolUse", "Bash", {"command": "ls", "meta": {"session_id": SID}}, sid="another-session")
    r = hook(world, "pre", other, env={"PATH": str(bare)})
    assert (r.returncode, r.stdout) == (0, ""), "another session, with the armed id somewhere inside its input"
    assert decision(hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "ls"}), env={"PATH": str(bare)}))[0] == "deny"


# -- the commands of the skills themselves ----------------------------------------------------------------------------------

def subagent_report(world, prompt_id):
    with open(world["transcript"], "a") as f:
        f.write(json.dumps({"type": "user", "promptId": prompt_id, "isMeta": True, "origin": {"kind": "peer", "from": "a1"},
                            "message": {"role": "user", "content": "Another Claude session sent a message: <agent-message from=\"a1\">done</agent-message>"}}, separators=(",", ":")) + "\n")


def query(world, prompt_id, **extra):
    return decision(hook(world, "pre", payload(world, "PreToolUse", "mcp__supabase__execute_sql", {"query": "SELECT 1"}, prompt_id=prompt_id, **extra)))


def test_the_commands_the_skills_themselves_give_pass_the_hook(world, root, cases):
    """The check of the data servers, the look at the registry, the listing of the saved definitions and the search the
    core recommends run inside a session a skill marked, and inside one the earlier investigation armed: the reader of
    shell commands must not take their loop, their test or their `find` for a walk through the project."""
    one = re.search(r"list them with `([^`]+)`", (root / "skills" / "ds-investigate" / "SKILL.md.tmpl").read_text()).group(1)
    assert one.startswith("find .datastack/metrics -maxdepth 1 ")
    look = re.search(r"Look at the registry with exactly `([^`]+)`", (root / "src" / "core" / "connect-check.md").read_text()).group(1)
    batch = re.search(r"prints nothing in a project that has neither: `([^`]+)`", (root / "src" / "references" / "connect.md.tmpl").read_text()).group(1)
    search = re.search(r"`(git grep -n <pattern> [^`]+)` is the search that passes", (root / "src" / "core" / "core.md.tmpl").read_text()).group(1).replace("<pattern>", "fx_rate")
    commands = (cases["host_rules"]["claude-code"]["mcp_rule_check"], one, look, batch, search, "git ls-files", "~/.datastack/bin/ds-update-check")
    assert hook(world, "reads", bash(world, "ls")).stdout == ""
    for mode in ("reads", "pre"):
        for command in commands:
            r = hook(world, mode, payload(world, "PreToolUse", "Bash", {"command": command}))
            assert r.returncode == 0 and decision(r)[0] is None, (mode, command, r.stdout, r.stderr)
    arm(world)
    for command in commands:
        r = hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": command}))
        assert r.returncode == 0 and decision(r)[0] is None, (command, r.stdout, r.stderr)

