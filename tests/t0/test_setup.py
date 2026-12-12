"""T0: the bash installer (DX-1; D16, D46, D49, D55; A6, A8). Runs against a temporary checkout and temporary host directories."""
import os
import re
import stat
import sys

import pytest

from tests.t0.helpers import make_checkout, run, setup_args, setup_dirs

pytestmark = pytest.mark.t0
symlinks = pytest.mark.skipif(sys.platform == "win32", reason="symlink install is not the Windows path (D55: copies)")


@pytest.fixture
def checkout(tmp_path):
    return make_checkout(tmp_path / "datastack")


@pytest.fixture
def dirs(tmp_path):
    return setup_dirs(tmp_path)


@symlinks
def test_install_links_both_hosts_and_the_state(checkout, dirs):
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    # Both hosts: one top-level entry per skill, a directory symlink into the checkout
    # (the layout the Claude Code docs describe; Codex follows a symlinked directory, A6).
    for root in (dirs["claude"], dirs["agents"]):
        entry = root / "ds-fixture-probe"
        assert entry.is_symlink() and entry.resolve() == (checkout / "skills/ds-fixture-probe").resolve()
        assert (entry / "SKILL.md").is_file() and (entry / "references/eyes.md").is_file()
    # State: install path and the update-check link, executable.
    assert (dirs["state"] / "install").read_text().strip() == str(checkout)
    uc = dirs["state"] / "bin/ds-update-check"
    assert uc.is_symlink() and os.access(uc, os.X_OK)
    assert "/reload-skills" in r.stdout


@symlinks
def test_rerun_is_idempotent_and_removes_stale_skills(checkout, dirs):
    run([str(checkout / "setup"), *setup_args(dirs)])
    # A skill that disappears from the checkout (after an upgrade) is removed from both hosts,
    # including an entry in the pre-A6 layout (real directory with a symlinked SKILL.md).
    stale_claude = dirs["claude"] / "ds-old"
    stale_claude.mkdir()
    os.symlink(checkout / "skills/ds-fixture-probe/SKILL.md", stale_claude / "SKILL.md")
    os.symlink(checkout / "skills/ds-fixture-probe", dirs["agents"] / "ds-old")
    # The person's own link to the checkout root (the documented clone path) is NOT ours and stays.
    os.symlink(checkout, dirs["claude"] / "datastack")
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert not stale_claude.exists() and not (dirs["agents"] / "ds-old").is_symlink()
    assert (dirs["claude"] / "datastack").is_symlink(), "a link to the checkout itself is never removed"
    assert (dirs["claude"] / "ds-fixture-probe").is_symlink()
    assert r.stdout.count("ok    ") >= 3


def test_never_touches_an_entry_that_is_not_ours(checkout, dirs):
    foreign = dirs["claude"] / "ds-fixture-probe"
    foreign.mkdir(parents=True)
    (foreign / "SKILL.md").write_text("the person's own skill\n")
    other = dirs["claude"] / "my-skill"
    other.mkdir()
    (other / "SKILL.md").write_text("mine\n")
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode != 0, "a name clash with the person's skill is reported"
    assert (foreign / "SKILL.md").read_text() == "the person's own skill\n"
    assert (other / "SKILL.md").read_text() == "mine\n"
    assert "not ours" in r.stderr


def test_copy_mode_makes_real_copies(checkout, dirs):
    r = run([str(checkout / "setup"), "--copy", *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert "mode: copy" in r.stdout
    for root in (dirs["claude"], dirs["agents"]):
        entry = root / "ds-fixture-probe"
        assert entry.is_dir() and not entry.is_symlink()
        assert (entry / "SKILL.md").is_file() and not (entry / "SKILL.md").is_symlink()
        assert (entry / "references/eyes.md").is_file()
        assert (entry / ".datastack-owned").read_text().strip() == str(checkout)
    uc = dirs["state"] / "bin/ds-update-check"
    assert uc.is_file() and not uc.is_symlink() and os.access(uc, os.X_OK)
    # Rerun in copy mode refreshes without error.
    r = run([str(checkout / "setup"), "--copy", *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr


@symlinks
def test_runs_from_another_cwd_and_through_a_symlink(checkout, dirs, tmp_path):
    link = tmp_path / "setup-link"
    os.symlink(checkout / "setup", link)
    r = run([str(link), *setup_args(dirs)], cwd=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (dirs["state"] / "install").read_text().strip() == str(checkout), "the checkout is resolved through the link, no cd needed"


@symlinks
def test_status_is_local_prints_no_secret_and_exits_1_only_on_fail(checkout, dirs, tmp_path):
    run([str(checkout / "setup"), *setup_args(dirs)])
    secret_env = {"DATABASE_URL": "postgres://u:supersecret-value@h/db", "PGPASSWORD": "another-secret-value", "PATH": os.environ["PATH"]}
    r = run([str(checkout / "setup"), "--status", *setup_args(dirs)], env=secret_env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "supersecret-value" not in r.stdout + r.stderr and "another-secret-value" not in r.stdout + r.stderr
    version = (checkout / "VERSION").read_text().strip()   # the release in the checkout, whichever it is
    assert re.fullmatch(r"0\.\d+\.\d+", version) and f"version        {version} channel=stable" in r.stdout
    assert "claude-skills  ds-fixture-probe" in r.stdout and "agents-skills  ds-fixture-probe" in r.stdout
    assert "update-check" in r.stdout
    # Break one link: fail and exit 1.
    (dirs["claude"] / "ds-fixture-probe").unlink()
    r = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert r.returncode == 1 and "fail" in r.stdout


@symlinks
def test_status_warns_of_a_link_to_a_skill_that_left_the_checkout_and_the_next_install_removes_it(checkout, dirs, tmp_path):
    """A skill that leaves the package (ds-discovery, 2026-12-08) leaves its links behind until the next install. The
    status says so, as a warning, and never of an entry that is the person's."""
    run([str(checkout / "setup"), *setup_args(dirs)])
    os.symlink(checkout / "skills" / "ds-gone", dirs["claude"] / "ds-gone")
    os.symlink(checkout / "skills-agents" / "ds-gone", dirs["agents"] / "ds-gone")
    (dirs["claude"] / "my-own-skill").mkdir()
    os.symlink(tmp_path / "nowhere", dirs["claude"] / "my-dangling-link")
    r = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    warned = [line for line in r.stdout.splitlines() if line.startswith("warn  stale-link")]
    assert len(warned) == 2 and all("ds-gone is a dataStack entry this checkout does not install; the next install removes it (fix: " in line for line in warned), r.stdout
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0 and r.stdout.count("(skill no longer in this checkout)") == 2
    assert not os.path.lexists(dirs["claude"] / "ds-gone") and not os.path.lexists(dirs["agents"] / "ds-gone")
    assert (dirs["claude"] / "my-own-skill").is_dir() and os.path.lexists(dirs["claude"] / "my-dangling-link"), "what is the person's stays"
    assert "stale-link" not in run([str(checkout / "setup"), "--status", *setup_args(dirs)]).stdout


def _fake_duckdb(tmp_path, body: str) -> dict:
    bindir = tmp_path / "fakebin"
    bindir.mkdir(exist_ok=True)
    f = bindir / "duckdb"
    f.write_text(body)
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return {"PATH": f"{bindir}:{os.environ['PATH']}"}


def test_status_detects_the_pip_wrapper_and_old_versions(checkout, dirs, tmp_path):
    run([str(checkout / "setup"), *setup_args(dirs)])
    # PyPI wrapper: a Python script on PATH named duckdb (F23) -> fail.
    env = _fake_duckdb(tmp_path, "#!/usr/bin/env python3\nprint('v2.0.0 abc')\n")
    r = run([str(checkout / "setup"), "--status", *setup_args(dirs)], env=env)
    assert r.returncode == 1 and "wrapper" in r.stdout
    # Below the minimum (F22) -> fail.
    env = _fake_duckdb(tmp_path, "#!/bin/sh\necho 'v1.4.5 1a2b3c'\n")
    r = run([str(checkout / "setup"), "--status", *setup_args(dirs)], env=env)
    assert r.returncode == 1 and "below the minimum 1.5.6" in r.stdout
    # At or above -> ok.
    env = _fake_duckdb(tmp_path, "#!/bin/sh\necho 'v2.0.0 1a2b3c'\n")
    r = run([str(checkout / "setup"), "--status", *setup_args(dirs)], env=env)
    assert r.returncode == 0 and "ok    duckdb         v2.0.0" in r.stdout


@pytest.mark.skipif(sys.platform != "darwin", reason="BSD tr fails on invalid UTF-8 bytes; GNU tr is byte-oriented and never did (limit of this test)")
def test_status_wrapper_check_handles_binary_bytes_under_a_utf8_locale(checkout, dirs, tmp_path):
    """Rerun finding 3: `tr -d '\\0'` over the first bytes of the real binary raised "tr: Illegal byte sequence" under
    a UTF-8 locale on macOS (BSD tr), and with set -e + pipefail the whole --status aborted without the duckdb and
    psql rows. The check runs under LC_ALL=C and stays silent on stderr. Only BSD tr shows the failure."""
    run([str(checkout / "setup"), *setup_args(dirs)])
    bindir = tmp_path / "fakebin"
    bindir.mkdir(exist_ok=True)
    f = bindir / "duckdb"
    f.write_bytes(b"\x7fELF\xcf\xfa\xed\xfe" + bytes(range(128, 256)) * 2 + b"\n#!/bin/sh\necho 'v2.0.0 1a2b3c'\n")
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    # The file is not runnable as a binary, so the version row may warn; what matters is no tr error and no false "wrapper".
    r = run([str(checkout / "setup"), "--status", *setup_args(dirs)], env={"PATH": f"{bindir}:{os.environ['PATH']}", "LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8"})
    assert "Illegal byte sequence" not in r.stderr, r.stderr
    duck_rows = [l for l in r.stdout.splitlines() if re.match(r"^(ok|warn|fail)\s+duckdb\b", l)]
    assert duck_rows and "wrapper" not in duck_rows[0], duck_rows


def test_channel_switch_without_remote_is_a_noop(checkout, dirs):
    r = run([str(checkout / "setup"), "--channel", "main", *setup_args(dirs)])
    assert r.returncode == 0 and "no origin" in r.stdout
    r = run([str(checkout / "setup"), "--channel", "nightly", *setup_args(dirs)])
    assert r.returncode == 2


def test_channel_switch_with_a_remote(tmp_path, dirs):
    from tests.t0.helpers import git
    origin_work = make_checkout(tmp_path / "origin-work")
    git(["branch", "main"], origin_work)
    bare = tmp_path / "origin.git"
    git(["clone", "-q", "--bare", str(origin_work), str(bare)], tmp_path)
    install = tmp_path / "install"
    git(["clone", "-q", "--single-branch", "--branch", "stable", "--depth", "1", bare.as_uri(), str(install)], tmp_path)
    r = run([str(install / "setup"), "--channel", "main", *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert git(["rev-parse", "--abbrev-ref", "HEAD"], install) == "main"
    r = run([str(install / "setup"), "--status", *setup_args(dirs)])
    assert "channel=main" in r.stdout


def test_setup_without_generated_skills_installs_only_the_state(tmp_path, dirs):
    checkout = make_checkout(tmp_path / "empty", with_fixture_skill=False)
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0 and "no generated skills" in r.stdout
    assert (dirs["state"] / "install").exists()


def test_root_skill_named_like_the_checkout_is_not_linked_as_a_nested_entry(tmp_path, dirs):
    """D44: the clone is ~/.claude/skills/datastack and the root skill is /datastack; a skills/datastack entry
    would collide with the checkout itself, so setup serves the root skill from the checkout root and skips it."""
    checkout = make_checkout(tmp_path / "datastack")
    root_skill = checkout / "skills/datastack"
    root_skill.mkdir()
    (root_skill / "SKILL.md").write_text("---\nname: datastack\ndescription: root\nlicense: MIT\n---\nroot\n")
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (dirs["claude"] / "datastack").exists() and not (dirs["agents"] / "datastack").exists()
    assert (dirs["claude"] / "ds-fixture-probe").is_symlink()


@symlinks
def test_a_link_that_ends_in_dot_dot_is_not_an_entry_of_ours(checkout, dirs):
    """A link whose text names a directory above an entry (the checkout, or skills/) is the person's and stays."""
    run([str(checkout / "setup"), *setup_args(dirs)])
    up = dirs["claude"] / "ds-up"
    os.symlink(str(checkout / "skills") + "/..", up)
    inner = dirs["agents"] / "ds-inner"
    os.symlink(str(checkout / "skills" / "ds-fixture-probe") + "/..", inner)
    slash = dirs["agents"] / "my-link"
    os.symlink(str(checkout / "skills") + "/", slash)
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert up.is_symlink() and inner.is_symlink() and slash.is_symlink(), "none is removed as a stale skill"

