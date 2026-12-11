"""Shared helpers for the bash-facing T0 tests (setup, ds-update-check)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from tools import gen

ROOT = Path(__file__).resolve().parents[2]


def run(cmd: list[str], *, env: dict | None = None, cwd: Path | None = None, input_text: str | None = None) -> subprocess.CompletedProcess:
    base = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"), "LC_ALL": "C"}
    if sys.platform == "win32":
        base.update({k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE")})
        cmd = ["bash", *cmd]  # an extensionless bash script is not executable directly on Windows
    if env:
        base.update(env)
    return subprocess.run(cmd, capture_output=True, text=True, env=base, cwd=cwd, input=input_text, timeout=120)


def git(args: list[str], cwd: Path, env: dict | None = None) -> str:
    base = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    if env:
        base.update(env)
    r = subprocess.run(["git", *args], capture_output=True, text=True, env=base, cwd=cwd, timeout=120)
    assert r.returncode == 0, f"git {' '.join(args)} failed: {r.stderr}"
    return r.stdout.strip()


def make_checkout(dest: Path, *, with_fixture_skill: bool = True, init_git: bool = True) -> Path:
    """A minimal copy of this repo with one rendered fixture skill, as a clone would have."""
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("setup", "VERSION"):
        shutil.copy(ROOT / name, dest / name)
    (dest / "bin").mkdir(exist_ok=True)
    for name in ("ds-update-check", "ds-hook", "ds-hook-lib.sh", "ds-hook-guard.sh"):
        shutil.copy(ROOT / "bin" / name, dest / "bin" / name)
    (dest / "src/gates").mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "src/gates/cases.yaml", dest / "src/gates/cases.yaml")
    (dest / "skills").mkdir(exist_ok=True)
    if with_fixture_skill:
        gen.generate(ROOT / "tests/fixtures/skills", out_dir=dest / "skills")
    if sys.platform != "win32":
        os.chmod(dest / "setup", 0o755)
        os.chmod(dest / "bin/ds-update-check", 0o755)
    if init_git:
        git(["init", "-q", "-b", "stable"], dest)
        git(["add", "-A"], dest)
        git(["commit", "-q", "-m", "fixture checkout"], dest)
    return dest


def setup_dirs(tmp: Path) -> dict[str, Path]:
    d = {"claude": tmp / "claude-skills", "agents": tmp / "agents-skills", "state": tmp / "state"}
    return d


def setup_args(d: dict[str, Path]) -> list[str]:
    return ["--claude-dir", str(d["claude"]), "--agents-dir", str(d["agents"]), "--state-dir", str(d["state"])]


def screen_row(text: str, key: str) -> dict[str, str] | None:
    """The rendered screen-text row of `key` (tools/gen.py, src/core/screen.yaml): {en, pt, es}, or None.
    HQ 2026-11-15 14:15: a ready-made screen text lives in the catalog by key, in three languages side by side; the
    tests pin the en column as before and require pt and es beside it."""
    import re as _re
    m = _re.search(r"^\| `" + _re.escape(key) + r"` \| ([^|\n]+) \| ([^|\n]+) \| ([^|\n]+) \|$", text, _re.M)
    return dict(zip(("en", "pt", "es"), (g.strip() for g in m.groups()))) if m else None
