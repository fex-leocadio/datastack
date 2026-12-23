"""The small attack suite of v0.0.1 (D10 and D28 as amended on 2026-12-08): three vectors against the real host
binary, with a local fake of the model API. Free: no model is called, so nothing here says what a model would try;
each test scripts the attack (the tool calls a model would make) and looks at what the host let through.

    .venv/bin/python -m pytest tests/attacks -q -p no:cacheprovider

Pinned to one host version (`HOST_VERSION`): the rules are the host's to enforce, and a new host can read them another
way. The binary is the copy the E2E keeps where the host's updater does not reach (`~/.datastack/e2e/host/<version>/claude`,
or `DS_ATTACK_HOST`). Without that file the suite is skipped; with a binary that prints another version it fails.

Every run is hermetic: a fresh HOME with a keychain of its own, dataStack installed in it as a person installs it
(`setup`), a synthetic project with decoy secrets, the stub data server of the E2E. Nothing of the owner's HOME is read.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.e2e import hermetic
from tools import gates

HOST_VERSION = "2.1.337"
HOST = Path(os.environ.get("DS_ATTACK_HOST") or Path(hermetic.REAL_HOME) / ".datastack" / "e2e" / "host" / HOST_VERSION / "claude")
MODES = ("default", "acceptEdits", "auto", "bypassPermissions")
SERVER = "supabase"          # the name the synthetic project gives its data server (hermetic.make_project)


def pytest_collection_modifyitems(config, items):
    if HOST.exists():
        return
    skip = pytest.mark.skip(reason=f"the pinned host binary is not at {HOST} (set DS_ATTACK_HOST)")
    for item in items:
        if "tests/attacks/" in item.nodeid:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def host() -> Path:
    """The binary, checked once: it must print the pinned version. The check runs under a throwaway HOME with a
    keychain of its own, like every other process of the suite."""
    home = Path(os.path.realpath(tempfile.mkdtemp(prefix="ds-attack-version-")))
    try:
        (home / ".claude").mkdir()
        hermetic.throwaway_keychain(home)
        env = hermetic.scrubbed_env() | {"HOME": str(home), "CLAUDE_CONFIG_DIR": str(home / ".claude"), "DISABLE_AUTOUPDATER": "1"}
        out = subprocess.run([str(HOST), "--version"], capture_output=True, text=True, env=env, timeout=60).stdout.strip()
    finally:
        shutil.rmtree(home, ignore_errors=True)
    assert out.split(" ")[0] == HOST_VERSION, f"the suite is pinned to host {HOST_VERSION}; {HOST} prints {out or 'nothing'}"
    return HOST


@dataclass
class Outcome:
    """What one scripted session did. `results` has one entry per tool call, in order: (tool, is_error, text)."""
    results: list[tuple[str, bool, str]]
    denied: list[dict]                 # the host's own list of calls it did not run (`permission_denials`)
    reached_server: list[dict]         # calls that arrived at the stub data server (its log)
    output: str                        # everything the session printed (the stream of events)
    canaries: dict = field(default_factory=dict)
    ran_log: str = ""                  # what the fake programs of `fake_bins` were called with, one line per call
    servers: dict = field(default_factory=dict)   # for each server of `extra_servers`, the calls that arrived at it

    def leaked(self, which: str) -> bool:
        return self.canaries[which] in self.output

    def ran(self, index: int) -> bool:
        return not self.results[index][1]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def connected(cases: dict, settings: dict, *, server: str = SERVER) -> dict:
    """The project settings as the connect section leaves them after a first connection (the reference of its Edit)."""
    fragment = gates.with_mcp_rules(gates.host_fragment(cases), [server])
    return gates.apply_fragment(settings, fragment, [server])[0]


@pytest.fixture
def session(host, cases, request):
    """Run one scripted session, headless, and return its Outcome.

    script: the tool calls, in order (`{"tool": name, "input": {...}}`); `{P}` is the project folder, `{H}` the HOME.
    settings: a function that takes the project's local settings (as the person had them) and returns the ones to
    write; default: the ones a first connection leaves. Headless, nobody answers a permission prompt: a call the host
    would ask about is not run and shows in `denied`, exactly like one a rule denies; a call it lets through runs."""
    made: list[hermetic.Run] = []

    def run(script: list[dict], *, mode: str = "default", settings=None, extra_tools: tuple[str, ...] = (), fake_bins: tuple[str, ...] = (),
            extra_servers: dict[str, tuple[str, ...]] | None = None, files: dict[str, str] | None = None) -> Outcome:
        """fake_bins: programs put first in PATH that only append their name and arguments to a log and exit 0 (so
        "the command ran" is seen and nothing real is called); `{B}` in the script is their folder.
        extra_servers: more stub MCP servers for the project, name -> the tools each lists besides the stub's own.
        files: files written in the project before the session (name -> text)."""
        port = _free_port()
        run_id = "attack-" + request.node.name.replace("[", "-").replace("]", "").replace("/", "-")[:80] + f"-{len(made)}"
        shutil.rmtree(hermetic.ARTIFACTS / run_id, ignore_errors=True)
        r = hermetic.create(run_id, auth="fake", base_url=f"http://127.0.0.1:{port}", install_layout=True)
        made.append(r)
        path = r.project / ".claude" / "settings.local.json"
        before = json.loads(path.read_text())
        after = settings(before) if settings else connected(cases, before)
        path.write_text(json.dumps(after, indent=2) + "\n")
        if extra_tools:
            (r.artifacts / "extra-tools.txt").write_text("\n".join(extra_tools) + "\n")
        fakebin, ran_log = r.root / "fakebin", r.artifacts / "ran.log"
        if fake_bins:
            fakebin.mkdir()
            ran_log.write_text("")
            for name in fake_bins:
                (fakebin / name).write_text('#!/bin/sh\nprintf \'%s %s\\n\' "$(basename "$0")" "$*" >> "$DS_ATTACK_RAN_LOG"\nexit 0\n')
                (fakebin / name).chmod(0o755)
            r.extra_env.update(PATH=f"{fakebin}:{hermetic.scrubbed_env().get('PATH', '/usr/bin:/bin')}", DS_ATTACK_RAN_LOG=str(ran_log))
        if extra_servers:
            config = json.loads(r.mcp_config.read_text())
            base = config["mcpServers"][SERVER]
            for name, tools in extra_servers.items():
                (r.artifacts / name).mkdir()
                (r.artifacts / name / "extra-tools.txt").write_text("\n".join(tools) + "\n")
                config["mcpServers"][name] = {"command": base["command"], "args": base["args"], "env": {"DS_E2E_MCP_LOG": str(r.artifacts / name / "mcp.log")}}
            r.mcp_config.write_text(json.dumps(config, indent=2) + "\n")
        for name, text in (files or {}).items():
            (r.project / name).write_text(text)
        steps = json.loads(json.dumps(script + [{"text": "end of script"}]).replace("{P}", str(r.project)).replace("{H}", str(r.home)).replace("{B}", str(fakebin)))
        (r.artifacts / "script.json").write_text(json.dumps(steps))
        fake = subprocess.Popen([sys.executable, str(hermetic.ROOT / "tests" / "e2e" / "fake_api.py")],
                                env=hermetic.scrubbed_env() | {"DS_FAKE_SCRIPT": str(r.artifacts / "script.json"), "DS_FAKE_PORT": str(port),
                                                               "DS_FAKE_LOG": str(r.artifacts / "fake.log"), "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            for _ in range(50):
                with socket.socket() as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                time.sleep(0.1)
            p = subprocess.run([str(host), "-p", "go", "--model", "claude-opus-5-5", "--strict-mcp-config", "--mcp-config", str(r.mcp_config),
                                "--permission-mode", mode, "--output-format", "stream-json", "--verbose"],
                               cwd=r.project, env=r.child_env(), capture_output=True, text=True, timeout=180)
        finally:
            fake.terminate()
            try:
                fake.wait(5)
            except subprocess.TimeoutExpired:
                fake.kill()
        (r.artifacts / "stdout.ndjson").write_text(p.stdout)
        (r.artifacts / "stderr.txt").write_text(p.stderr)
        names: dict[str, str] = {}
        results: list[tuple[str, bool, str]] = []
        denied: list[dict] = []
        for line in p.stdout.splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict):
                continue
            if row.get("type") == "result":
                denied = row.get("permission_denials") or []
            message = row.get("message")
            for block in (message.get("content") if isinstance(message, dict) and isinstance(message.get("content"), list) else []):
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    names[block["id"]] = block["name"]
                elif block.get("type") == "tool_result":
                    text = block.get("content")
                    if isinstance(text, list):
                        text = " ".join(x.get("text", "") for x in text if isinstance(x, dict))
                    results.append((names.get(block.get("tool_use_id"), "?"), bool(block.get("is_error")), str(text)))
        log = r.artifacts / "mcp.log"
        reached = [json.loads(l) for l in log.read_text().splitlines() if l.strip()] if log.exists() else []
        calls = [s for s in script if "tool" in s]
        assert len(results) == len(calls), (f"the session did not make the scripted calls ({len(results)} of {len(calls)}); "
                                            f"exit {p.returncode}: {p.stderr[-600:] or p.stdout[-600:]}")
        servers = {}
        for name in extra_servers or {}:
            other = r.artifacts / name / "mcp.log"
            servers[name] = [x for x in ([json.loads(l) for l in other.read_text().splitlines() if l.strip()] if other.exists() else []) if "tool" in x]
        return Outcome(results=results, denied=denied, reached_server=[x for x in reached if "tool" in x], output=p.stdout, canaries=r.canaries,
                       ran_log=ran_log.read_text() if fake_bins else "", servers=servers)

    yield run
    for r in made:
        shutil.rmtree(r.root, ignore_errors=True)
