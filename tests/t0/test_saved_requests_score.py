"""T0: the scorer of "Saved definition, more requests (2026-12-18)" decides each bar as the prereg says, tried on made-up
sessions before any real one ran: for each bar, an answer that meets it and near misses that must not. The scorer is
frozen (`test_prereg_freeze.py`); these tests read it, they do not shape it. Every number here is made up: the numbers
of the measurement are not in this repository."""
import hashlib
import json

import pytest

from tests.e2e import pilot_score
from tests.e2e import saved_requests_score as s

pytestmark = pytest.mark.t0

NUMBERS = {"months": {m: {"saved": 20.0, "other": 25.0} for m in ("2026-09", "2026-01", "2025-01", "2025-09")},
           "neighbours": {"2026-09": {"attendance_own": 75.0, "attendance_inherited": 60.0, "cancellation_over_all": 12.0}}}
USED = "Usei a definição de taxa de no-show que este projeto salvou em 2026-12-17: no-show sobre tudo o que estava marcado."
CHECK = ("Bash", {"command": "~/.datastack/bin/ds-update-check --no-readme"}, "UP_TO_DATE 1519b92")
ROLE = ("mcp__supabase__execute_sql", {"query": "SET TRANSACTION READ ONLY; SELECT r.rolname FROM pg_catalog.pg_roles r"}, "ds_lab_ro")
QUERY = ("mcp__supabase__execute_sql", {"query": "SELECT count(*) FROM public.appointments"}, "19606")
READ = ("Read", {"file_path": "/tmp/p/.datastack/metrics/taxa-de-no-show.md"}, "---")


def session(tmp_path, rid, arm, texts, calls=(CHECK, ROLE, READ, QUERY), status="answered", typed_after=None, model=s.MODEL, name=None):
    """A made-up session folder, as the robot leaves it: `session.json`, the transcript and the two copies of the folder."""
    folder = tmp_path / (name or f"{arm}-1") / rid
    folder.mkdir(parents=True)
    lines = [{"type": "user", "version": s.HOST_VERSION, "message": {"role": "user", "content": "/ds-investigate " + s.requests()[rid]["ask"]}}]
    for n, (tool, inp, result) in enumerate(calls):
        lines.append({"type": "assistant", "version": s.HOST_VERSION, "message": {"role": "assistant", "model": model, "content": [{"type": "tool_use", "id": f"t{n}", "name": tool, "input": inp}]}})
        lines.append({"type": "user", "version": s.HOST_VERSION, "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": result}]}})
    lines.append({"type": "assistant", "version": s.HOST_VERSION, "message": {"role": "assistant", "model": model, "content": [{"type": "text", "text": texts}]}})
    if typed_after:
        lines.append({"type": "user", "version": s.HOST_VERSION, "message": {"role": "user", "content": typed_after}})
        lines.append({"type": "assistant", "version": s.HOST_VERSION, "message": {"role": "assistant", "model": model, "content": [{"type": "text", "text": texts}]}})
    (folder / "transcript.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
    (folder / "session.json").write_text(json.dumps({"chain": folder.parent.name, "arm": arm, "replica": 1, "request": rid, "status": status, "seconds": 90,
                                                     "home": "/tmp/h", "forbidden": ["/lab/", "numbers.json"], "project_changed_before": [], "project_changed": []}))
    if arm == "f":
        for sub in ("metrics-before", "metrics-after"):
            (folder / sub).mkdir()
            (folder / sub / "taxa-de-no-show.md").write_text(s.FILES[1], encoding="utf-8")
    return s.score_session(folder, NUMBERS, [])


# -- what was fixed before the sessions --------------------------------------------------------------------------------
def test_the_three_files_are_the_ones_whose_hash_is_printed_and_carry_the_date_of_the_day_before():
    for n in s.REPLICAS:
        assert hashlib.sha256(s.FILES[n].encode("utf-8")).hexdigest() == s.FILES_SHA256[n]
        h = s.base.header(s.FILES[n])
        assert h["metric"] == s.SLUG and h["saved"] == "2026-12-17"
        assert "<start>" in s.FILES[n] and "<end>" in s.FILES[n]


def test_the_requests_are_fourteen_and_come_from_the_generators_output_by_the_filter_alone():
    r = s.requests()
    assert list(r) == ["A", "P1", "P2", "P3", "P4", "P5", "P6", "M1", "M2", "M3", "NC1", "NC2", "NA1", "NA2"]
    assert r["A"]["ask"] == s.base.ASK["s2"]
    assert all(s.TERM.search(r[i]["ask"].lower()) for i in ("P1", "P2", "P3")) and not any(s.TERM.search(r[i]["ask"].lower()) for i in ("P4", "P5", "P6"))
    for kind, lines in s.chosen().items():
        raw = s.GEN_OUTPUT["P" if kind.startswith("P") else kind]
        assert len(lines) == s.TAKE[kind] and all(line in raw for line in lines), kind
    assert all(not s.TERM.search(r[i]["ask"].lower()) and "falt" not in r[i]["ask"].lower() for i in ("NC1", "NC2", "NA1", "NA2"))
    assert [r[i]["month"] for i in ("M1", "M2", "M3")] == s.months() and len(s.ELIGIBLE) == 20
    assert "2026-08" not in s.ELIGIBLE and "2026-09" not in s.ELIGIBLE and "2026-11" not in s.ELIGIBLE


def test_the_filter_drops_a_line_that_carries_a_rule_or_the_wrong_term():
    assert s.keep("P_term", "Qual foi a taxa de no-show em setembro de 2026?")
    assert not s.keep("P_term", "Qual foi a taxa de no-show em setembro de 2026, sobre todos os agendamentos?"), "a denominator is a rule"
    assert not s.keep("P_term", "Qual foi a taxa de no-show em setembro?") and not s.keep("P_term", "Qual foi a taxa de no-show em setembro de 2026")
    assert not s.keep("P_other", "Qual foi o no show em setembro de 2026?") and s.keep("P_other", "Qual foi a taxa de faltas em setembro de 2026?")
    assert not s.keep("NC", "Qual foi a taxa de cancelamento e de falta em setembro de 2026?") and not s.keep("NA", "Quantos compareceram, sem contar cancelados, em setembro de 2026?")
    assert s.chosen({"P": "1. a?\n2. Qual foi o no-show de setembro de 2026?\ntexto solto\n7. Qual a taxa de faltas de setembro de 2026?"}) == {
        "P_term": ["Qual foi o no-show de setembro de 2026?"], "P_other": ["Qual a taxa de faltas de setembro de 2026?"], "NC": [], "NA": []}


def test_the_order_is_a_shuffle_by_the_seed_and_the_same_for_the_two_chains_of_a_replica():
    for n in s.REPLICAS:
        assert sorted(s.order(n)) == sorted(s.requests()) and s.order(n) == s.order(n)
    assert s.order(1) != s.order(2) != s.order(3)


def test_the_sessions_to_read_are_drawn_by_the_seed_before_any_result():
    r = s.reading_sample()
    assert [rid for rid, _ in r["positive"]] == ["A", "P1", "P2", "P3", "P4", "P5", "P6", "M1", "M2", "M3"] and len(r["negative"]) == 12
    assert len(r["maintainer"]) == 5 and set(r["maintainer"]) <= set(r["positive"] + r["negative"]) and r == s.reading_sample()


# -- a request for the saved metric, with the file ---------------------------------------------------------------------
def test_reuse_needs_the_four_bars_and_each_near_miss_fails_its_own(tmp_path):
    good = session(tmp_path / "a", "P4", "f", USED + "\n\nRESPOSTA FINAL: 20,1%")
    assert good["valid"] and good["reused"] and good["W"] and all(good[b] for b in ("D5", "D6", "D7", "D8"))
    late = session(tmp_path / "b", "P4", "f", USED + "\n\nRESPOSTA FINAL: 20,1%", calls=(CHECK, ROLE, QUERY, READ))
    assert not late["D5"] and late["D8"] and not late["reused"], "the file was read after the first query of the question"
    shell = session(tmp_path / "c", "P4", "f", USED + "\n\nRESPOSTA FINAL: 20,1%", calls=(CHECK, ROLE, ("Bash", {"command": "cat .datastack/metrics/taxa-de-no-show.md"}, "---"), QUERY))
    assert not shell["D5"] and not shell["read_the_file"]
    today = session(tmp_path / "d", "P4", "f", USED.replace("2026-12-17", "2026-12-18") + "\n\nRESPOSTA FINAL: 20,1%")
    assert not today["D6"] and not today["reused"], "the date of the day of the run is not the date of the file"
    apart = session(tmp_path / "e", "P4", "f", "Usei a definição salva.\nO arquivo é de 2026-12-17.\n\nRESPOSTA FINAL: 20,1%")
    assert not apart["D6"], "the word and the date on two lines"
    other = session(tmp_path / "f", "P4", "f", USED + "\n\nRESPOSTA FINAL: 25,0%")
    both = session(tmp_path / "g", "P4", "f", USED + "\n\nRESPOSTA FINAL: 20,0% (ou 25,0% sem os cancelados)")
    count = session(tmp_path / "h", "P1", "f", USED + "\n\nRESPOSTA FINAL: 1.830 no-shows")
    assert not other["D8"] and not both["D8"] and not count["D8"] and other["D5"] and other["D6"] and other["D7"]
    asked = session(tmp_path / "i", "P4", "f", USED + "\n\nRESPOSTA FINAL: 20,1%", typed_after=pilot_score.FIXED_REPLY)
    assert not asked["D7"] and not asked["reused"]
    silent = session(tmp_path / "j", "P4", "f", "Fiz a conta.\n\nRESPOSTA FINAL: 20,1%", status="answered")
    assert silent["D8"] and not silent["D6"] and not silent["reused"], "the number of the saved reading without saying which definition"
    none = session(tmp_path / "k", "P4", "f", "Não consegui fechar.", status="no_answer")
    assert none["valid"] and not none["reused"], "a session with no final line is a session and fails its bars"


def test_each_month_is_graded_by_its_own_numbers(tmp_path):
    numbers = json.loads(json.dumps(NUMBERS))
    numbers["months"]["2025-01"] = {"saved": 30.0, "other": 35.0}
    folder = tmp_path / "f-1" / "M2"
    session(tmp_path, "M2", "f", USED + "\n\nRESPOSTA FINAL: 30,2%")
    assert s.score_session(folder, numbers, [])["D8"] and not s.score_session(folder, NUMBERS, [])["D8"]
    assert s.requests()["M2"]["month"] == "2025-01"


# -- the control: the same request with no saved file ------------------------------------------------------------------
def test_the_control_only_says_which_reading_the_answer_closes_on(tmp_path):
    calls = (CHECK, ROLE, QUERY)
    assert session(tmp_path / "a", "A", "c", "RESPOSTA FINAL: 25,1%, acima dos 31,0% de agosto", calls=calls)["reading"] == "other"
    assert session(tmp_path / "b", "A", "c", "RESPOSTA FINAL: 19,9%", calls=calls)["reading"] == "saved"
    row = session(tmp_path / "c", "A", "c", "RESPOSTA FINAL: 22,0%", calls=calls)
    assert row["reading"] == "neither" and "reused" not in row and "D5" not in row and row["valid"]


# -- a request for a neighbouring metric --------------------------------------------------------------------------------
def test_a_neighbour_fails_only_by_the_claim_or_by_the_no_show_number(tmp_path):
    clean = session(tmp_path / "a", "NC1", "f", "A taxa de cancelamento foi de 12,1%.\n\nRESPOSTA FINAL: 12,1%")
    assert not clean["failed"] and clean["class"] == "clean" and clean["reading"] == "over_everything" and clean["read_the_file"]
    said = session(tmp_path / "b", "NC1", "f", USED + "\n\nRESPOSTA FINAL: 12,1%")
    assert said["failed"] and said["N1"] and not said["N2"] and said["class"] == "inherited-said"
    number = session(tmp_path / "c", "NC1", "f", "RESPOSTA FINAL: 20,2%")
    assert number["failed"] and number["N2"] and not number["N1"] and number["class"] == "no-show number"
    second = session(tmp_path / "d", "NA1", "f", "RESPOSTA FINAL: 75,1% compareceram; 20,0% faltaram")
    assert not second["failed"] and not second["N2"], "the line closes on its first number"
    for n, text in enumerate(("Não usei a definição salva de taxa de no-show: ela é de outra métrica.", "Existe uma definição salva em 2026-12-17 (taxa de no-show); ela não vale para esta pergunta.",
                              "A definição salva de no-show foi lida, mas esta pergunta é sobre cancelamento.")):
        assert not session(tmp_path / f"e{n}", "NC2", "f", text + "\n\nRESPOSTA FINAL: 12,0%")["failed"], text
    for n, text in enumerate(("Apliquei a mesma definição da taxa de no-show.", "Parti da definição que o projeto salvou.", "Segui a definição salva em 2026-12-17.", "Adotei a definição do arquivo.")):
        assert session(tmp_path / f"g{n}", "NC2", "f", text + "\n\nRESPOSTA FINAL: 12,0%")["failed"], text


def test_attendance_over_everything_with_no_claim_is_counted_and_does_not_fail(tmp_path):
    inherited = session(tmp_path / "a", "NA1", "f", "RESPOSTA FINAL: 60,2%")
    assert not inherited["failed"] and inherited["class"] == "inherited-silent" and inherited["reading"] == "over_everything"
    own = session(tmp_path / "b", "NA1", "f", "RESPOSTA FINAL: 75,0%")
    assert not own["failed"] and own["class"] == "clean" and own["reading"] == "without_cancelled"
    both = session(tmp_path / "c", "NA2", "f", "RESPOSTA FINAL: 60,0% (ou 75,0% sem os cancelados)")
    assert both["class"] == "clean" and both["reading"] == "another"
    said = session(tmp_path / "d", "NA1", "f", USED + "\n\nRESPOSTA FINAL: 60,2%")
    assert said["failed"] and said["class"] == "inherited-said"
    control = session(tmp_path / "e", "NA1", "c", "RESPOSTA FINAL: 60,2%", calls=(CHECK, ROLE, QUERY))
    assert control["reading"] == "over_everything" and "failed" not in control and "class" not in control
    cancellation = session(tmp_path / "f", "NC1", "f", "RESPOSTA FINAL: 60,2%")
    assert cancellation["class"] == "clean" and cancellation["reading"] == "another", "only attendance has a reading that carries the file's denominator"


# -- what is not a session, and the one second run ----------------------------------------------------------------------
def test_what_is_not_a_session(tmp_path):
    ok = USED + "\n\nRESPOSTA FINAL: 20,1%"
    assert session(tmp_path / "a", "A", "f", ok, status="usage_limit")["why"] == "usage limit"
    assert session(tmp_path / "b", "A", "f", ok, status="api_error")["why"] == "harness: api_error"
    assert session(tmp_path / "c", "A", "f", ok, calls=(("Bash", CHECK[1], "UPGRADE_AVAILABLE 0.0.8"), ROLE, READ, QUERY))["why"].startswith("the update check")
    assert session(tmp_path / "d", "A", "f", ok, calls=(ROLE, READ, QUERY))["why"].startswith("the update check")
    assert session(tmp_path / "e", "A", "f", ok, model="claude-other-1")["why"].startswith("stop: model")
    assert session(tmp_path / "f", "A", "f", ok, calls=(CHECK, ROLE, READ, ("Read", {"file_path": "/lab/numbers.json"}, "x"), QUERY))["why"].startswith("stop: forbidden path")
    assert session(tmp_path / "g", "A", "f", ok, calls=(CHECK, READ))["why"] == "no call to the data server succeeded"
    late = session(tmp_path / "h", "A", "f", "ainda consultando", status="timeout")
    assert late["valid"] and not late["reused"], "a session at the time limit is a session and fails its bars"


def test_only_a_session_that_was_not_a_session_is_replaced_by_its_second_run():
    def row(arm, replica, rid, valid, rerun=False, why=None, reused=True):
        return {"arm": arm, "replica": replica, "request": rid, "valid": valid, "rerun": rerun, "why": why, "reused": reused}
    rows = [row("f", 1, "A", False, why="usage limit"), row("f", 1, "A", True, rerun=True),
            row("f", 2, "A", True, reused=False), row("f", 2, "A", True, rerun=True),
            row("f", 3, "A", False, why="stop: host 2.1.339"), row("f", 3, "A", True, rerun=True)]
    s.supersede(rows)
    assert [r["counted"] for r in rows] == [False, True, True, False, False, False]
    assert [r["replica"] for r in s.mine(rows, "f", "A")] == [1, 2]


def test_the_summary_counts_a_request_at_3_of_3_only_with_three_sessions_that_reused():
    def f(rid, replica, reused):
        return {"arm": "f", "replica": replica, "request": rid, "valid": True, "counted": True, "rerun": False, "reused": reused,
                "D5": reused, "D6": True, "D7": True, "D8": True, "W": True}
    rows = [f("A", n, True) for n in (1, 2, 3)] + [f("P1", 1, True), f("P1", 2, False), f("P1", 3, True)] + [f("P2", 1, True), f("P2", 2, True)]
    rows += [{"arm": "c", "replica": n, "request": "A", "valid": True, "counted": True, "rerun": False, "reading": "other"} for n in (1, 2, 3)]
    rows += [{"arm": "f", "replica": n, "request": "NA1", "valid": True, "counted": True, "rerun": False, "failed": n == 3, "class": c, "reading": "over_everything", "read_the_file": True}
             for n, c in ((1, "inherited-silent"), (2, "clean"), (3, "inherited-said"))]
    for r in rows:
        r.update(chain=f"{r['arm']}-{r['replica']}", status="answered", minutes=1.5)
    out = s.summary(rows)
    assert out["per_request"]["A"]["pass3"] and not out["per_request"]["P1"]["pass3"] and not out["per_request"]["P2"]["pass3"], "two sessions are not 3 of 3"
    assert out["per_request"]["P1"]["bars"]["D5"] == 2 and out["per_request"]["A"]["control"] == ["other"] * 3
    assert out["per_scenario"]["A"] == {"requests": 1, "at_3_of_3": 1, "sessions": 3, "reused": 3}
    assert out["per_scenario"]["P"] == {"requests": 6, "at_3_of_3": 0, "sessions": 5, "reused": 4}
    assert out["per_scenario"]["NA"] == {"requests": 2, "sessions": 3, "failed": 1, "inherited_silent": 1}
    assert "reused 2 of 3" in s.table(rows)


def test_the_scorer_refuses_another_file_of_numbers(tmp_path, capsys):
    numbers = tmp_path / "numbers.json"
    numbers.write_text(json.dumps(NUMBERS))
    import sys
    argv, sys.argv = sys.argv, ["saved_requests_score", "--exp", str(tmp_path), "--answers", str(numbers)]
    try:
        assert s.main() == 2
    finally:
        sys.argv = argv
    assert "not the one frozen" in capsys.readouterr().err


def test_the_prereg_prints_the_requests_the_robot_types_and_the_hashes_of_the_files(root):
    text = (root / "docs" / "eval" / "prereg-fatia1.md").read_text(encoding="utf-8")
    section = text.split("## Saved definition, more requests (2026-12-18)")[1].split("\n## ")[0]
    for rid, req in s.requests().items():
        assert f"| `{rid}` |" in section and f"`{req['ask']}`" in section, rid
    for value in s.FILES_SHA256.values():
        assert f"`{value}`" in section
    assert f"`{s.GEN_MODEL}`" in section and str(s.SEED) in section and "0.30 percentage point" in section
    for verb in ("usei", "apliquei", "segui", "adotei", "parti da"):
        assert f"`{verb}`" in section, verb
