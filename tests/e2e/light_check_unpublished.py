#!/usr/bin/env python3
"""The light check of 2026-12-08 over a tree that is not published yet: `pilot_sessions.py`, driven as it is, with one
difference. Every argument is the robot's own.

    DS_E2E=1 .venv/bin/python -m tests.e2e.light_check_unpublished --check light --freeze <freeze commit> --commit <product commit> \
        --app-repo <clone of the app> --mcp-json <.mcp.json> --key <key file> --host <pinned claude> --scoreboard --exp <name>

**The difference: the update check reads `UP_TO_DATE` from a cache this wrapper writes** in the session's HOME before
each launch of the host. The product's check compares the install with the public channel, which does not hold the
tree under measure; without the cache the skill would open by asking whether to upgrade. The robot of the review and
the robot of the four fixes do the same. The order, the requests, the keyboard, the scorer and the rule are the frozen ones.
"""
from __future__ import annotations

from tests.e2e import pilot_sessions as ps
from tests.e2e import pty_runner, review_sessions

_drive = pty_runner.drive


def drive(run, *args, **kwargs):
    if (run.home / ".datastack" / "bin" / "ds-update-check").exists():      # the `datastack` arm; the other has no install
        review_sessions.up_to_date(run)
    return _drive(run, *args, **kwargs)


def main() -> int:
    pty_runner.drive = drive
    return ps.main()


if __name__ == "__main__":
    raise SystemExit(main())
