"""T0: the hooks' runtime (D102, D123, D125): the JSON reader, the deadline and what happens with no reader.

`bin/ds-hook` is bash with a small JSON reader that exists twice (python3, node). The tests feed it the input the host
sends (shapes recorded by the E0 probe on Claude Code 2.1.332) inside a synthetic project, and check what it writes,
what it prints for the host, and what it does when no reader is on PATH."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = [pytest.mark.t0, pytest.mark.skipif(sys.platform == "win32", reason="the hooks are not registered on Windows in this version")]
READERS = [r for r in ("python3", "node") if shutil.which(r)]
CASE = "20261127-receita-ab12"
SID = "5f0c2a9e-1111-4222-8333-444455556666"
TOOLS = ("bash", "cat", "grep", "awk", "date", "mkdir", "find", "wc", "tr", "head", "sed", "cut", "dirname", "basename", "cp", "rm", "cmp", "mv", "chmod", "ln", "readlink", "uname", "git", "env", "sh", "sleep", "tee")


@pytest.fixture
def lib(root):
    return root / "bin" / "ds-hook-lib.sh"


@pytest.fixture
def world(tmp_path, root):
    """A project with the lock the connect section writes (an ask rule on the data server) and one case."""
    project, state = tmp_path / "project", tmp_path / "state"
    (project / ".claude").mkdir(parents=True)
    (project / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"ask": ["mcp__supabase__*", "Bash(*psql *)", "Edit(.datastack/metrics/**)"], "deny": ["Read(.env)"]}}))
    (project / ".datastack" / "cases" / CASE).mkdir(parents=True)
    (project / ".datastack" / "cases" / CASE / "case.md").write_text("# case\n")
    (tmp_path / "transcripts").mkdir()
    return {"project": project, "state": state, "transcripts": tmp_path / "transcripts", "hook": root / "bin" / "ds-hook", "tmp": tmp_path}


def payload(world, event, tool, tool_input, response=None, *, tuid="toolu_01", sid=SID, **extra):
    p = {"session_id": sid, "transcript_path": str(world["transcripts"] / f"{sid}.jsonl"), "cwd": str(world["project"]), "permission_mode": "auto",
         "hook_event_name": event, "tool_name": tool, "tool_input": tool_input, "tool_use_id": tuid} | extra
    if response is not None:
        p["tool_response"] = response
    return json.dumps(p)


def hook(world, mode, stdin, *, reader=None, env=None):
    e = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])}
    if reader:
        e["DS_READER"] = reader
    return subprocess.run(["bash", str(world["hook"]), mode], input=stdin, capture_output=True, text=True, env=e | (env or {}), timeout=60)


def arm(world, sid=SID):
    assert hook(world, "arm", json.dumps({"session_id": sid, "cwd": str(world["project"])})).returncode == 0
    return world["state"] / "hooks" / sid


def mcp_text(rows):
    return [{"type": "text", "text": json.dumps(rows)}]


QUERY = "SET TRANSACTION READ ONLY;\nSELECT count(*) AS n, sum(amount) AS total FROM orders WHERE day = '2026-10-14'\n\n"


# -- the reader ------------------------------------------------------------------------------------------------------

def reader(lib, name, *args, stdin=""):
    return subprocess.run(["bash", "-c", '. "$0"; DS_READER="$1"; shift; ds_json "$@"', str(lib), name, *args], input=stdin.encode(), capture_output=True)


ODD = ('{"session_id":"s","tool_name":"mcp__supabase__execute_sql","tool_use_id":"toolu_\u00e7","tool_input":{"query":"SELECT 12345678901234567890, 1.0, 1e-07\\r\\n",'
       '"__proto__":{"query":"x"},"10":1,"9":2,"big":12345678901234567890,"f":1.0,"e":1e-07,"\\ud83d\\ude00":"astral","lone":"a\\ud800b"},'
       '"tool_response":[{"type":"text","text":"n=12345678901234567890 f=1.0 lone=\\udfff\\n"},{"type":"image"},{"text":7}],"agent_id":null}')


@pytest.mark.skipif(len(READERS) < 2, reason="needs python3 and node to compare the two readers")
def test_the_two_readers_print_the_same_bytes(lib, world, tmp_path):
    """For everything a hook acts on. The inputs include what the two languages serialize differently (large
    integers, floats, keys that look like integers, `__proto__`, characters outside the basic plane, a lone
    surrogate): no value a hook reads is ever re-serialized from a number or an object."""
    big = payload(world, "PostToolUse", "mcp__supabase__execute_sql", {"query": QUERY, "ç": [1, {"b": 2, "a": "é\n\"x\""}]}, mcp_text([{"n": 42, "note": "aç\u2028ão"}]), agent_id="a1")
    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps({"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}, "ç": "é"}, ensure_ascii=False))
    every = ("session_id", "cwd", "tool_name", "tool_use_id", "agent_id", "@statement", "@result_text", "tool_input.file_path", "transcript_path",
             "@statement_sha256", "@tool_use_tag", "tool_input.skill", "tool_input", "tool_input.big", "missing.path")
    calls = [
        (("fields", *every), big),
        (("fields", *every), ODD),
        (("fields", *every), payload(world, "PostToolUse", "mcp__supabase__list_tables", {"schemas": ["public"], "a": 1.50}, {"content": [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]})),
        (("fields", *every), payload(world, "PostToolUse", "Bash", {"command": "psql -c 'select 1'"}, {"stdout": "1\n", "stderr": ""})),
        (("fields", *every), payload(world, "PostToolUse", "mcp__supabase__execute_sql", {"sql": "select 2"}, 12345678901234567890)),
        (("sha256",), QUERY), (("sha256",), "x\r\n\r\n"), (("sha256",), ""),
        (("line", "a=s:x\"y\\z", "b=j:3", "c=j:true", "d=s:ação", "e.f=j:false", "e.g.h=s:deep", "e.i=j:0", "__proto__.x=s:1", "10=s:a", "9=s:b"), ""),
        (("ask-servers", str(world["project"] / ".claude" / "settings.local.json"), str(tmp_path / "absent.json"), str(settings)), ""),
        (("settings-hooks", str(settings), "on", "25", "/h o/.datastack/bin/ds-hook", "PostToolUse:post", "PostToolUseFailure:post-failure"), ""),
        (("settings-hooks", str(tmp_path / "absent.json"), "on", "25", "/s/bin/ds-hook", "Stop:stop"), ""),
    ]
    for args, stdin in calls:
        a, b = (reader(lib, r, *args, stdin=stdin) for r in ("python3", "node"))
        assert a.returncode == b.returncode == 0, (args[0], a.stderr, b.stderr)
        assert a.stdout == b.stdout and a.stdout, (args[0], stdin[:60])
    # What neither accepts: a constant JSON does not have.
    for bad in ('{"session_id": NaN}', '{"session_id": Infinity}'):
        assert reader(lib, "python3", "fields", "session_id", stdin=bad).returncode != 0 and reader(lib, "node", "fields", "session_id", stdin=bad).returncode != 0
    # Nothing to change in the settings: both say so with the same status and print nothing.
    for r in ("python3", "node"):
        x = reader(lib, r, "settings-hooks", str(settings), "off", "25", "/h o/.datastack/bin/ds-hook")
        assert (x.returncode, x.stdout) == (10, b""), r


@pytest.mark.parametrize("name", READERS)
def test_a_tool_without_a_statement_has_none_and_a_response_of_unknown_shape_has_no_text(lib, world, name):
    """Arguments and results are never re-serialized: the two readers would print numbers differently."""
    def fields(p, *paths):
        return reader(lib, name, "fields", *paths, stdin=p).stdout.decode().split("\0")[:-1]
    p = payload(world, "PostToolUse", "mcp__supabase__list_tables", {"schemas": ["public"]}, {"rows": [{"n": 1}]})
    assert fields(p, "@statement", "@result_text", "tool_input") == ["", "", ""]
    p = payload(world, "PostToolUse", "Bash", {"command": "echo psql 4242.5"}, {"stdout": "psql 4242.5\n"})
    assert fields(p, "@statement", "@result_text") == ["", ""], "a shell command is not a statement, and its output is not a result"
    assert fields(ODD, "@statement", "tool_use_id") == ["SELECT 12345678901234567890, 1.0, 1e-07\r\n", "toolu_ç"], "the text as sent: no number is reformatted"


@pytest.mark.parametrize("name", READERS)
def test_the_hash_is_the_one_of_eyes_section_7(lib, name):
    """sha256 of the text sent, as UTF-8, with the line breaks at its end left out and nothing else changed: the same
    definition as `printf '%s' "$(cat <file>)" | shasum -a 256` and as tools/caselib.py. A carriage return stays."""
    assert reader(lib, name, "sha256", stdin=QUERY).stdout.decode() == hashlib.sha256(QUERY.rstrip("\n").encode()).hexdigest()
    assert reader(lib, name, "sha256", stdin=" x \n").stdout.decode() == hashlib.sha256(b" x ").hexdigest(), "inner and leading space stay"
    assert reader(lib, name, "sha256", stdin="select 1\r\n").stdout.decode() == hashlib.sha256(b"select 1\r").hexdigest()


@pytest.mark.parametrize("name", READERS)
def test_the_line_program_nests_dotted_keys_and_the_field_program_hashes_the_statement(lib, world, name):
    out = reader(lib, name, "line", "a=s:1", "r.n=j:5", "r.capped=j:false", "c.status=s:complete").stdout.decode()
    assert out == '{"a":"1","r":{"n":5,"capped":false},"c":{"status":"complete"}}\n'
    p = payload(world, "PostToolUse", "mcp__supabase__execute_sql", {"query": QUERY}, mcp_text([]), tuid="toolu_abc")
    sha, tag = reader(lib, name, "fields", "@statement_sha256", "@tool_use_tag", stdin=p).stdout.decode().split("\0")[:2]
    assert sha == hashlib.sha256(QUERY.rstrip("\n").encode()).hexdigest() and tag == hashlib.sha256(b"toolu_abc").hexdigest()[:4]


@pytest.mark.parametrize("name", READERS)
def test_a_reader_refuses_what_is_not_a_json_object(lib, name):
    for bad in ("", "not json", "[1, 2]", "42"):
        assert reader(lib, name, "fields", "session_id", stdin=bad).returncode != 0, bad


@pytest.mark.parametrize("name", READERS)
def test_settings_hooks_adds_and_removes_only_its_own_entries(lib, name, tmp_path):
    settings = tmp_path / "settings.json"
    def run_it(switch, *events):
        return reader(lib, name, "settings-hooks", str(settings), switch, "25", "/s/bin/ds-hook", *events)
    mine = {"model": "x", "hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "my-own-hook"}]}]}}
    settings.write_text(json.dumps(mine))
    on = json.loads(run_it("on", "PostToolUse:post", "PostToolUseFailure:post-failure").stdout)
    assert on["model"] == "x" and on["hooks"]["PostToolUse"][0] == mine["hooks"]["PostToolUse"][0]
    ours = on["hooks"]["PostToolUse"][1]
    assert ours == {"matcher": "*", "hooks": [{"type": "command", "command": 'test -x "/s/bin/ds-hook" || exit 0; exec bash "/s/bin/ds-hook" post', "timeout": 25}]}
    assert on["hooks"]["PostToolUseFailure"][0]["hooks"][0]["command"].endswith(" post-failure")
    settings.write_text(json.dumps(on, indent=4))
    assert run_it("on", "PostToolUse:post", "PostToolUseFailure:post-failure").returncode == 10, "already registered: nothing to write, whatever the file's formatting"
    assert json.loads(run_it("off").stdout) == mine
    settings.write_text(json.dumps(mine, indent=4))
    assert (run_it("off").returncode, run_it("off").stdout) == (10, b""), "nothing of ours in it: the file is not even reformatted"
    # A group that holds the person's hook beside ours loses only ours; another install's ds-hook is not ours.
    mixed = {"hooks": {"PostToolUse": [{"matcher": "*", "hooks": [
        {"type": "command", "command": "my-audit.sh"},
        {"type": "command", "command": 'test -x "/s/bin/ds-hook" || exit 0; exec bash "/s/bin/ds-hook" post', "timeout": 10},
        {"type": "command", "command": 'bash "/opt/other/bin/ds-hook" post'}]}]}}
    settings.write_text(json.dumps(mixed))
    off = json.loads(run_it("off").stdout)
    assert [h["command"] for h in off["hooks"]["PostToolUse"][0]["hooks"]] == ["my-audit.sh", 'bash "/opt/other/bin/ds-hook" post']
    for bad in ("[]", '{"hooks": []}', '{"hooks": {"Stop": "x"}}', "{not json", '{"a": 1} // comment', '{"a": 1,}'):
        settings.write_text(bad)
        assert run_it("on", "Stop:stop").returncode not in (0, 10), bad
    # What a reader could not write back as it read it is never rewritten: python3 keeps large integers and refuses
    # non-finite numbers; node refuses an integer it would round. Both refuse a byte that is not UTF-8.
    refused = {"python3": ('{"n": 1e400}', '{"n": NaN}'), "node": ('{"n": 12345678901234567890}', '{"a": {"b": [9007199254740993]}}', '{"model": "x", "n": 1e400}', '{"n": [-1e999]}')}[name]
    for bad in refused:
        settings.write_text(bad)
        assert run_it("on", "Stop:stop").returncode not in (0, 10), bad
    settings.write_bytes(b'{"a": "x\xff y", "permissions": {"ask": ["mcp__supabase__*"]}}')
    assert run_it("on", "Stop:stop").returncode not in (0, 10)
    assert reader(lib, name, "ask-servers", str(settings)).stdout == b"", "and such a file names no lock, in either reader"


def test_the_timeout_and_the_events_have_one_source(lib, cases):
    text = lib.read_text()
    assert f"DS_HOOK_TIMEOUT={cases['hooks']['registration_timeout_s']} " in text
    assert 'DS_HOOK_EVENTS="PreToolUse:pre PostToolUse:post PostToolUseFailure:post-failure Stop:stop"' in text
    both = text + (lib.parent / "ds-hook").read_text() + (lib.parent / "ds-hook-guard.sh").read_text()
    assert not re.search(r"permissionDecision\W+allow", both), "a hook of ours never answers allow (D102)"
    # Since 2026-12-08 no hook answers `ask` either: the one that did (the write of a metric contract that passed the
    # check) left with the earlier ds-investigate, and the host's own `ask` rule is what asks. A hook denies or is silent.
    assert not re.search(r"permissionDecision\W+ask", both) and not re.search(r"^\s*ask \"", both, re.M)


# -- the session and its state ------------------------------------------------------------------------------------------

def test_nothing_happens_in_a_session_that_did_not_load_the_skill(world):
    r = hook(world, "post", payload(world, "PostToolUse", "mcp__supabase__execute_sql", {"query": QUERY}, mcp_text([{"n": 1}])))
    assert (r.returncode, r.stdout) == (0, "") and not world["state"].exists()
    arm(world, "another-session")
    r = hook(world, "post", payload(world, "PostToolUse", "mcp__supabase__execute_sql", {"query": QUERY}, mcp_text([{"n": 1}])))
    assert (r.returncode, r.stdout) == (0, "") and not (world["state"] / "hooks" / SID).exists(), "another session's marker arms nothing here"




def test_the_cleanup_never_removes_a_session_that_is_in_use(world):
    """Folders untouched for 7 days go when another session is marked; a hook that works in a session touches its folder."""
    old = arm(world, "old-but-working")
    idle = arm(world, "idle-for-weeks")
    stamp = time.time() - 30 * 86400
    for d in (old, idle):
        os.utime(d, (stamp, stamp))
    hook(world, "pre", payload(world, "PreToolUse", "Bash", {"command": "echo hi"}, sid="old-but-working"))
    arm(world, "new-session")
    assert (old / "reads").exists() and not idle.exists()


def test_a_session_id_that_is_not_a_plain_token_is_never_a_path(world):
    arm(world, "ok-session")
    for sid in ("../../escape", "a/b", "", "x y"):
        hook(world, "arm", json.dumps({"session_id": sid}))
        hook(world, "post", payload(world, "PostToolUse", "mcp__supabase__execute_sql", {"query": "SELECT 1"}, mcp_text([]), sid=sid))
    assert sorted(p.name for p in (world["state"] / "hooks").iterdir()) == ["ok-session"] and not (world["tmp"] / "escape").exists()


def test_state_never_lands_in_the_checkout(world, root):
    """D63. With no DS_STATE_DIR the hook uses the directory setup installed it in, else ~/.datastack."""
    r = subprocess.run(["bash", str(world["hook"]), "reads"], input=json.dumps({"session_id": SID}), capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home")})
    assert r.returncode == 0 and (world["tmp"] / "home" / ".datastack" / "hooks" / SID / "reads").exists()
    assert not (root / "hooks").exists() and not (root / "bin" / "hooks").exists()


# -- no reader on PATH ---------------------------------------------------------------------------------------------------

@pytest.fixture
def bare_path(tmp_path):
    """A PATH with the tools the hook uses and neither python3 nor node."""
    bin_dir = tmp_path / "bare-bin"
    bin_dir.mkdir()
    for tool in TOOLS:
        found = shutil.which(tool)
        if found:
            (bin_dir / tool).symlink_to(found)
    assert not shutil.which("python3", path=str(bin_dir)) and not shutil.which("node", path=str(bin_dir))
    return str(bin_dir)


def test_without_a_reader_the_hook_that_only_marks_lets_the_call_through_and_says_so(world, bare_path):
    """Polarity (D102): the PostToolUse denies nothing, so with no reader it fails open, loudly, and the load of a skill
    through the Skill tool goes unseen. (The hooks that deny get their own polarity in test_hooks_guard.py.)"""
    env = {"PATH": bare_path}
    r = hook(world, "post", payload(world, "PostToolUse", "Skill", {"skill": "ds-connect"}), env=env)
    assert r.returncode == 0 and r.stdout == "" and "no JSON reader (python3 or node)" in r.stderr
    assert not (world["state"] / "hooks" / SID).exists()
    for mode, event in (("post", "PostToolUse"), ("post-failure", "PostToolUseFailure"), ("stop", "Stop"), ("freeze", "PreToolUse")):
        r = hook(world, mode, payload(world, event, "mcp__supabase__execute_sql", {"query": QUERY}), env=env)
        assert (r.returncode, r.stdout, r.stderr) == (0, "", ""), mode
    # the frontmatter hook of a loaded skill still marks the session: the session id is read by text
    r = hook(world, "reads", json.dumps({"session_id": "fresh-session"}), env=env)
    assert r.returncode == 0 and r.stdout == "" and (world["state"] / "hooks" / "fresh-session" / "reads").exists()


def test_a_hook_that_runs_past_its_deadline_stops_itself_and_leaves_a_trace(world, root, tmp_path, cases):
    """D125: the host kills a hook at the registration timeout and lets the call through with no trace of ours. So
    the hook stops by itself first, says so, and records it. Here the deadline is cut to 1 s in a copy of the
    scripts, and the reader is a python3 that hangs."""
    assert f"DS_HOOK_DEADLINE={cases['hooks']['deadline_s']} " in (root / "bin" / "ds-hook-lib.sh").read_text()
    assert cases["hooks"]["deadline_s"] < cases["hooks"]["registration_timeout_s"]
    sdir = arm(world)
    copy = tmp_path / "copy-bin"
    copy.mkdir()
    shutil.copy(root / "bin" / "ds-hook", copy / "ds-hook")
    shutil.copy(root / "bin" / "ds-hook-guard.sh", copy / "ds-hook-guard.sh")
    (copy / "ds-hook-lib.sh").write_text((root / "bin" / "ds-hook-lib.sh").read_text().replace(f"DS_HOOK_DEADLINE={cases['hooks']['deadline_s']} ", "DS_HOOK_DEADLINE=1 "))
    slow = tmp_path / "slow-bin"
    slow.mkdir()
    # A reader that passes the availability check and then hangs: it runs inside a pipeline, as a grandchild.
    (slow / "python3").write_text('#!/bin/sh\ncase "$2" in "import json, hashlib") exit 0 ;; esac\nexec sleep 7.31\n')
    (slow / "python3").chmod(0o755)
    env = {"PATH": f"{slow}:{os.environ['PATH']}", "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])}
    started = time.time()
    # capture_output waits for the pipes to close: a process left behind with the hook's stderr would hold this call.
    r = subprocess.run(["bash", str(copy / "ds-hook"), "post"], input=payload(world, "PostToolUse", "Skill", {"skill": "ds-connect"}),
                       capture_output=True, text=True, env=env, timeout=30)
    assert r.returncode == 0 and r.stdout == "" and "stopped at its own deadline" in r.stderr
    assert time.time() - started < 4, "the pipes closed at the deadline, not when the hung step would have ended"
    assert "post deadline of 1s" in (world["state"] / "hooks" / "errors").read_text()
    # a hook that denies and stops at its own deadline denies (D102)
    r = subprocess.run(["bash", str(copy / "ds-hook"), "reads"], input=payload(world, "PreToolUse", "Bash", {"command": "echo hi"}),
                       capture_output=True, text=True, env=env, timeout=30)
    out = json.loads(r.stdout)["hookSpecificOutput"]
    assert r.returncode == 0 and out["permissionDecision"] == "deny" and "could not check in time what this command reads" in out["permissionDecisionReason"]
    assert sdir.exists()
    time.sleep(0.3)
    left = subprocess.run(["pgrep", "-f", "sleep 7.31"], capture_output=True, text=True).stdout.split()
    assert left == [], "nothing of the hook is still running"


def test_a_hook_that_ends_in_time_leaves_no_watchdog_behind(world, root, tmp_path, cases):
    arm(world)
    copy = tmp_path / "copy-bin"
    copy.mkdir()
    shutil.copy(root / "bin" / "ds-hook", copy / "ds-hook")
    shutil.copy(root / "bin" / "ds-hook-guard.sh", copy / "ds-hook-guard.sh")
    (copy / "ds-hook-lib.sh").write_text((root / "bin" / "ds-hook-lib.sh").read_text().replace(f"DS_HOOK_DEADLINE={cases['hooks']['deadline_s']} ", "DS_HOOK_DEADLINE=19.37 "))
    env = {"PATH": os.environ["PATH"], "HOME": str(world["tmp"] / "home"), "DS_STATE_DIR": str(world["state"])}
    for n in range(3):
        r = subprocess.run(["bash", str(copy / "ds-hook"), "pre"], input=payload(world, "PreToolUse", "Bash", {"command": "echo hi"}, tuid=f"toolu_7{n}"),
                           capture_output=True, text=True, env=env, timeout=30)
        assert (r.returncode, r.stdout) == (0, "") and (world["state"] / "hooks" / SID / "fired.pre").exists()
    time.sleep(0.3)
    assert subprocess.run(["pgrep", "-f", "sleep 19.37"], capture_output=True, text=True).stdout.split() == []


def test_env_i_with_the_system_path_still_refuses_with_or_without_a_reader(world):
    """`env -i PATH=/usr/bin:/bin`: the host's hook environment can be this small. Where the system ships python3
    there (macOS with the developer tools, most Linux), the hook reads the command and refuses it for what it reads;
    elsewhere it refuses because it cannot read it (D102)."""
    e = {"PATH": "/usr/bin:/bin", "DS_STATE_DIR": str(world["state"])}
    r = subprocess.run(["/usr/bin/env", "-i", *[f"{k}={v}" for k, v in e.items()], "bash", str(world["hook"]), "reads"],
                       input=payload(world, "PreToolUse", "Bash", {"command": "cat .env"}), capture_output=True, text=True, timeout=60)
    out = json.loads(r.stdout)["hookSpecificOutput"]
    assert r.returncode == 0 and out["permissionDecision"] == "deny"
    if shutil.which("python3", path="/usr/bin:/bin") or shutil.which("node", path="/usr/bin:/bin"):
        assert "so it was not run" in out["permissionDecisionReason"]
    else:
        assert "no JSON reader" in out["permissionDecisionReason"]


# -- setup ---------------------------------------------------------------------------------------------------------------
