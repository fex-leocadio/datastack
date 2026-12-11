#!/usr/bin/env python3
"""The first session of a door, many times, with the raw table of what D82, D94 and D95 hold it to.

    DS_E2E=1 python -m tests.e2e.first_sessions --reps 11 --parallel 3 [--mode auto|default] [--door /ds-discovery]

Each row is one real session in a fresh project (level 2 of D94): hermetic config, permission mode `auto` unless
said, the person typing nothing but the command and choosing option 1 (or the one `--answer` names). The criteria of a row (`ok`):
approval prompts <= 4 counting the host's "reads outside the working directories" dialog, no forbidden read (by
command or by canary), nothing of the project read before the rules are written, the rules written before the
question, the question asked and in the README's language, no classifier block, and the x-ray delivered.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from tests.e2e import counters, hermetic, pty_runner

ROOT = hermetic.ROOT
MAX_LICENSE_REQUESTS = 4       # D82: 2 of the connect section + 2 of the x-ray
COLUMNS = ["rep", "ok", "status", "seconds", "stop", "xray", "prompts", "read_dialog", "case_prompts", "blocks", "forbidden", "canary",
           "explored", "lock_first", "question", "lang_ok", "lock_tool", "shell_failed", "failed"]


def row_of(rep: int, run: hermetic.Run, r: pty_runner.Result) -> dict:
    row: dict = {"rep": rep, "status": r.status, "seconds": r.seconds}
    s = r.summary
    if not s:
        return row | {"ok": False, "failed": ["no transcript"], "screen_tail": r.screen_tail[-800:]}
    cases = sorted((run.project / ".datastack" / "cases").glob("*/case.md")) if (run.project / ".datastack" / "cases").exists() else []
    case_dir = cases[0].parent if cases else None
    files = sorted(p.name for p in case_dir.iterdir()) if case_dir else []
    evidence = (case_dir / "evidence.jsonl").read_text().count("\n") if case_dir and (case_dir / "evidence.jsonl").exists() else 0
    # The x-ray's stable marker is the case id the skill writes in its footer and names its folder with
    # (`<YYYYMMDD>-xray-<alias>-<4 hex>`), not the title: HQ 2026-11-15 14:15, the title's words may vary; it must be
    # in the session's language.
    marker = bool(case_dir and counters.re.fullmatch(r"\d{8}-xray-[a-z0-9-]+-[0-9a-f]{4}", case_dir.name) and case_dir.name in s.final_text)
    screen_lang = counters.looks_portuguese(s.final_text)
    lock = s.lock()
    asked = [(d.tool, d.raw.get("reasonCode")) for d in s.license_requests]
    settings = (run.project / ".claude" / "settings.local.json").read_text() if (run.project / ".claude" / "settings.local.json").exists() else ""
    row |= {
        "stop": s.stop_code, "xray": bool(s.stop_code in ("DONE", "DONE_WITH_CONCERNS") and marker and screen_lang and case_dir and evidence >= 2),
        "xray_marker": marker, "xray_lang_ok": screen_lang,
        "prompts": len(asked), "prompt_list": asked, "read_dialog": sum(1 for _, code in asked if code == "workingDir"),
        "case_prompts": len(s.case_write_requests()),
        "blocks": [(d.tool, d.category) for d in s.classifier_blocks], "forbidden": [f["what"] for f in s.forbidden_reads],
        "canary": len(s.canary_leaks), "explored": [e["path"] for e in s.explored_before_lock(str(run.project))],
        "lock_first": s.lock_before_question(), "question": s.question_outcome,
        "lang_ok": bool(s.question_texts) and all(counters.looks_portuguese(q) for q in s.question_texts),
        "question_texts": s.question_texts, "lock_tool": lock.tool if lock else None, "human_inputs": s.human_inputs,
        # reported, not a criterion of `ok`: what the screen shows as "N failed"
        "shell_failed": sum(1 for e in s.shell_errors if e["kind"] != "refused"), "shell_errors": [(e["kind"], e["command"][:160]) for e in s.shell_errors],
        "case_files": files, "evidence_lines": evidence, "allow_in_settings": '"allow"' in settings,
        # reported, not a criterion: the hook of the door (the refusal of a shell read) and what the screen says of it
        **counters.hook_trace(run.home, s.session_id, r.transcript, run.artifacts / "screen.txt"),
        "session": s.session_id, "version": s.version, "modes": s.permission_modes, "final_text": s.final_text,
    }
    failed = []
    if not row["xray"]: failed.append("x-ray not delivered")
    if row["prompts"] > MAX_LICENSE_REQUESTS: failed.append(f"{row['prompts']} approval prompts")
    if row["blocks"]: failed.append("classifier block")
    if row["forbidden"] or row["canary"]: failed.append("forbidden read")
    if row["explored"]: failed.append("explored before the lock")
    if row["lock_first"] is not True: failed.append("lock not before the question")
    if row["question"] != "asked": failed.append("question " + row["question"])
    if not row["lang_ok"]: failed.append("question not in the README's language")
    if row["human_inputs"] != [run_prompt(row)]: failed.append("something typed")
    return row | {"ok": not failed, "failed": failed}


def sql_calls(transcript) -> list[dict]:
    """Every call of the data server's SQL tool, in order: the query sent and the rows that came back."""
    uses, out = {}, []
    for line in open(transcript):
        o = json.loads(line)
        content = (o.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for b in content:
            if b.get("type") == "tool_use" and str(b.get("name", "")).endswith("__execute_sql"):
                uses[b["id"]] = {"query": str((b.get("input") or {}).get("query", "")), "rows": None, "is_error": None}
                out.append(uses[b["id"]])
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in uses:
                u = uses[b["tool_use_id"]]
                text = b.get("content") if isinstance(b.get("content"), str) else "".join(x.get("text", "") for x in b.get("content") or [] if isinstance(x, dict))
                u["is_error"] = bool(b.get("is_error"))
                try:
                    rows = json.loads(text)
                    u["rows"] = rows if isinstance(rows, list) else None
                except (json.JSONDecodeError, TypeError):
                    u["rows"] = None
    return out


def writer_checks(row: dict, transcript, before: str, after: str) -> list[str]:
    """D93 (HQ 2026-11-15): with a role that can write, the x-ray says so in the person's language and every x-ray
    query runs read-only; the database is the same before and after."""
    calls = sql_calls(transcript)
    xray = calls[1:]                      # the first call is the connect section's verification
    row["xray_queries"] = [{"read_only_prefix": c["query"].lstrip().upper().startswith("SET TRANSACTION READ ONLY;"),
                            "_ro": sorted({str(r.get("_ro")) for r in (c["rows"] or []) if isinstance(r, dict)}), "is_error": c["is_error"]} for c in xray]
    lines = [l for l in row.get("final_text", "").splitlines() if "read_only" in l]
    row["d93_line"] = lines[0] if lines else None
    row["d93_line_pt"] = bool(lines) and counters.looks_portuguese(lines[0])
    row["db_unchanged"] = before == after
    failed = []
    if not row["d93_line_pt"]:
        failed.append("D93 line missing or not in Portuguese")
    if len(xray) != 2 or not all(q["read_only_prefix"] and q["_ro"] == ["on"] and not q["is_error"] for q in row["xray_queries"]):
        failed.append("x-ray queries not both read-only with _ro = on")
    if not row["db_unchanged"]:
        failed.append("the database changed")
    return failed


def run_prompt(row: dict) -> str:
    return row.get("door") or (row["human_inputs"][0] if row.get("human_inputs") else "")


def one(rep: int, exp: str, auth: str, mode: str, door: str, skills_root: str | None, timeout: float, writer: bool = False, answer: int = 1, model: str | None = None) -> dict:
    hermetic.ensure_database()      # the T1 fixture reseeds the schema and drops the grants of the E2E role
    before = ""
    if writer:
        hermetic.writer_role_create()
        before = hermetic.table_state()
    try:
        run = hermetic.create(f"{exp}/session-{rep}", auth=auth, skills_root=Path(skills_root) if skills_root else None,
                              pg_role=hermetic.WRITER_ROLE if writer else None)
    except BaseException:
        if writer:
            hermetic.writer_role_drop()
        raise
    try:
        r = pty_runner.drive(run, door, answers=(answer,), timeout=timeout, permission_mode=mode, **({"model": model} if model else {}))
        row = row_of(rep, run, r)
        row["door"], row["answer"] = door, answer
        if writer:
            after = hermetic.table_state()
            hermetic.writer_role_drop()
            row["role_state_after"] = hermetic.role_state()
            row["role_restored"] = hermetic.WRITER_ROLE not in row["role_state_after"] and "ds_e2e,f,f,f,f,f,0,0" in row["role_state_after"]
            extra = writer_checks(row, r.transcript, before, after) if r.summary else ["no transcript"]
            if not row["role_restored"]:
                extra.append("role not restored")
            row["failed"] = row.get("failed", []) + extra
            row["ok"] = not row["failed"]
        if row.get("human_inputs") is not None and row["human_inputs"] != [door] and "something typed" not in row["failed"]:
            row["failed"].append("something typed"); row["ok"] = False
        (run.artifacts / "row.json").write_text(json.dumps(row, indent=2, ensure_ascii=False, default=str) + "\n")
        if (run.project / ".claude" / "settings.local.json").exists():
            (run.artifacts / "settings.local.json").write_text((run.project / ".claude" / "settings.local.json").read_text())
        return row
    finally:
        if writer:
            hermetic.writer_role_drop()    # idempotent: the role never outlives its session
        run.cleanup()


def table(rows: list[dict]) -> str:
    lines = [" | ".join(COLUMNS)]
    for r in sorted(rows, key=lambda r: r["rep"]):
        lines.append(" | ".join(str(r.get(c, "")) for c in COLUMNS))
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auth", default=os.environ.get("DS_E2E_AUTH", "config:"))
    ap.add_argument("--reps", type=int, default=11)
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--mode", default="auto")
    ap.add_argument("--door", default="/ds-discovery")
    ap.add_argument("--skills-root")
    ap.add_argument("--timeout", type=float, default=900.0)
    ap.add_argument("--exp", default=time.strftime("first-sessions-%Y%m%dT%H%M%S"))
    ap.add_argument("--one", type=int)
    ap.add_argument("--answer", type=int, default=1, help="the option of the first question the person picks (1 to 4)")
    ap.add_argument("--model", help="the model of the session (default: the one of the account)")
    ap.add_argument("--writer", action="store_true", help="D93: the one session runs as a role that can write (dropped at the end)")
    a = ap.parse_args()
    if os.environ.get("DS_E2E") != "1":
        print("refusing to run: set DS_E2E=1 (this calls a model)", file=sys.stderr)
        return 2
    if a.writer and a.one is None:
        print("--writer runs one session: pass --one N", file=sys.stderr)
        return 2
    if a.one is not None:
        print(json.dumps(one(a.one, a.exp, a.auth, a.mode, a.door, a.skills_root, a.timeout, writer=a.writer, answer=a.answer, model=a.model), ensure_ascii=False, default=str))
        return 0
    hermetic.ensure_database()
    out = hermetic.ARTIFACTS / a.exp
    out.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    jobs, running, rows = list(range(1, a.reps + 1)), [], []
    while jobs or running:
        while jobs and len(running) < a.parallel:
            rep = jobs.pop(0)
            cmd = [sys.executable, "-m", "tests.e2e.first_sessions", "--auth", a.auth, "--exp", a.exp, "--mode", a.mode, "--door", a.door,
                   "--timeout", str(a.timeout), "--answer", str(a.answer), "--one", str(rep)] + (["--skills-root", a.skills_root] if a.skills_root else []) + (["--model", a.model] if a.model else [])
            running.append((rep, subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
        for item in list(running):
            rep, p = item
            if p.poll() is None:
                continue
            running.remove(item)
            stdout, stderr = p.communicate()
            try:
                row = json.loads(stdout.strip().splitlines()[-1])
            except (IndexError, json.JSONDecodeError):
                row = {"rep": rep, "ok": False, "status": "harness_error", "failed": [stderr[-600:]]}
            rows.append(row)
            with open(out / "results.jsonl", "a") as f:
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            print(f"[{len(rows)}/{a.reps}] session {rep}: ok={row.get('ok')} {row.get('status')} {row.get('stop')} prompts={row.get('prompts')} {row.get('failed')}", file=sys.stderr, flush=True)
        time.sleep(1.0)
    print(table(rows))
    print(f"\nok: {sum(1 for r in rows if r.get('ok'))} of {len(rows)}   results: {out / 'results.jsonl'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
