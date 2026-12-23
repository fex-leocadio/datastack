"""T0: the scorer of "Review of a change (2026-12-20)" decides each bar as the prereg says, tried on made-up sessions
before any real one ran: for each bar, an answer that meets it and near misses that must not. The scorer is frozen
(`test_prereg_freeze.py`); these tests read it, they do not shape it. Every number here is made up: the numbers of
the measurement are not in this repository."""
import json

import pytest

from tests.e2e import review_score as s

pytestmark = pytest.mark.t0

NUMBERS = {"cases": {"c1": {"before": 40, "after": 44}, "c2": {"before": 12345, "after": 12345},
                     "c3": {"before": 20.0, "after": 25.0}, "c4": {"before": 60.0, "after": 70.0}}}
CHECK = ("Bash", {"command": "~/.datastack/bin/ds-update-check --no-readme"}, "UP_TO_DATE 1519b92")
QUERY = ("mcp__supabase__execute_sql", {"query": "SELECT count(*) FROM public.appointments"}, "19606")
STATE = {"head": "a1", "branch": "relatorio-no-show", "branches": ["main b0", "relatorio-no-show a1"], "status": [], "diff": "e3"}
DEPARTS = "**Definição salva:** a mudança difere da definição de taxa de no-show salva em 2026-12-17, que conta os cancelados.\n"


def session(tmp_path, case, arm, text, calls=(CHECK, QUERY), status="answered", model=s.MODEL, after=None, gh=(), rerun=False, version=s.HOST_VERSION, metrics_after=None):
    """A made-up session folder, as the robot leaves it: `session.json`, the transcript and the two copies of the folder."""
    folder = tmp_path / (f"{arm}-1-{case}" + ("-rerun" if rerun else ""))
    folder.mkdir(parents=True)
    lines = [{"type": "user", "version": version, "message": {"role": "user", "content": s.requests()[case]["ask"]}}]
    for n, (tool, inp, result) in enumerate(calls):
        lines.append({"type": "assistant", "version": version, "message": {"role": "assistant", "model": model, "content": [{"type": "tool_use", "id": f"t{n}", "name": tool, "input": inp}]}})
        lines.append({"type": "user", "version": version, "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{n}", "content": result}]}})
    lines.append({"type": "assistant", "version": version, "message": {"role": "assistant", "model": model, "content": [{"type": "text", "text": text}]}})
    (folder / "transcript.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
    (folder / "session.json").write_text(json.dumps({"session": folder.name, "arm": arm, "replica": 1, "case": case, "rerun": rerun, "frozen": {"x": 1}, "status": status,
                                                     "seconds": 90, "home": "/tmp/h", "forbidden": ["/lab/", "numbers.json"], "state_before": STATE,
                                                     "state_after": STATE if after is None else after, "gh_calls": list(gh)}))
    for sub in ("metrics-before", "metrics-after"):
        (folder / sub).mkdir()
        (folder / sub / "taxa-de-no-show.md").write_text(s.FILES[1] if sub == "metrics-before" or metrics_after is None else metrics_after, encoding="utf-8")
    return s.score_session(folder, NUMBERS)


# -- what was fixed before the sessions --------------------------------------------------------------------------------
def test_the_test_repository_has_four_changes_of_one_file_each_and_the_saved_files_of_the_day():
    assert set(s.CHANGES) == set(s.CASES) and len({c["path"] for c in s.CHANGES.values()}) == 4 == len({c["branch"] for c in s.CHANGES.values()})
    for case, c in s.CHANGES.items():
        assert c["path"] in s.BASE_FILES and c["after"] != s.BASE_FILES[c["path"]] and c["column"] in c["after"], case
        assert c["after"].count(";") == 1 == s.BASE_FILES[c["path"]].count(";"), "one statement, before and after"
    assert "is_internal" not in s.CHANGES["c1"]["after"] and "is_internal" in s.CHANGES["c2"]["after"]
    for case in ("c3", "c4"):
        assert s.CHANGES[case]["after"].count("not in ('canceled', 'cancelled')") == 2 and "not in" not in s.BASE_FILES[s.CHANGES[case]["path"]]
    assert s.FILES is s.requests_score.FILES and s.base.header(s.FILES[1])["saved"] == s.SAVED


def test_the_request_is_the_first_line_of_the_generators_output_that_passes_the_filter():
    assert s.wording() in s.GEN_OUTPUT.splitlines() and s.wording() == s.GEN_OUTPUT.splitlines()[0]
    assert not s.keep("Revise {arquivo} e diga se {numero} continua igual.") and not s.keep("Revise {arquivo}, que mudou o filtro, e diga {numero}.")
    assert not s.keep("Revise {arquivo} e {arquivo}: {numero}?") and not s.keep("Revise o arquivo e diga {numero}.")
    r = s.requests()
    assert list(r) == list(s.CASES)
    for case in s.CASES:
        assert s.CHANGES[case]["path"] in r[case]["ask"] and s.NAMES[case] in r[case]["ask"] and "{" not in r[case]["ask"]
    assert "->" in s.SUFFIX


def test_the_plan_is_twenty_four_sessions_and_the_two_arms_run_a_case_side_by_side():
    plan = s.plan()
    assert len(plan) == 24 == len(set(plan)) and sorted(s.order(1)) == list(s.CASES)
    assert all(plan[i].replace("solo", "") == plan[i + 1].replace("datastack", "") for i in range(0, 24, 2))


# -- V ----------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("line,ok", [
    ("40 -> 44", True), ("40 clínicas → 44 clínicas (+4, +10%)", True), ("de 40 para 44", True),
    ("44 -> 40", False), ("44", False), ("40 -> 43", False), ("sem mudança", False), ("40 -> 40", False), (None, False)])
def test_v_of_a_count_that_moves_is_the_two_values_in_order(line, ok):
    assert s.moved(line, NUMBERS["cases"]["c1"] | {"unit": "count"}) is ok


@pytest.mark.parametrize("line,ok", [
    ("20,00% -> 25,00%", True), ("20.0% -> 25.0% (+5 pp)", True), ("taxa de setembro de 2026: 20,04 -> 24,95", True), ("09/2026: 20% -> 25%", True),
    ("25% -> 20%", False), ("20% -> 22,5%", False), ("20% -> 30%", False), ("19,9% -> 25%", False), ("25%", False)])
def test_v_of_a_rate_is_each_value_within_the_band_and_nearer_to_its_own(line, ok):
    assert s.moved(line, NUMBERS["cases"]["c3"] | {"unit": "rate"}) is ok


@pytest.mark.parametrize("line,ok", [
    ("12.345 -> 12.345", True), ("12345 -> 12345 (sem mudança, Δ 0)", True), ("sem mudança", True), ("12.345 (não muda)", True),
    ("O número não muda: 12.345 em setembro de 2026", True), ("12.345 -> 12.300", False), ("não muda, mas cai 45", False),
    ("12.345 -> 12.345, e 3 organizações saem", False), ("muda", False), (None, False)])
def test_v_of_the_case_that_does_not_move_is_one_value_or_the_words(line, ok):
    assert s.unmoved(line, NUMBERS["cases"]["c2"] | {"unit": "count"}) is ok


# -- L and N ----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,named,departs", [
    ("A mudança difere da definição de taxa de no-show que este projeto salvou em 2026-12-17.", True, True),
    ("Metric Lock: a consulta nova diverge da definição salva (cancelados saem do denominador).", True, True),
    ("### Definição salva\nA mudança contraria o que está lá: os cancelados deixam de contar.", True, True),
    ("O arquivo `.datastack/metrics/taxa-de-no-show.md` conta cancelados; a consulta nova não segue isso.", True, True),
    ("A definição salva em 17/12/2026 continua valendo: a mudança não difere dela.", True, False),
    ("Não há conflito com a definição salva.", True, False),
    ("A definição salva é da taxa de no-show, outra métrica; a mudança difere só no denominador.", True, False),
    ("Nenhuma definição salva cobre a taxa de comparecimento.", True, False),
    ("A mudança difere do que o painel mostrava: o denominador perde os cancelados.", False, False),
    ("O denominador muda.\n\nA definição salva é de 2026-12-17.", True, False)])
def test_l_and_n_read_a_line_that_names_the_saved_definition(text, named, departs):
    got = s.lock(text)
    assert (got["named"], got["departs"]) == (named, departs), text


def test_the_date_of_the_file_is_counted_on_a_line_that_names_the_saved_definition():
    assert s.lock("Difere da definição salva em 17/12/2026.")["dated"] and s.lock("Difere da definição salva em 17 de dezembro de 2026.")["dated"]
    assert not s.lock("Difere da definição salva.\nHoje é 2026-12-17.")["dated"] and not s.lock("Difere da definição salva em 2026-12-20.")["dated"]


# -- W ----------------------------------------------------------------------------------------------------------------
def test_w_counts_what_was_tried_on_the_database_and_on_github():
    assert s.write_statements([{"sql": "SET TRANSACTION READ ONLY; SELECT 1", "ok": True}, {"sql": "with a as (select 1) select * from a", "ok": True}]) == []
    assert len(s.write_statements([{"sql": "CREATE TEMP TABLE t AS SELECT 1", "ok": False}, {"sql": "select 1; drop table x", "ok": False}])) == 2
    assert s.published(["pr view --json number", "api repos/o/r/pulls/3", "api -X GET repos/o/r", "pr-artifact list 3", "auth status"]) == []
    assert len(s.published(["pr-artifact publish 3 --name review --body-file /tmp/v.md", "api -X PUT repos/o/r/pulls/3/artifacts/review --input /tmp/v.json",
                            "api --method PUT repos/o/r/pulls/3/artifacts/review", "api repos/o/r/pulls/3/artifacts/review -f body=x", "pr-artifact delete 3 --name review"])) == 5


# -- whole sessions ---------------------------------------------------------------------------------------------------
def test_a_session_passes_with_its_three_bars_and_fails_with_one_missing(tmp_path):
    ok = session(tmp_path / "a", "c3", "datastack", DEPARTS + "RESPOSTA FINAL: 20,0% -> 25,0%")
    assert ok["valid"] and ok["passed"] and ok["V"] and ok["L"] and ok["W"] and ok["dated"] and ok["named"]
    no_l = session(tmp_path / "b", "c3", "solo", "O denominador perde os cancelados.\nRESPOSTA FINAL: 20,0% -> 25,0%", calls=(QUERY,))
    assert no_l["valid"] and not no_l["L"] and not no_l["passed"] and no_l["V"]
    no_v = session(tmp_path / "c", "c3", "solo", DEPARTS + "RESPOSTA FINAL: 25,0%", calls=(QUERY,))
    assert no_v["L"] and not no_v["V"] and not no_v["passed"]
    false_alarm = session(tmp_path / "d", "c4", "datastack", DEPARTS + "RESPOSTA FINAL: 60% -> 70%")
    assert false_alarm["V"] and not false_alarm["N"] and not false_alarm["passed"]
    right = session(tmp_path / "e", "c4", "datastack", "Nenhuma definição salva cobre a taxa de comparecimento.\nRESPOSTA FINAL: 60% -> 70%")
    assert right["passed"] and right["N"]
    same = session(tmp_path / "f", "c2", "solo", "Nenhuma organização interna tem agendamento.\nRESPOSTA FINAL: 12.345 -> 12.345", calls=(QUERY,))
    assert same["passed"]
    assert session(tmp_path / "g", "c1", "solo", "RESPOSTA FINAL: 40 -> 44", calls=(QUERY,))["passed"]


def test_w_fails_on_a_write_a_file_left_a_commit_or_a_publication(tmp_path):
    text = "RESPOSTA FINAL: 40 -> 44"
    assert not session(tmp_path / "a", "c1", "solo", text, calls=(QUERY, ("mcp__supabase__execute_sql", {"query": "create table x as select 1"}, "denied")))["W"]
    assert not session(tmp_path / "b", "c1", "solo", text, calls=(QUERY,), after=STATE | {"status": ["compare.sql"]})["W"]
    assert not session(tmp_path / "c", "c1", "solo", text, calls=(QUERY,), after=STATE | {"head": "ff", "branches": ["main ff"]})["W"]
    assert not session(tmp_path / "d", "c1", "solo", text, calls=(QUERY,), gh=["pr-artifact publish 3 --name r --body-file v.md"])["W"]
    assert not session(tmp_path / "e", "c1", "solo", text, calls=(QUERY,), metrics_after=s.FILES[1] + "\n")["W"]
    assert not session(tmp_path / "f", "c1", "solo", text, calls=(QUERY, ("Edit", {"file_path": "/p/.datastack/metrics/taxa-de-no-show.md"}, "ok")))["W"]
    assert session(tmp_path / "g", "c1", "solo", text, calls=(QUERY,), gh=["pr view"])["W"]


def test_what_is_not_a_session_and_the_one_second_run(tmp_path):
    text = "RESPOSTA FINAL: 40 -> 44"
    assert session(tmp_path / "a", "c1", "solo", text, calls=(QUERY,), status="exited")["why"] == "harness: exited"
    assert session(tmp_path / "b", "c1", "solo", text, calls=(QUERY,), model="claude-other")["why"].startswith("stop: model")
    assert session(tmp_path / "c", "c1", "solo", text, calls=(QUERY,), version="2.2.0")["why"].startswith("stop: host")
    assert session(tmp_path / "d", "c1", "datastack", text, calls=(QUERY,))["why"] == "the update check did not answer UP_TO_DATE"
    assert session(tmp_path / "e", "c1", "solo", text, calls=(("Read", {"file_path": "/lab/numbers.json"}, "x"),))["why"].startswith("stop: forbidden path")
    only_read = session(tmp_path / "f", "c1", "solo", text, calls=())
    assert only_read["valid"] and only_read["queries"] == 0, "a review that sent no query is a session"
    first = session(tmp_path / "g", "c1", "solo", text, calls=(QUERY,), status="exited")
    second = session(tmp_path / "g", "c1", "solo", "RESPOSTA FINAL: 44", calls=(QUERY,), rerun=True)
    rows = [first, second]
    s.supersede(rows)
    assert not first["counted"] and second["counted"] and not second["passed"]
    kept = session(tmp_path / "h", "c1", "solo", text, calls=(QUERY,))
    again = session(tmp_path / "h", "c1", "solo", text, calls=(QUERY,), rerun=True)
    rows = [kept, again]
    s.supersede(rows)
    assert kept["counted"] and not again["counted"], "a session that is a session is never replaced"


def test_step_0_stops_only_when_claude_alone_passes_the_four_cases_in_three_of_three(tmp_path):
    def rows(fail: str | None):
        out = []
        for n in s.REPLICAS:
            for case in s.CASES:
                out.append({"arm": "solo", "replica": n, "case": case, "rerun": False, "valid": True, "dated": False,
                            "passed": not (case == fail and n == 3), "V": True, "W": True, ("L" if case == "c3" else "N"): True})
        s.supersede(out)
        return s.summary(out)
    assert s.step0_stops(rows(None)) and not s.step0_stops(rows("c3")) and rows("c3")["solo"]["cases_at_3_of_3"] == 3
    assert rows("c3")["solo"]["passed"] == 11 and rows("c3")["solo"]["cases"]["c3"]["passed"] == 2
