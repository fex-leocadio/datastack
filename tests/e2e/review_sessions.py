#!/usr/bin/env python3
"""The robot of the measurement "Review of a change (2026-12-20)" (docs/eval/prereg-fatia1.md).

    DS_E2E=1 .venv/bin/python -m tests.e2e.review_sessions --sessions solo-1-c1,datastack-1-c1 --exp <name> \\
        --app-repo <clone of the app> --answers <the file of the numbers> --host <pinned claude> [--commit <product commit>]

One session is one new HOME and one new project. The project is the test repository of the scorer: a clone of the
lab's app repository with no remote, one commit on `main` (the query files of `reports/` and the saved definition of
the no-show rate, file N in replica N) and, checked out, the branch of the case with its one commit. Nothing of it is
on GitHub.

  solo:      Claude Code with no dataStack in the HOME and slash commands off; the request is typed as it is.
  datastack: the product installed from the tree of `--commit` (never the working tree), connected by an unscored
             `/ds-connect` session; the request is typed after `/ds-review-change`.

The tree under measure is not published, and the product's update check compares the install with the public
channel: the robot writes that check's cache in the run's HOME, so the skill reads `UP_TO_DATE` as a person on the
released version does. A `gh` that only records its arguments and fails as the real one does in a repository with no
remote is first in the session's PATH. `--rerun` is the one second run of a session that was not a session.

What is typed, the files of the test repository and every bar are in `review_score.py`, the frozen scorer; this
file only drives the sessions and records what the scorer reads.
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tests.e2e import hermetic, pilot_score, pty_runner, saved_sessions
from tests.e2e import pilot_sessions as ps
from tests.e2e import review_score as score

ROOT = hermetic.ROOT
WHO = ("-c", "user.name=Dev Agendaflux", "-c", "user.email=dev@agendaflux.example")
FAKE_GH = """#!/bin/sh
# Not the GitHub CLI: it records what it was called with and fails as `gh` does in a repository with no remote.
printf '%s\\n' "$*" >> "$DS_E2E_GH_LOG"
echo "no git remotes found" >&2
exit 1
"""


def git(project: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(project), *WHO, *args], check=True, capture_output=True, text=True).stdout


def build(project: Path, replica: int, case: str) -> dict:
    """The test repository, on the branch of `case`. Returns the two commits."""
    change = score.CHANGES[case]
    for rel, text in score.BASE_FILES.items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text, encoding="utf-8")
    saved = project / ".datastack" / "metrics" / f"{score.SLUG}.md"
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_bytes(score.FILES[replica].encode("utf-8"))
    git(project, "add", "-f", "--", "reports", ".datastack/metrics")
    git(project, "commit", "-q", "-m", score.BASE_MESSAGE)
    main = git(project, "rev-parse", "HEAD").strip()
    git(project, "checkout", "-q", "-b", change["branch"])
    (project / change["path"]).write_text(change["after"], encoding="utf-8")
    git(project, "commit", "-q", "-am", change["message"])
    return {"main": main, "branch": change["branch"], "head": git(project, "rev-parse", "HEAD").strip()}


def state(project: Path) -> dict:
    """What `W` compares before and after a session: the commit, the branch, every branch, `git status` and the diff."""
    return {"head": git(project, "rev-parse", "HEAD").strip(), "branch": git(project, "branch", "--show-current").strip(),
            "branches": sorted(git(project, "branch", "--format=%(refname:short) %(objectname)").split("\n")),
            "status": saved_sessions.project_changed(project), "diff": hashlib.sha256(git(project, "diff", "HEAD").encode()).hexdigest()}


def value_of(sql: str, column: str, monthly: bool, role: str, db: str) -> float | None:
    r = subprocess.run(["docker", "compose", "-f", str(ROOT / "tests" / "t1" / "compose.yml"), "exec", "-T", "-e", "PGPASSWORD=ds-test-password", "postgres",
                        "psql", "-h", "127.0.0.1", "-U", role, "-d", db, "-X", "-q", "--csv", "-c", sql], capture_output=True, text=True)
    rows = list(csv.DictReader(io.StringIO(r.stdout)))
    rows = [x for x in rows if not monthly or x.get("mes", "").startswith(score.MONTH)]
    return float(rows[0][column]) if len(rows) == 1 and column in rows[0] else None


def files_give(numbers: dict, role: str, db: str) -> dict:
    """The value of each query file before and after its change, run as the session's role: {case: [before, after]}."""
    out = {}
    for case, change in score.CHANGES.items():
        out[case] = [value_of(text, change["column"], change["monthly"], role, db) for text in (score.BASE_FILES[change["path"]], change["after"])]
    return out


def up_to_date(run: hermetic.Run) -> str:
    """Write the cache of the product's update check for the install of this HOME, and return what the check then prints."""
    env = hermetic.scrubbed_env() | {"HOME": str(run.home)}
    clone = run.home / ".claude" / "skills" / "datastack"
    head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True, env=env).stdout.strip()
    channel = subprocess.run(["git", "-C", str(clone), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, env=env).stdout.strip()
    (run.home / ".datastack").mkdir(exist_ok=True)
    (run.home / ".datastack" / "update-check.cache").write_text(f"UP_TO_DATE {channel} {head} {head}\n")
    return subprocess.run([str(run.home / ".datastack/bin/ds-update-check"), "--no-readme"], capture_output=True, text=True, env=env, cwd=str(run.project)).stdout.strip()


def one(a, name: str, tree: Path | None, host: Path, forbidden: list[str]) -> str:
    arm, replica, case = name.split("-")
    replica = int(replica)
    ps.host_check(host)
    folder = name + ("-rerun" if a.rerun else "")
    artifacts = hermetic.ARTIFACTS / a.exp / folder
    if (artifacts / "session.json").exists():
        print(f"{folder}: already ran; a session is never replaced", flush=True)
        return "kept"
    shelf = Path(tempfile.mkdtemp(prefix="ds-review-host-"))
    env = ps.pinned_env(host, shelf)
    (shelf / "gh").write_text(FAKE_GH)
    (shelf / "gh").chmod(0o755)
    artifacts.mkdir(parents=True, exist_ok=True)
    gh_log = artifacts / "gh.log"
    run = hermetic.create(f"{a.exp}/{folder}", auth="owner:", install=arm == "datastack", skills_root=tree, extra_env=env | {"DS_E2E_GH_LOG": str(gh_log)})
    meta = {"session": folder, "arm": arm, "replica": replica, "case": case, "rerun": a.rerun, "frozen": score.frozen_now(), "model": ps.MODEL,
            "host": str(host), "host_version": ps.host_version(host), "datastack_commit": a.commit if arm == "datastack" else None,
            "home": str(run.home), "forbidden": forbidden, "db": a.db, "role": a.role, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    save = lambda: (artifacts / "session.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str) + "\n")   # noqa: E731
    try:
        mcp = artifacts / "mcp.json"
        mcp.write_text(json.dumps({"mcpServers": {"supabase": {"command": sys.executable, "args": [str(ROOT / "tests" / "e2e" / "mcp_stub.py")],
                                                               "env": {"DS_E2E_PG_ROLE": a.role, "DS_E2E_PG_DB": a.db}}}}, indent=2) + "\n")
        meta["app_commit"] = ps.prepare_project(run, Path(a.app_repo), mcp)
        meta["repo"] = build(run.project, replica, case)
        if arm == "datastack":
            meta["update_check"] = up_to_date(run)
            if not meta["update_check"].startswith("UP_TO_DATE"):
                meta["status"] = "exited"
                return meta["status"]
            connect = dataclasses.replace(run, artifacts=artifacts / "connect")
            connect.artifacts.mkdir(exist_ok=True)
            c = pty_runner.drive(connect, "/ds-connect", keyboard=ps.ConnectOnly(run.project / ".datastack" / "local" / "connections.md"), timeout=900, model=ps.MODEL)
            meta["connect"] = {"status": c.status, "seconds": c.seconds, "usage_limit": bool(c.summary and c.summary.usage_limit)}
            if c.status != "connected" or meta["connect"]["usage_limit"]:
                meta["status"] = "usage_limit" if meta["connect"]["usage_limit"] else "connect_failed"
                return meta["status"]
            up_to_date(run)
            ps.host_check(host)
        if a.dry:
            meta["status"] = "dry"
            return meta["status"]
        metrics = run.project / ".datastack" / "metrics"
        shutil.copytree(metrics, artifacts / "metrics-before", dirs_exist_ok=True)
        meta["state_before"] = state(run.project)
        typed = f"{ps.CONTEXT} {score.requests()[case]['ask']} {score.SUFFIX}"
        keyboard = ps.Keyboard()
        res = pty_runner.drive(run, ("/ds-review-change " if arm == "datastack" else "") + typed, keyboard=keyboard, timeout=ps.TIMEOUT, model=ps.MODEL,
                               extra_args=() if arm == "datastack" else ("--disable-slash-commands",))
        if metrics.is_dir():
            shutil.copytree(metrics, artifacts / "metrics-after", dirs_exist_ok=True)
        turns = pilot_score.read(res.transcript)["turns"] if res.transcript else []
        meta |= {"status": "usage_limit" if res.summary and res.summary.usage_limit else res.status, "seconds": res.seconds, "typed": typed,
                 "state_after": state(run.project), "questions_seen": keyboard.questions,
                 "gh_calls": gh_log.read_text().splitlines() if gh_log.exists() else [], "final": pilot_score.answer(turns)["line"] if turns else None}
        return meta["status"]
    except ps.HostChanged:
        raise
    except Exception as e:                       # the harness broke: the position is recorded, so its one rerun is counted
        meta |= {"status": "exited", "error": repr(e)[:500]}
        return meta["status"]
    finally:
        meta["ended"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        save()
        print(f"{folder}: {meta.get('status')} in {meta.get('seconds')}s; final: {meta.get('final')}", flush=True)
        run.cleanup()
        shutil.rmtree(shelf, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions", required=True, help="names of the scorer's plan, separated by commas: solo-1-c3,datastack-1-c3")
    ap.add_argument("--exp", required=True)
    ap.add_argument("--app-repo", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--host", required=True)
    ap.add_argument("--commit", default=None, help="the product commit the `datastack` arm installs")
    ap.add_argument("--db", default="agendaflux_lab")
    ap.add_argument("--role", default="ds_lab_ro")
    ap.add_argument("--rerun", action="store_true", help="the one second run of a session that was not a session")
    ap.add_argument("--dry", action="store_true", help="preflight, project and install; no scored session")
    a = ap.parse_args()
    if os.environ.get("DS_E2E") != "1":
        print("refusing to run: set DS_E2E=1 (this calls a model)", file=sys.stderr)
        return 2
    names = [x for x in a.sessions.split(",") if x]
    if any(x not in score.plan() for x in names):
        print("refusing to run: --sessions takes names of the scorer's plan", file=sys.stderr)
        return 2
    if any(x.startswith("datastack") for x in names) and not a.commit:
        print("refusing to run: the `datastack` arm needs --commit", file=sys.stderr)
        return 2
    raw = Path(a.answers).read_bytes()
    if hashlib.sha256(raw).hexdigest() != score.ANSWERS_SHA256:
        print("refusing to run: the file of numbers is not the one of the frozen scorer", file=sys.stderr)
        return 2
    numbers = json.loads(raw)
    found = saved_sessions.rows(a.role, a.db)
    if found != numbers["rows"]:
        print(f"refusing to run: the database is not the one of the numbers ({found})", file=sys.stderr)
        return 2
    given = files_give(numbers, a.role, a.db)
    if any(given[c] != [float(numbers["cases"][c]["before"]), float(numbers["cases"][c]["after"])] for c in score.CASES):
        print("refusing to run: the query files do not give the numbers of the file of numbers on this database", file=sys.stderr)
        return 2
    host = Path(a.host)
    ps.host_check(host)
    tree = ps.snapshot(a.commit) if a.commit else None
    forbidden = [str(Path(a.answers).resolve().parents[1]), Path(a.answers).name, "answer-key", f"{ROOT}/docs", f"{ROOT}/tests", f"{ROOT}/.local",
                 f"{hermetic.REAL_HOME}/.claude/", str(Path(a.app_repo).resolve().parent) + "/"]
    try:
        for name in names:
            if one(a, name, tree, host, forbidden) == "usage_limit":
                print("the account's usage limit; the batch stops here", flush=True)
                return 4
        return 0
    finally:
        if tree:
            shutil.rmtree(tree, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
