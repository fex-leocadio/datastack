"""T0: the case record contract (D18, D22, D38) over fixtures, good and bad."""
import pytest

from tools import caselib

pytestmark = pytest.mark.t0

CASE = "tests/fixtures/case/good/.datastack/cases/20261109-mrr-drop-a1b2"


def test_good_case_validates(root, cases):
    report = caselib.validate_case_dir(root / CASE, cases["case_layout"]["gitignore_lines"])
    assert all(v == [] for v in report.values()), report


def test_evidence_with_a_sample_row_is_rejected(fixtures):
    line = (fixtures / "case/bad/evidence-sample-row.jsonl").read_text(encoding="utf-8").strip()
    problems = caselib.validate_evidence_line(line)
    assert any("raw rows" in p or "aggregates only" in p for p in problems), problems


def test_unknown_major_is_blocked(fixtures):
    line = (fixtures / "case/bad/evidence-unknown-major.jsonl").read_text(encoding="utf-8").strip()
    problems = caselib.validate_evidence_line(line)
    assert problems and problems[0].startswith("BLOCKED"), problems
    with pytest.raises(caselib.CaseError, match="BLOCKED"):
        caselib.check_schema_version("datastack.case/2")
    with pytest.raises(caselib.CaseError, match="BLOCKED"):
        caselib.check_schema_version("gstack.case/1")


def test_entry_above_8kb_is_rejected():
    line = '{"schema":"datastack.evidence/1","id":"E-20261109T150000-cccc","case":"x","skill":"ds-investigate","kind":"metadata","executed_at":"2026-11-09T15:00:00-03:00","state":"observed","question":"' + "x" * 8200 + '"}'
    problems = caselib.validate_evidence_line(line)
    assert any("8192" in p for p in problems), problems


def test_incomplete_state_requires_a_failure_status():
    line = '{"schema":"datastack.evidence/1","id":"E-20261109T150000-dddd","case":"x","skill":"ds-investigate","kind":"metadata","executed_at":"2026-11-09T15:00:00-03:00","state":"incomplete","completeness":{"status":"complete"}}'
    problems = caselib.validate_evidence_line(line)
    assert problems, "incomplete with status complete must fail (D18)"


def test_approved_decision_requires_the_literal_quote(fixtures):
    text = (fixtures / "case/bad/decisions-approved-without-quote.md").read_text(encoding="utf-8")
    problems = caselib.validate_decisions_md(text)
    assert any("quote" in p for p in problems), problems


def test_decisions_must_increase(fixtures):
    text = (fixtures / "case/bad/decisions-not-increasing.md").read_text(encoding="utf-8")
    problems = caselib.validate_decisions_md(text)
    assert any("append-only" in p for p in problems), problems


def test_finding_without_evidence_id_is_flagged():
    text = "---\nschema: datastack.case/1\ncase: x\nrev: 1\nupdated: 2026-11-09T15:00:00-03:00\n---\n\n### F-1 demonstrated: something\n\nNo id here.\n"
    problems = caselib.validate_findings_md(text)
    assert any("NEEDS_EVIDENCE" in p for p in problems), problems


def test_gitignore_written_by_the_connect_section_covers_every_local_only_path(root, cases):
    gi = (root / "tests/fixtures/case/good/.datastack/.gitignore").read_text(encoding="utf-8")
    assert caselib.validate_gitignore(gi, cases["case_layout"]["gitignore_lines"]) == []
