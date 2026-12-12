"""T0: `setup` installs the hooks and registers them in the Claude Code user settings (D123, E3).

On by default, off with `--no-hooks`; only our own entries are ever added or removed; a settings file that is not a
JSON object is left alone; with no JSON reader on PATH nothing is registered and Claude Code reads the rendering
that says the checks are instructions."""
import json
import os
import shutil
import subprocess
import sys

import pytest

from tests.t0.helpers import make_checkout, run, setup_args, setup_dirs
from tests.t0.test_hooks_evidence import TOOLS
from tools import gen

pytestmark = [pytest.mark.t0, pytest.mark.skipif(sys.platform == "win32", reason="the hooks are not registered on Windows in this version")]


@pytest.fixture
def checkout(tmp_path, fixtures):
    c = make_checkout(tmp_path / "datastack", init_git=False)
    gen.generate(fixtures / "skills-hooks", out_dir=c / "skills")          # one skill with hooks: two renderings
    return c


@pytest.fixture
def dirs(tmp_path):
    return setup_dirs(tmp_path) | {"settings": tmp_path / "settings.json"}


def ours(settings_path):
    data = json.loads(settings_path.read_text())
    return {event: [h["command"] for e in entries for h in e["hooks"] if "/bin/ds-hook\"" in h["command"]] for event, entries in data.get("hooks", {}).items()}


def test_install_registers_the_hooks_and_a_second_run_changes_nothing(checkout, dirs):
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    hook = dirs["state"] / "bin" / "ds-hook"
    assert os.access(hook, os.X_OK) and (dirs["state"] / "bin" / "ds-hook-lib.sh").exists()
    assert os.access(hook, os.X_OK) and (dirs["state"] / "bin" / "ds-hook-guard.sh").exists()
    assert ours(dirs["settings"]) == {"PreToolUse": [f'test -x "{hook}" || exit 0; exec bash "{hook}" pre'],
                                      "PostToolUse": [f'test -x "{hook}" || exit 0; exec bash "{hook}" post'],
                                      "PostToolUseFailure": [f'test -x "{hook}" || exit 0; exec bash "{hook}" post-failure'],
                                      "Stop": [f'test -x "{hook}" || exit 0; exec bash "{hook}" stop']}
    registered = json.loads(dirs["settings"].read_text())["hooks"]
    assert "matcher" not in registered["Stop"][0] and registered["PreToolUse"][0]["matcher"] == "*"
    for entries in json.loads(dirs["settings"].read_text())["hooks"].values():
        assert all(h["timeout"] == 25 and h["type"] == "command" for e in entries for h in e["hooks"]), "every registration outlives the hook (D125)"
    assert "hooks: registered in" in r.stdout and "--no-hooks" in r.stdout
    before = dirs["settings"].read_bytes()
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0 and dirs["settings"].read_bytes() == before
    assert not (dirs["settings"].parent / "settings.json.ds-backup").exists(), "nothing to back up: the file did not exist before"
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert f"ok    hooks          registered in {dirs['settings']}" in status.stdout.splitlines()


def test_what_the_person_had_in_the_settings_stays(checkout, dirs):
    mine = {"model": "opus", "permissions": {"deny": ["Read(.env)"]},
            "hooks": {"PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "my-linter"}]}], "Stop": [{"hooks": [{"type": "command", "command": "my-stop"}]}]}}
    dirs["settings"].write_text(json.dumps(mine, indent=4))
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0
    after = json.loads(dirs["settings"].read_text())
    assert after["model"] == "opus" and after["permissions"] == mine["permissions"]
    assert after["hooks"]["Stop"][0] == mine["hooks"]["Stop"][0] and len(after["hooks"]["Stop"]) == 2, "the person's own Stop hook stays, ours comes after it"
    assert after["hooks"]["PostToolUse"][0] == mine["hooks"]["PostToolUse"][0] and len(after["hooks"]["PostToolUse"]) == 2
    assert json.loads((dirs["settings"].parent / "settings.json.ds-backup").read_text()) == mine, "one backup of the file as we found it"
    # Off: only ours leave, and the choice holds on later runs until --hooks.
    r = run([str(checkout / "setup"), "--no-hooks", *setup_args(dirs)])
    assert r.returncode == 0 and json.loads(dirs["settings"].read_text()) == mine and "turned off with --no-hooks" in r.stdout
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0 and json.loads(dirs["settings"].read_text()) == mine
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert any(l.startswith("warn  hooks") and "turned off with --no-hooks" in l for l in status.stdout.splitlines())
    assert run([str(checkout / "setup"), "--hooks", *setup_args(dirs)]).returncode == 0 and set(ours(dirs["settings"])) >= {"PostToolUse", "PostToolUseFailure"}
    assert json.loads((dirs["settings"].parent / "settings.json.ds-backup").read_text()) == mine, "the backup is written once"


@pytest.mark.parametrize("bad", ["{not json", "[]", '{"hooks": []}', '{"hooks": {"PostToolUse": "x"}}'])
def test_a_settings_file_the_hooks_cannot_be_added_to_is_left_as_it_is(checkout, dirs, bad):
    dirs["settings"].write_text(bad)
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode != 0 and dirs["settings"].read_text() == bad
    assert "it was left as it is" in r.stderr and not list(dirs["settings"].parent.glob("settings.json.ds-new.*"))
    assert (dirs["claude"] / "ds-fixture-probe").is_symlink(), "the skills are still installed"


def test_a_symlinked_settings_file_is_written_through_the_link(checkout, dirs, tmp_path):
    real = tmp_path / "dotfiles" / "claude-settings.json"
    real.parent.mkdir()
    real.write_text('{"model": "x"}\n')
    dirs["settings"].symlink_to(real)
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0
    assert dirs["settings"].is_symlink() and json.loads(real.read_text())["model"] == "x" and "PostToolUse" in json.loads(real.read_text())["hooks"]


def test_the_claude_settings_flag_names_another_file(checkout, dirs, tmp_path):
    other = tmp_path / "elsewhere" / "settings.json"
    assert run([str(checkout / "setup"), *setup_args(dirs), "--claude-settings", str(other)]).returncode == 0
    assert "PostToolUse" in ours(other) and not dirs["settings"].exists()


def test_with_hooks_on_claude_code_reads_the_rendering_with_hooks_and_off_the_one_without(checkout, dirs):
    name = "ds-fixture-hooked"
    run([str(checkout / "setup"), *setup_args(dirs)])
    assert (dirs["claude"] / name).resolve() == (checkout / "skills" / name).resolve()
    assert (dirs["agents"] / name).resolve() == (checkout / "skills-agents" / name).resolve()
    run([str(checkout / "setup"), "--no-hooks", *setup_args(dirs)])
    assert (dirs["claude"] / name).resolve() == (checkout / "skills-agents" / name).resolve(), "no hooks registered: the skill must not promise them"
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert f"ok    claude-skills  {name}" in status.stdout.splitlines()
    run([str(checkout / "setup"), "--hooks", *setup_args(dirs)])
    assert (dirs["claude"] / name).resolve() == (checkout / "skills" / name).resolve()


def test_without_awk_nothing_is_registered_and_setup_says_so(checkout, dirs, tmp_path):
    """The hook reads a command with awk, and since 2026-12-10 it refuses every shell command of a marked session when
    awk is missing: so `setup` registers no hook on a machine without it, as it does without a JSON reader, and
    Claude Code reads the rendering that says the checks are instructions. An awk that is there and does not run
    counts as missing."""
    for case, fake in (("missing", None), ("broken", "#!/bin/sh\nexit 127\n")):
        bin_dir = tmp_path / f"bin-{case}"
        bin_dir.mkdir()
        for tool in TOOLS + ("tr", "ls", "id", "sort", "touch", "pwd", "printf", "test", "expr", "python3"):
            found = shutil.which(tool)
            if tool != "awk" and found and not (bin_dir / tool).exists():
                (bin_dir / tool).symlink_to(found)
        if fake:
            (bin_dir / "awk").write_text(fake)
            (bin_dir / "awk").chmod(0o755)
        d = setup_dirs(tmp_path / f"dirs-{case}")
        d["settings"] = tmp_path / f"dirs-{case}" / "settings.json"
        env = {"PATH": str(bin_dir), "HOME": str(tmp_path / f"home-{case}")}
        r = subprocess.run([str(checkout / "setup"), *setup_args(d)], capture_output=True, text=True, env=env)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "off   hooks: no working awk on PATH" in r.stdout, r.stdout
        assert not d["settings"].exists()
        name = "ds-fixture-hooked"
        assert (d["claude"] / name).resolve() == (checkout / "skills-agents" / name).resolve()
        status = subprocess.run([str(checkout / "setup"), "--status", *setup_args(d)], capture_output=True, text=True, env=env)
        assert any(l.startswith("warn  hooks") and "no working awk" in l for l in status.stdout.splitlines()), status.stdout
    # hooks registered while awk was there are taken out of the settings by the next run without it (the JSON reader
    # is there to edit the file), and what else the file holds stays
    run([str(checkout / "setup"), *setup_args(dirs)])
    assert any(ours(dirs["settings"]).values())
    r = subprocess.run([str(checkout / "setup"), *setup_args(dirs)], capture_output=True, text=True, env={"PATH": str(tmp_path / "bin-missing"), "HOME": str(tmp_path / "home-missing")})
    assert r.returncode == 0 and "no working awk on PATH" in r.stdout, r.stdout + r.stderr
    assert not any(ours(dirs["settings"]).values())


def test_without_a_json_reader_nothing_is_registered_and_setup_says_so(checkout, dirs, tmp_path):
    bin_dir = tmp_path / "bare-bin"
    bin_dir.mkdir()
    for tool in TOOLS + ("tr", "ls", "id", "sort", "touch", "pwd", "printf", "test", "expr"):
        found = shutil.which(tool)
        if found and not (bin_dir / tool).exists():
            (bin_dir / tool).symlink_to(found)
    env = {"PATH": str(bin_dir), "HOME": str(tmp_path / "home")}
    r = subprocess.run([str(checkout / "setup"), *setup_args(dirs)], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "hooks: no JSON reader on PATH (python3 or node)" in r.stdout and "was not read or changed" in r.stdout
    assert not dirs["settings"].exists()
    name = "ds-fixture-hooked"
    assert (dirs["claude"] / name).resolve() == (checkout / "skills-agents" / name).resolve(), "Claude Code gets the rendering that says the checks are instructions"
    status = subprocess.run([str(checkout / "setup"), "--status", *setup_args(dirs)], capture_output=True, text=True, env=env)
    assert any(l.startswith("warn  hooks") and "no JSON reader" in l for l in status.stdout.splitlines()), status.stdout


def test_the_installed_hook_keeps_its_state_where_setup_put_it(checkout, dirs, tmp_path):
    run([str(checkout / "setup"), *setup_args(dirs)])
    r = subprocess.run(["bash", str(dirs["state"] / "bin" / "ds-hook"), "reads"], input=json.dumps({"session_id": "s-1"}), capture_output=True, text=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home")})
    assert r.returncode == 0 and (dirs["state"] / "hooks" / "s-1" / "reads").exists()
    assert not (tmp_path / "home" / ".datastack").exists() and not (checkout / "hooks").exists()


def test_the_settings_file_keeps_its_mode_and_a_read_only_one_is_left_alone(checkout, dirs):
    """The settings can hold tokens (`env`). A file only its owner reads stays that way; one that cannot be written
    is not replaced by one that can."""
    dirs["settings"].write_text('{"env": {"TOKEN": "x"}}\n')
    dirs["settings"].chmod(0o600)
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0
    assert oct(dirs["settings"].stat().st_mode & 0o777) == "0o600" and "PostToolUse" in ours(dirs["settings"])
    assert oct((dirs["settings"].parent / "settings.json.ds-backup").stat().st_mode & 0o777) == "0o600"
    run([str(checkout / "setup"), "--no-hooks", *setup_args(dirs)])
    read_only = '{"model": "x"}\n'
    dirs["settings"].write_text(read_only)
    dirs["settings"].chmod(0o444)
    r = run([str(checkout / "setup"), "--hooks", *setup_args(dirs)])
    assert r.returncode != 0 and "not a file this user can write" in r.stderr
    assert dirs["settings"].read_text() == read_only and oct(dirs["settings"].stat().st_mode & 0o777) == "0o444"
    dirs["settings"].chmod(0o644)


def test_a_file_with_nothing_of_ours_is_not_rewritten_when_the_hooks_are_off(checkout, dirs):
    """Not reformatted either: four-space indent, an escaped character and an inline object stay byte for byte."""
    mine = '{\n    "model": "x",\n    "note": "caf\\u00e9",\n    "permissions": {"deny": ["Read(.env)"]}\n}\n'
    dirs["settings"].write_text(mine)
    r = run([str(checkout / "setup"), "--no-hooks", *setup_args(dirs)])
    assert r.returncode == 0 and dirs["settings"].read_text() == mine
    assert not (dirs["settings"].parent / "settings.json.ds-backup").exists()
    assert run([str(checkout / "setup"), "--hooks", *setup_args(dirs)]).returncode == 0
    before = dirs["settings"].read_bytes()
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0 and dirs["settings"].read_bytes() == before, "already registered: not rewritten"


@pytest.mark.parametrize("bad", ['st"ate', "st$(touch PWNED)ate", "st`touch PWNED`ate", "st\\ate"])
def test_a_state_path_that_could_break_out_of_the_registered_command_is_refused(checkout, dirs, tmp_path, bad):
    d = dict(dirs, state=tmp_path / bad)
    r = subprocess.run([str(checkout / "setup"), *setup_args(d)], capture_output=True, text=True, cwd=str(tmp_path), env={"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home")})
    assert r.returncode == 2 and "choose a plain path" in r.stderr
    assert not dirs["settings"].exists() and not list(tmp_path.glob("PWNED*")) and not (dirs["claude"] / "ds-fixture-probe").exists()


def test_a_state_path_with_a_space_registers_a_command_that_runs(checkout, dirs, tmp_path):
    d = dict(dirs, state=tmp_path / "my state")
    assert run([str(checkout / "setup"), *setup_args(d)]).returncode == 0
    for event in ("PreToolUse", "PostToolUse", "PostToolUseFailure", "Stop"):
        command = json.loads(dirs["settings"].read_text())["hooks"][event][0]["hooks"][0]["command"]
        r = subprocess.run(["bash", "-c", command], input="{}", capture_output=True, text=True, env={"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home")})
        assert (r.returncode, r.stdout, r.stderr) == (0, "", ""), event
    status = run([str(checkout / "setup"), "--status", *setup_args(d)])
    assert f"ok    hooks          registered in {dirs['settings']}" in status.stdout.splitlines()


def test_claude_code_gets_the_rendering_with_hooks_only_when_they_were_really_registered(checkout, dirs):
    """A settings file the hooks cannot be added to: setup reports the problem, and the skill Claude Code reads is
    the one that says its checks are instructions, not the one that relies on hooks that are not there."""
    name = "ds-fixture-hooked"
    dirs["settings"].write_text('{"model": "x",} // a comment\n')
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode != 0 and "it was left as it is" in r.stderr
    assert (dirs["claude"] / name).resolve() == (checkout / "skills-agents" / name).resolve()
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert f"ok    claude-skills  {name}" in status.stdout.splitlines() and any(l.startswith("fail  hooks") for l in status.stdout.splitlines())
    dirs["settings"].write_text('{"model": "x"}\n')
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0
    assert (dirs["claude"] / name).resolve() == (checkout / "skills" / name).resolve()


def test_the_mode_is_kept_where_stat_is_the_gnu_one(checkout, dirs, tmp_path):
    """On Linux `stat -f` is about the filesystem and `-c '%a'` gives the mode; on macOS it is the other way round."""
    real = shutil.which("stat")
    gnu = tmp_path / "gnu-bin"
    gnu.mkdir()
    (gnu / "stat").write_text(f"""#!/bin/sh
case "$1" in
  -c) [ "$2" = "%a" ] || exit 1; m="$({real} -c '%a' "$3" 2>/dev/null)" || m="$({real} -f '%Lp' "$3" 2>/dev/null)" || exit 1; printf '%s\\n' "$m"; exit 0 ;;
  -f) printf '  File: "%s"\\n    ID: 0 Namelen: 255 Type: apfs\\nBlock size: 4096\\n' "$3"; exit 1 ;;
esac
exit 1
""")
    (gnu / "stat").chmod(0o755)
    dirs["settings"].write_text('{"model": "x"}\n')
    dirs["settings"].chmod(0o640)
    r = subprocess.run([str(checkout / "setup"), *setup_args(dirs)], capture_output=True, text=True, env={"PATH": f"{gnu}:{os.environ['PATH']}", "HOME": str(tmp_path / "home")})
    assert r.returncode == 0, r.stdout + r.stderr
    assert oct(dirs["settings"].stat().st_mode & 0o777) == "0o640" and "PostToolUse" in ours(dirs["settings"])


def test_a_relative_state_dir_is_registered_as_an_absolute_path(checkout, dirs, tmp_path):
    """The host runs the registered command from the session's folder, so a relative path would never find the hook."""
    d = dict(dirs, state="relstate")
    r = subprocess.run([str(checkout / "setup"), *setup_args(d)], capture_output=True, text=True, cwd=str(tmp_path), env={"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home")})
    assert r.returncode == 0, r.stdout + r.stderr
    hook = tmp_path / "relstate" / "bin" / "ds-hook"
    assert os.access(hook, os.X_OK)
    commands = [c for cs in ours(dirs["settings"]).values() for c in cs]
    assert commands and all(c.startswith(f'test -x "{hook}" || exit 0; exec bash "{hook}" ') for c in commands)

