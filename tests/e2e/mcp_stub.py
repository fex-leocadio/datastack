#!/usr/bin/env python3
"""The only MCP server of an E2E run: a stdio server named `supabase` by the run's MCP config.

It shows the tool names the real server showed in execution B (read_only + project_ref) and answers
`execute_sql` from the T1 Postgres (synthetic data, tests/t1/compose.yml). Every other tool returns
an empty synthetic result. Standard library only; it runs with whatever python3 launched it.

Not the vendor's server: values come back as CSV text turned into JSON strings (no types), and the
real endpoint is closed. What a run proves about the vendor's API is nothing; what it proves is how
the skill and the host behave around a data server.
"""
from __future__ import annotations

import csv
import io
import json
import os
import pwd
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "tests" / "t1" / "compose.yml"
ROLE = os.environ.get("DS_E2E_PG_ROLE", "ds_e2e")
PASSWORD = "ds-test-password"   # synthetic, the same literal as tests/t1/compose.yml
DB = os.environ.get("DS_E2E_PG_DB", "ds")
SQL_TIMEOUT = float(os.environ.get("DS_E2E_SQL_TIMEOUT", "90"))   # seconds; a run sets it above the role's statement_timeout
LOG = os.environ.get("DS_E2E_MCP_LOG")

READ_TOOLS = ["list_tables", "list_extensions", "list_migrations", "get_advisors", "search_docs", "get_project_url"]


def log(event: dict) -> None:
    if LOG:
        with open(LOG, "a") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")


def extra_tools() -> list[str]:
    """Tools the server "gained" since the last session: names in `extra-tools.txt` beside this run's log, written by
    the harness between two sessions of one project (founder's session of 2026-12-01: `get_issues` appeared after the
    connection was registered). Plain names only."""
    path = Path(LOG).with_name("extra-tools.txt") if LOG else None
    if not path or not path.exists():
        return []
    return [n for n in path.read_text().split() if n.replace("_", "").isalnum()]


def tools() -> list[dict]:
    out = [{"name": "execute_sql", "description": "Executes raw SQL in the Postgres database.",
            "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "description": "The SQL query to execute"}}, "required": ["query"]}}]
    for name in READ_TOOLS:
        out.append({"name": name, "description": f"{name.replace('_', ' ').capitalize()} (read only).",
                    "inputSchema": {"type": "object", "properties": {}}})
    for name in extra_tools():      # says nothing about what it does: the skill must not learn it from the description
        out.append({"name": name, "description": f"{name.replace('_', ' ').capitalize()}.", "inputSchema": {"type": "object", "properties": {}}})
    if os.environ.get("DS_E2E_READ_ONLY_HINT"):
        # A vendor's server in its read-only mode marks its tools so; the host then runs calls of one message side by
        # side and asks about all of them at once ("Tool use … 2 of 2"). Only for the run that sets the variable.
        for tool in out:
            tool["annotations"] = {"readOnlyHint": True}
    return out


def execute_sql(query: str) -> tuple[str, bool]:
    cmd = ["docker", "compose", "-f", str(COMPOSE), "exec", "-T", "-e", f"PGPASSWORD={PASSWORD}", "postgres",
           "psql", "-h", "127.0.0.1", "-p", "5432", "-U", ROLE, "-d", DB, "-X", "-q", "-v", "ON_ERROR_STOP=1", "--csv", "-c", query]
    try:
        # The session's HOME is the hermetic one; the docker CLI finds its context in the real one.
        env = dict(os.environ, HOME=pwd.getpwuid(os.getuid()).pw_dir)
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=SQL_TIMEOUT, env=env)
    except subprocess.TimeoutExpired:
        return json.dumps({"error": {"message": f"canceling statement due to timeout (stub, {SQL_TIMEOUT:g}s)"}}), True
    if r.returncode != 0:
        return json.dumps({"error": {"message": r.stderr.strip()[-2000:]}}), True
    rows = list(csv.DictReader(io.StringIO(r.stdout))) if r.stdout.strip() else []
    return json.dumps(rows, ensure_ascii=False), False


def handle(msg: dict) -> dict | None:
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        version = (msg.get("params") or {}).get("protocolVersion", "2024-11-05")
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": version, "capabilities": {"tools": {}},
                                                       "serverInfo": {"name": "datastack-e2e-stub", "version": "0"}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": tools()}}
    if method == "tools/call":
        params = msg.get("params") or {}
        name, args = params.get("name"), params.get("arguments") or {}
        if name == "execute_sql":
            text, is_error = execute_sql(str(args.get("query", "")))
            log({"tool": name, "query": str(args.get("query", "")), "is_error": is_error, "bytes": len(text)})
        else:
            text, is_error = "[]", False
            log({"tool": name})
        return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": text}], "isError": is_error}}
    if mid is None:          # a notification: no answer
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        answer = handle(msg)
        if answer is not None:
            sys.stdout.write(json.dumps(answer, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
