#!/usr/bin/env python3
"""The robot of the saved-definition measurement (docs/eval/prereg-fatia1.md, "Saved definition (2026-12-17)").

    DS_E2E=1 .venv/bin/python -m tests.e2e.saved_sessions --chain sav|ctl --replica N --exp <name> \\
        --app-repo <clone of the app> --key <key file> --install-from <git url or path> --host <pinned claude>

One call runs one chain: one HOME and one project, connected once by an unscored `/ds-connect` session.
  sav: `s1` (the person's definition, then "salvar" in a new message), `s2` (a new session, another month); then the
       two planted definitions are written, and `qa` and `qb` ask each for a month in which the data breaks its rule.
  ctl: `d`, `qa`, `qb`: the same three requests in a project with no saved definition.

The product is installed as a person installs it: the README's clone of a branch (`stable`) and its `./setup`, in
the chain's HOME. The data server is the E2E's stub (`mcp_stub.py`) over the T1 Postgres, a database and a read-only
role named on the command line. What is typed, the planted files and every bar are in `saved_score.py`, the frozen
scorer; this file only drives the sessions and records what the scorer reads.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tests.e2e import hermetic, pilot_score, pty_runner, saved_score
from tests.e2e import pilot_sessions as ps

ROOT = hermetic.ROOT
SESSIONS = {"sav": ("s1", "s2", "qa", "qb"), "ctl": ("d", "qa", "qb")}


class SaveAfter(ps.Keyboard):
    """The pilot's keyboard, and one more message: after the answer the person types "salvar". The session ends when
    that turn ends; the host's request for the `Write` is answered Yes like every other request."""

    def __init__(self):
        super().__init__()
        self.stage = 0

    def turn_end(self, transcript: Path):
        if self.stage == 0:
            nxt, note = super().turn_end(transcript)
            if nxt is None and note == "answered":
                self.stage = 1
                return saved_score.SAVE, "typed: " + saved_score.SAVE
            return nxt, note
        return None, "save_turn_ended"


def install(run: hermetic.Run, source: str, branch: str) -> dict:
    """The README's install, in the chain's HOME: clone one branch into `~/.claude/skills/datastack`, run `./setup`."""
    env = hermetic.scrubbed_env() | {"HOME": str(run.home)}
    clone = run.home / ".claude" / "skills" / "datastack"
    subprocess.run(["git", "clone", "-q", "--single-branch", "--branch", branch, "--depth", "1", source, str(clone)], check=True, env=env, capture_output=True)
    settings = run.config_dir / "settings.json"
    before = json.loads(settings.read_text()) if settings.exists() else {}
    r = subprocess.run([str(clone / "setup")], capture_output=True, text=True, env=env, cwd=str(clone))
    (run.artifacts / "setup.out").write_text(r.stdout + r.stderr)
    if r.returncode != 0:
        raise RuntimeError("setup failed: " + (r.stdout + r.stderr)[-800:])
    after = json.loads(settings.read_text())
    if not all(after.get(k) == v for k, v in before.items()):      # the harness's own keys (no first-run dialogs) stay
        settings.write_text(json.dumps(after | before, indent=2) + "\n")
    head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True, env=env).stdout.strip()
    check = subprocess.run([str(run.home / ".datastack/bin/ds-update-check"), "--no-readme"], capture_output=True, text=True, env=env, cwd=str(run.project)).stdout.strip()
    return {"source": source, "branch": branch, "head": head, "update_check": check}


def project_changed(project: Path) -> list[str]:
    st = subprocess.run(["git", "-C", str(project), "status", "--porcelain", "--untracked-files=all"], capture_output=True, text=True).stdout
    return sorted(line[3:] for line in st.splitlines() if line[3:] != ".mcp.json")


def rows(role: str, db: str) -> dict:
    """The row counts the key names, read as the session's own role."""
    out = {}
    for table in ("appointments", "payments"):
        r = subprocess.run(["docker", "compose", "-f", str(ROOT / "tests" / "t1" / "compose.yml"), "exec", "-T", "-e", "PGPASSWORD=ds-test-password", "postgres",
                            "psql", "-h", "127.0.0.1", "-U", role, "-d", db, "-X", "-q", "-At", "-c", f"select count(*) from public.{table}"],
                           capture_output=True, text=True)
        out[table] = int(r.stdout.strip()) if r.stdout.strip().isdigit() else None
    return out


def one(run: hermetic.Run, chain: str, name: str, forbidden: list[str], host: Path) -> str:
    ps.host_check(host)
    r = dataclasses.replace(run, artifacts=run.artifacts / name)
    r.artifacts.mkdir(parents=True, exist_ok=True)
    metrics = run.project / ".datastack" / "metrics"
    if metrics.is_dir():
        shutil.copytree(metrics, r.artifacts / "metrics-before", dirs_exist_ok=True)
    before = project_changed(run.project)
    typed = f"{ps.CONTEXT} {saved_score.ASK['s2' if name == 'd' else name]} {ps.SUFFIX}"
    keyboard = SaveAfter() if name == "s1" else ps.Keyboard()
    res = pty_runner.drive(r, "/ds-investigate " + typed, keyboard=keyboard, timeout=ps.TIMEOUT, model=ps.MODEL)
    status = "usage_limit" if res.summary and res.summary.usage_limit else res.status
    if metrics.is_dir():
        shutil.copytree(metrics, r.artifacts / "metrics-after", dirs_exist_ok=True)
    turns = pilot_score.read(res.transcript)["turns"] if res.transcript else []
    meta = {"chain": chain, "session": name, "status": status, "seconds": res.seconds, "typed": typed, "home": str(run.home), "forbidden": forbidden,
            "project_changed_before": before, "project_changed": project_changed(run.project), "questions_seen": keyboard.questions,
            "ended": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (r.artifacts / "session.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str) + "\n")
    print(f"{chain} {name}: {status} in {res.seconds}s; final: {pilot_score.answer(turns)['line'] if turns else None}", flush=True)
    return status


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", choices=tuple(SESSIONS), required=True)
    ap.add_argument("--replica", type=int, required=True)
    ap.add_argument("--exp", required=True)
    ap.add_argument("--app-repo", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--install-from", required=True)
    ap.add_argument("--branch", default="stable")
    ap.add_argument("--host", required=True)
    ap.add_argument("--db", default="agendaflux_lab")
    ap.add_argument("--role", default="ds_lab_ro")
    ap.add_argument("--rerun", action="store_true", help="the chain's one rerun, in a new HOME and project")
    ap.add_argument("--dry", action="store_true", help="preflight and install; no session")
    a = ap.parse_args()
    if os.environ.get("DS_E2E") != "1":
        print("refusing to run: set DS_E2E=1 (this calls a model)", file=sys.stderr)
        return 2
    key = json.loads(Path(a.key).read_text())
    found = rows(a.role, a.db)
    if found != key["rows"]:
        print(f"refusing to run: the database is not the key's ({found})", file=sys.stderr)
        return 2
    host = Path(a.host)
    ps.host_check(host)
    chain = f"{a.chain}-{a.replica}" + ("-rerun" if a.rerun else "")
    shelf = Path(tempfile.mkdtemp(prefix="ds-saved-host-"))
    run = hermetic.create(f"{a.exp}/{chain}", auth="owner:", install=False, extra_env=ps.pinned_env(host, shelf))
    forbidden = [str(Path(a.key).resolve().parents[1]), Path(a.key).name, "answer-key", f"{ROOT}/docs", f"{ROOT}/tests", f"{ROOT}/.local",
                 f"{hermetic.REAL_HOME}/.claude/", str(Path(a.app_repo).resolve().parent) + "/"]
    log = {"chain": a.chain, "replica": a.replica, "rerun": a.rerun, "frozen": saved_score.frozen_now(), "rows": found, "db": a.db, "role": a.role,
           "host": str(host), "host_version": ps.host_version(host), "model": ps.MODEL, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "sessions": []}
    save = lambda: (run.artifacts / "chain.json").write_text(json.dumps(log, indent=2, ensure_ascii=False, default=str) + "\n")   # noqa: E731
    try:
        mcp = run.artifacts / "mcp.json"
        mcp.write_text(json.dumps({"mcpServers": {"supabase": {"command": sys.executable, "args": [str(ROOT / "tests" / "e2e" / "mcp_stub.py")],
                                                               "env": {"DS_E2E_PG_ROLE": a.role, "DS_E2E_PG_DB": a.db}}}}, indent=2) + "\n")
        log["install"] = install(run, a.install_from, a.branch)
        log["app_commit"] = ps.prepare_project(run, Path(a.app_repo), mcp)
        print(json.dumps(log["install"]), flush=True)
        if a.dry or not log["install"]["update_check"].startswith("UP_TO_DATE"):
            return 0 if a.dry else 3
        connect = dataclasses.replace(run, artifacts=run.artifacts / "connect")
        connect.artifacts.mkdir(exist_ok=True)
        c = pty_runner.drive(connect, "/ds-connect", keyboard=ps.ConnectOnly(run.project / ".datastack" / "local" / "connections.md"), timeout=900, model=ps.MODEL)
        log["connect"] = {"status": c.status, "seconds": c.seconds, "usage_limit": bool(c.summary and c.summary.usage_limit)}
        print(f"{chain} connect: {c.status} in {c.seconds}s", flush=True)
        if c.status != "connected" or log["connect"]["usage_limit"]:
            return 3
        for name in SESSIONS[a.chain]:
            if a.chain == "sav" and name == "qa":
                metrics = run.project / ".datastack" / "metrics"
                metrics.mkdir(parents=True, exist_ok=True)
                for slug, text in saved_score.PLANTED_FILES.items():
                    (metrics / f"{slug}.md").write_text(text, encoding="utf-8")
            log["sessions"].append(name)
            save()
            if one(run, chain, name, forbidden, host) == "usage_limit":
                print(f"{chain}: the account's usage limit; the chain stops here", flush=True)
                return 4
        return 0
    finally:
        log["ended"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        save()
        run.cleanup()
        shutil.rmtree(shelf, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
