"""T1: concurrent append to evidence.jsonl with cat >> and a quoted heredoc (D22, D38)."""
import json
import subprocess
from pathlib import Path

import pytest

from tools import caselib

pytestmark = pytest.mark.t1

# The appender is what a skill does: one entry, one line, one quoted heredoc, cat >>.
APPENDER = r'''
set -eu
f="$1"; proc="$2"; n="$3"
i=0
while [ "$i" -lt "$n" ]; do
  cat >> "$f" <<'JSONLINE'
{"schema":"datastack.evidence/1","id":"E-20261109T160000-__P__","case":"c","skill":"ds-investigate","kind":"metadata","executed_at":"2026-11-09T16:00:00-03:00","state":"observed","question":"$HOME $(id) `id` __PAD__"}
JSONLINE
  i=$((i + 1))
done
'''


def _run_appenders(path: Path, procs: int, n: int, size: int):
    running = []
    for p in range(procs):
        body = APPENDER.replace("__P__", f"{p:04x}").replace("__PAD__", "x" * size)
        running.append(subprocess.Popen(["bash", "-c", body, "bash", str(path), str(p), str(n)]))
    for proc in running:
        assert proc.wait(timeout=300) == 0


def test_4_processes_x_300_entries_of_8kb_leave_no_torn_line(tmp_path):
    f = tmp_path / "evidence.jsonl"
    f.touch()
    pad = 8192 - 220  # the entry stays at or under 8 KB including the newline
    _run_appenders(f, procs=4, n=300, size=pad)
    lines = f.read_bytes().split(b"\n")
    assert lines[-1] == b"" and len(lines) - 1 == 1200
    bad = []
    for i, ln in enumerate(lines[:-1], 1):
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            bad.append(i)
            continue
        assert len(ln) + 1 <= 8192, f"line {i} is {len(ln) + 1} bytes"
        assert obj["question"].startswith("$HOME $(id) `id` "), "quoted heredoc: no expansion of $VAR, $(cmd) or backticks (F27)"
    assert bad == [], f"torn or interleaved lines: {bad[:10]}"
    problems = caselib.validate_evidence_file(f)
    assert problems == [], problems[:5]


def test_control_the_validator_detects_a_torn_line(tmp_path):
    """D38 control: a deliberately torn line is caught, so a clean pass above means something."""
    f = tmp_path / "evidence.jsonl"
    good = '{"schema":"datastack.evidence/1","id":"E-20261109T160000-0001","case":"c","skill":"ds-investigate","kind":"metadata","executed_at":"2026-11-09T16:00:00-03:00","state":"observed"}'
    torn = good[:60] + good  # the tail of one entry glued to the head of the next
    f.write_text(good + "\n" + torn + "\n" + good[:-20])  # last line without newline
    problems = caselib.validate_evidence_file(f)
    assert any("line 2" in p and "not JSON" in p for p in problems), problems
    assert any("line 3" in p and "torn" in p for p in problems), problems


def test_an_entry_above_8kb_is_rejected_by_the_validator(tmp_path):
    f = tmp_path / "evidence.jsonl"
    _run_appenders(f, procs=1, n=1, size=9000)
    problems = caselib.validate_evidence_file(f)
    assert any("8192" in p for p in problems), problems
