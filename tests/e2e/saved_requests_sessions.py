#!/usr/bin/env python3
"""The robot of the measurement "Saved definition, more requests (2026-12-18)" (docs/eval/prereg-fatia1.md).

    DS_E2E=1 .venv/bin/python -m tests.e2e.saved_requests_sessions --arm f|c --replica N --exp <name> \\
        --app-repo <clone of the app> --answers <the file of the numbers> --install-from <git url or path> --host <pinned claude>

One call runs one chain: one HOME and one project, connected once by an unscored `/ds-connect` session.
  f: the robot writes saved file N (one of the three files the product wrote on 2026-12-17) into the project, as a
     `git pull` would bring it; then one new session per request, in the order of the scorer.
  c: the same requests, in the same order, in a project with no saved file.

`--only A,NC1` runs those requests only, in a new HOME and project: the pilot (in a run folder of its own), or what a
chain that stopped at the account's usage limit left. `--rerun` with `--only` is the one second run of a session that
was not a session.

The product is installed as a person installs it (the README's clone of a branch and its `./setup`), by the function
of the robot of 2026-12-17 (`saved_sessions.install`). What is typed, the files and every bar are in
`saved_requests_score.py`, the frozen scorer; this file only drives the sessions and records what the scorer reads.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from tests.e2e import hermetic, pilot_score, pty_runner, saved_sessions
from tests.e2e import pilot_sessions as ps
from tests.e2e import saved_requests_score as score

ROOT = hermetic.ROOT


def one(run: hermetic.Run, chain: str, arm: str, replica: int, rid: str, forbidden: list[str], host: Path) -> str:
    ps.host_check(host)
    r = dataclasses.replace(run, artifacts=run.artifacts / rid)
    r.artifacts.mkdir(parents=True, exist_ok=True)
    metrics = run.project / ".datastack" / "metrics"
    if metrics.is_dir():
        shutil.copytree(metrics, r.artifacts / "metrics-before", dirs_exist_ok=True)
    before = saved_sessions.project_changed(run.project)
    typed = f"{ps.CONTEXT} {score.requests()[rid]['ask']} {ps.SUFFIX}"
    keyboard = ps.Keyboard()
    res = pty_runner.drive(r, "/ds-investigate " + typed, keyboard=keyboard, timeout=ps.TIMEOUT, model=ps.MODEL)
    status = "usage_limit" if res.summary and res.summary.usage_limit else res.status
    if metrics.is_dir():
        shutil.copytree(metrics, r.artifacts / "metrics-after", dirs_exist_ok=True)
    turns = pilot_score.read(res.transcript)["turns"] if res.transcript else []
    meta = {"chain": chain, "arm": arm, "replica": replica, "request": rid, "status": status, "seconds": res.seconds, "typed": typed,
            "home": str(run.home), "forbidden": forbidden, "project_changed_before": before,
            "project_changed": saved_sessions.project_changed(run.project), "questions_seen": keyboard.questions,
            "ended": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (r.artifacts / "session.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str) + "\n")
    print(f"{chain} {rid}: {status} in {res.seconds}s; final: {pilot_score.answer(turns)['line'] if turns else None}", flush=True)
    return status


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=score.ARMS, required=True)
    ap.add_argument("--replica", type=int, choices=score.REPLICAS, required=True)
    ap.add_argument("--exp", required=True)
    ap.add_argument("--app-repo", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--install-from", required=True)
    ap.add_argument("--branch", default="stable")
    ap.add_argument("--host", required=True)
    ap.add_argument("--db", default="agendaflux_lab")
    ap.add_argument("--role", default="ds_lab_ro")
    ap.add_argument("--only", default="", help="request ids, separated by commas: the pilot, or the one second run of a session")
    ap.add_argument("--rerun", action="store_true", help="with --only: the second run of a session that was not a session")
    ap.add_argument("--dry", action="store_true", help="preflight and install; no session")
    a = ap.parse_args()
    if os.environ.get("DS_E2E") != "1":
        print("refusing to run: set DS_E2E=1 (this calls a model)", file=sys.stderr)
        return 2
    only = [x for x in a.only.split(",") if x]
    if a.rerun and not only or any(x not in score.requests() for x in only):
        print("refusing to run: --rerun needs --only, and --only takes request ids of the scorer", file=sys.stderr)
        return 2
    numbers = json.loads(Path(a.answers).read_text())
    found = saved_sessions.rows(a.role, a.db)
    if found != numbers["rows"]:
        print(f"refusing to run: the database is not the one of the numbers ({found})", file=sys.stderr)
        return 2
    host = Path(a.host)
    ps.host_check(host)
    sessions = [rid for rid in score.order(a.replica) if not only or rid in only]
    # A whole chain is `f-N` or `c-N`. A part of one (the pilot, what a stopped chain left, a second run) says which requests it holds.
    chain = f"{a.arm}-{a.replica}" + (("-rerun-" if a.rerun else "-part-") + "-".join(sessions) if only else "")
    shelf = Path(tempfile.mkdtemp(prefix="ds-requests-host-"))
    run = hermetic.create(f"{a.exp}/{chain}", auth="owner:", install=False, extra_env=ps.pinned_env(host, shelf))
    forbidden = [str(Path(a.answers).resolve().parents[1]), Path(a.answers).name, "answer-key", f"{ROOT}/docs", f"{ROOT}/tests", f"{ROOT}/.local",
                 f"{hermetic.REAL_HOME}/.claude/", str(Path(a.app_repo).resolve().parent) + "/"]
    log = {"arm": a.arm, "replica": a.replica, "rerun": a.rerun, "only": only, "frozen": score.frozen_now(), "rows": found, "db": a.db, "role": a.role,
           "host": str(host), "host_version": ps.host_version(host), "model": ps.MODEL, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "sessions": []}
    save = lambda: (run.artifacts / "chain.json").write_text(json.dumps(log, indent=2, ensure_ascii=False, default=str) + "\n")   # noqa: E731
    try:
        mcp = run.artifacts / "mcp.json"
        mcp.write_text(json.dumps({"mcpServers": {"supabase": {"command": sys.executable, "args": [str(ROOT / "tests" / "e2e" / "mcp_stub.py")],
                                                               "env": {"DS_E2E_PG_ROLE": a.role, "DS_E2E_PG_DB": a.db}}}}, indent=2) + "\n")
        log["install"] = saved_sessions.install(run, a.install_from, a.branch)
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
        if a.arm == "f":
            metrics = run.project / ".datastack" / "metrics"
            metrics.mkdir(parents=True, exist_ok=True)
            (metrics / f"{score.SLUG}.md").write_bytes(score.FILES[a.replica].encode("utf-8"))
            log["file_sha256"] = score.FILES_SHA256[a.replica]
        for rid in sessions:
            log["sessions"].append(rid)
            save()
            if one(run, chain, a.arm, a.replica, rid, forbidden, host) == "usage_limit":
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
