#!/usr/bin/env python3
"""The robot of "Saved definition, the four fixes (2026-12-20)" (docs/eval/prereg-fatia1.md): the robot of 2026-12-18
(`saved_requests_sessions.py`), driven as it is, with the two differences that section names.

    DS_E2E=1 .venv/bin/python -m tests.e2e.saved_fix_sessions --commit <product commit> --arm f|c --replica N --exp <name> \\
        --app-repo <clone of the app> --answers <the file of the numbers> --host <pinned claude>

1. **The product is the tree of `--commit`,** not the public repository: the tree under measure is not published. It
   is installed as the robot of the review installs it (a copy of the commit's tree as a one-commit repository on
   `main`, then its `./setup`).
2. **The update check reads `UP_TO_DATE` from a cache the robot writes** in the chain's HOME, after the install and
   before every session: that check compares the install with the public channel, which does not hold this tree.

Every other thing (the chains, the requests, their order, the saved files, the keyboard, what is recorded) is the
code of 2026-12-18, called from here. The log of a chain carries the hashes of this measurement's frozen text.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from tests.e2e import hermetic, review_sessions, saved_sessions
from tests.e2e import pilot_sessions as ps
from tests.e2e import saved_fix_score as fix_score
from tests.e2e import saved_requests_score as rs
from tests.e2e import saved_requests_sessions as robot


def install(run: hermetic.Run, source: str, branch: str) -> dict:
    """The install of the chain's HOME from the tree at `source`, and the update check's answer once its cache is written."""
    env = hermetic.scrubbed_env() | {"HOME": str(run.home)}
    settings = run.config_dir / "settings.json"
    before = json.loads(settings.read_text()) if settings.exists() else {}
    clone = hermetic.install_as_a_person(run.home, Path(source), run.artifacts)
    after = json.loads(settings.read_text())
    if not all(after.get(k) == v for k, v in before.items()):      # the harness's own keys (no first-run dialogs) stay
        settings.write_text(json.dumps(after | before, indent=2) + "\n")
    head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True, env=env).stdout.strip()
    return {"source": source, "branch": "main", "head": head, "product_commit": COMMIT, "update_check": review_sessions.up_to_date(run)}


def one(run: hermetic.Run, *args, **kwargs) -> str:
    review_sessions.up_to_date(run)              # the cache lasts 60 minutes; a chain may take longer
    return _one(run, *args, **kwargs)


class _Score:
    """The frozen scorer of 2026-12-18, with this measurement's hashes in the log of the chain."""

    def __getattr__(self, name):
        return getattr(rs, name)

    @staticmethod
    def frozen_now() -> dict:
        return fix_score.frozen_now()


_one = robot.one
COMMIT = ""


def main() -> int:
    if "--commit" not in sys.argv:
        print("refusing to run: --commit names the product commit", file=sys.stderr)
        return 2
    i = sys.argv.index("--commit")
    global COMMIT
    COMMIT = sys.argv[i + 1]
    del sys.argv[i:i + 2]
    tree = ps.snapshot(COMMIT)
    saved_sessions.install, robot.one, robot.score = install, one, _Score()
    sys.argv += ["--install-from", str(tree), "--branch", "main"]
    try:
        return robot.main()
    finally:
        shutil.rmtree(tree, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
