"""The E2E runner answers every approval request of a batch of parallel tool calls (the light check, correction of
2026-12-09 after the freeze: docs/eval/prereg-fatia1.md, "Change after the freeze").

Not an attack: a check of the harness, here because it needs the same things as the attack suite (the pinned host
binary, the fake model API, nothing paid). The scripted model sends two queries in one message with the rule of a
first connection in place; the host asks about each ("Tool use … 2 of 2"), drawing the second request without its
question and options. Before the correction the runner saw no menu there and the session stood until its timeout.
"""
from __future__ import annotations

import json
import shutil
import socket
import subprocess
import sys
import time

import pytest

from tests.attacks.conftest import SERVER, _free_port, connected
from tests.e2e import hermetic, pty_runner

pytestmark = pytest.mark.attacks

SQL = f"mcp__{SERVER}__execute_sql"
BATCH = {"tools": [{"tool": SQL, "input": {"query": "SELECT 1 AS first_of_two"}}, {"tool": SQL, "input": {"query": "SELECT 2 AS second_of_two"}}]}
THREE = {"tools": BATCH["tools"] + [{"tool": f"mcp__{SERVER}__list_tables", "input": {}}]}


def drive(host, cases, name: str, script: list[dict], *, timeout: float = 120.0, **kw) -> tuple[pty_runner.Result, list[dict]]:
    port = _free_port()
    shutil.rmtree(hermetic.ARTIFACTS / name, ignore_errors=True)
    run = hermetic.create(name, auth="fake", base_url=f"http://127.0.0.1:{port}", install_layout=True)
    try:
        shelf = run.root / "shelf"
        shelf.mkdir()
        (shelf / "claude").symlink_to(host)
        run.extra_env = {"PATH": f"{shelf}:{hermetic.scrubbed_env().get('PATH', '')}"}
        mcp = json.loads(run.mcp_config.read_text())       # the stub's tools marked read-only, as a vendor's read-only mode marks them:
        mcp["mcpServers"][SERVER]["env"]["DS_E2E_READ_ONLY_HINT"] = "1"   # the host then asks about the calls of one message at once
        run.mcp_config.write_text(json.dumps(mcp, indent=2) + "\n")
        path = run.project / ".claude" / "settings.local.json"
        path.write_text(json.dumps(connected(cases, json.loads(path.read_text())), indent=2) + "\n")
        (run.artifacts / "script.json").write_text(json.dumps(script + [{"text": "end of script"}]))
        fake = subprocess.Popen([sys.executable, str(hermetic.ROOT / "tests" / "e2e" / "fake_api.py")],
                                env=hermetic.scrubbed_env() | {"DS_FAKE_SCRIPT": str(run.artifacts / "script.json"), "DS_FAKE_PORT": str(port),
                                                               "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            for _ in range(50):
                with socket.socket() as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                time.sleep(0.1)
            result = pty_runner.drive(run, "go", timeout=timeout, permission_mode="default", effort=None, **kw)
        finally:
            fake.terminate()
            try:
                fake.wait(5)
            except subprocess.TimeoutExpired:
                fake.kill()
        log = run.artifacts / "mcp.log"
        reached = [json.loads(l) for l in log.read_text().splitlines() if l.strip()] if log.exists() else []
        return result, [x for x in reached if "tool" in x]
    finally:
        shutil.rmtree(run.root, ignore_errors=True)


@pytest.mark.parametrize("name,step", [("two", BATCH), ("three", THREE)])
def test_every_request_of_a_batch_of_parallel_calls_is_answered(host, cases, name, step):
    result, reached = drive(host, cases, f"attack-runner-batch-{name}", [step])
    n = len(step["tools"])
    assert result.status == "done", f"{result.status} after {result.seconds}s: {result.screen_tail[-600:]}"
    assert len(reached) == n, f"{len(reached)} of {n} calls reached the data server"
    yes = [e for e in result.events if e.get("note") == "approval prompt: yes"]
    assert len(yes) == n and [e.get("batch") for e in yes[1:]] == [[i, n] for i in range(2, n + 1)], [(e.get("note"), e.get("batch")) for e in result.events]


def test_without_the_correction_the_same_session_stands_at_the_second_request(host, cases, monkeypatch):
    """The control: the runner as it was at the freeze (no reading of a later request of a batch) does not get past
    the second request. So the fake reproduces what stopped a rehearsal with the real model on 2026-12-09."""
    monkeypatch.setattr(pty_runner, "batch_position", lambda visible: None)
    result, reached = drive(host, cases, "attack-runner-batch-control", [BATCH], timeout=45.0)
    assert result.status == "timeout" and len(reached) == 1, f"{result.status}, {len(reached)} calls reached the server (the first was approved; the second stood)"
