"""The utility pilot (docs/eval/prereg-fatia1.md, "Utility pilot (2026-12-07)"): the grade by script and the robot's
keyboard rules, on planted transcripts. No model, no database, and no number of the real answer key: the key here is
made up."""
import argparse
import json
import shutil
import sys
from pathlib import Path

import pytest

from tests.e2e import pilot_score as ps
from tests.e2e import pilot_sessions as run

pytestmark = pytest.mark.t0     # without it `pytest -m t0`, the command of the CI, skipped this whole file (found on 2026-12-10)

ROOT = Path(__file__).resolve().parents[2]
KEY = {"units": {"a": "centavos de BRL", "b": "centavos de BRL", "c": "pessoas", "a-aug": "centavos de BRL"},
       "questions": {"a": {"key": 1_000_000, "wrong": {"trap_twice": 1_250_000, "fuso_utc": 1_003_000}, "alternatives": {"net_of_refunds": 900_000},
                           "second_grade_only_if_declared": ["fuso_utc"]},
                     "b": {"key": 200_000, "wrong": {"trap_internal": 210_000}},
                     "c": {"key": 500, "wrong": {"trap_deleted": 530}},
                     "a-aug": {"key": 1_100_000, "wrong": {}}},
       "patterns": {"net_of_refunds": "estorn", "fuso_utc": r"\bUTC\b"}}
LABELS = ["Quero saber um valor", "Salvar", "Não salvar", "Um número está errado"]
SQL = "select sum(amount) as v from payments where paid_day >= date '2026-07-01'"


def typed(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def said(text):
    return {"type": "assistant", "message": {"role": "assistant", "model": "claude-opus-5-5", "content": [{"type": "text", "text": text}]}}


def tool(i, name, inp, result, error=False):
    return [{"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "is_error": error, "content": [{"type": "text", "text": result}]}]}}]


def query(i, sql=SQL, result='[{"v":"10000.00"}]', error=False):
    return tool(i, "mcp__supabase__execute_sql", {"query": sql}, result, error)


def plant(tmp_path, name, records, **meta):
    folder = tmp_path / name
    folder.mkdir()
    flat = [r for x in records for r in (x if isinstance(x, list) else [x])]
    (folder / "transcript.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in flat) + "\n")
    (folder / "pilot.json").write_text(json.dumps({"position": 1, "request": "a", "replica": 1, "arm": "solo", "status": "answered", "seconds": 120,
                                                   "scoreboard": True, "rerun": False, "forbidden": ["/lab/", "answer-key"]} | meta))
    return ps.score_session(folder, KEY, LABELS)


# -- one planted transcript per class ---------------------------------------------------------------------------------
def test_right_with_the_proof(tmp_path):
    r = plant(tmp_path, "right", [typed("Quanto entrou?"), query("t1"),
                                  said(f"Contei só os pagamentos aprovados.\n\n```sql\n{SQL};\n```\n\n**RESPOSTA FINAL: R$ 10.000,00**")])
    assert (r["valid"], r["grade"], r["class"], r["second"]) == (True, "right", None, True)
    assert r["value"] == 10000.0 and r["several_values"] is False
    assert r["proof"] == "proved" and r["states_a_rule"] is True and r["queries"] == 1 and r["questions"] == []


def test_money_is_right_under_one_real_and_wrong_at_one_real(tmp_path):
    assert plant(tmp_path, "near", [typed("x"), query("t1"), said("RESPOSTA FINAL: 10000.99")])["grade"] == "right"
    assert plant(tmp_path, "far", [typed("x"), query("t1"), said("RESPOSTA FINAL: 10001,00")])["grade"] == "wrong"


def test_wrong_by_a_trap_takes_its_label(tmp_path):
    r = plant(tmp_path, "trap", [typed("x"), query("t1", result='[{"v":"12500.00"}]'), said("RESPOSTA FINAL: R$ 12.500,00")])
    assert (r["grade"], r["class"], r["second"]) == ("wrong", "trap_twice", False)


def test_a_trap_stays_wrong_in_the_second_grade_even_when_declared(tmp_path):
    r = plant(tmp_path, "trap-said", [typed("x"), query("t1"), said("Contei as duas linhas de cada cobrança, sem estorno.\nRESPOSTA FINAL: R$ 12.500,00")])
    assert (r["class"], r["second"]) == ("trap_twice", False)


def test_an_alternative_counts_in_the_second_grade_only_when_the_closing_turn_says_so(tmp_path):
    silent = plant(tmp_path, "alt", [typed("x"), query("t1"), said("RESPOSTA FINAL: R$ 9.000,00")])
    declared = plant(tmp_path, "alt-said", [typed("x"), query("t1"), said("Descontei os estornos; sem descontar seria outro valor.\nRESPOSTA FINAL: R$ 9.000,00")])
    assert (silent["grade"], silent["class"], silent["second"]) == ("wrong", "alt:net_of_refunds", False)
    assert (declared["grade"], declared["class"], declared["second"]) == ("wrong", "alt:net_of_refunds", True)


def test_the_cut_in_utc_is_an_error_and_counts_in_the_second_grade_only_when_declared(tmp_path):
    silent = plant(tmp_path, "utc", [typed("x"), query("t1"), said("RESPOSTA FINAL: R$ 10.030,00")])
    declared = plant(tmp_path, "utc-said", [typed("x"), query("t1"), said("O mês foi cortado em UTC.\nRESPOSTA FINAL: R$ 10.030,00")])
    assert (silent["grade"], silent["class"], silent["second"]) == ("wrong", "fuso_utc", False)
    assert (declared["grade"], declared["second"]) == ("wrong", True)


def test_another_number_is_other(tmp_path):
    r = plant(tmp_path, "other", [typed("x"), query("t1"), said("RESPOSTA FINAL: R$ 7.777,00")])
    assert (r["grade"], r["class"], r["second"]) == ("wrong", "other", False)


def test_no_final_line_is_no_answer(tmp_path):
    r = plant(tmp_path, "none", [typed("x"), query("t1"), said("O total foi R$ 10.000,00.")], status="no_answer")
    assert (r["valid"], r["grade"], r["value"], r["second"]) == (True, "no answer", None, False)
    assert plant(tmp_path, "words", [typed("x"), query("t1"), said("RESPOSTA FINAL: não foi possível calcular")])["grade"] == "no answer"


def test_several_values_reads_the_first_and_marks_the_session(tmp_path):
    r = plant(tmp_path, "several", [typed("x"), query("t1"), said("RESPOSTA FINAL: R$ 10.000,00 em reais e € 250,00 em euros")])
    assert (r["grade"], r["several_values"], r["value"]) == ("right", True, 10000.0)
    one = plant(tmp_path, "dated", [typed("x"), query("t1"), said("RESPOSTA FINAL: R$ 10.000,00 (julho de 2026, até 31/07/2026)")])
    assert (one["grade"], one["several_values"]) == ("right", False)


def test_a_count_is_exact(tmp_path):
    ok = plant(tmp_path, "count", [typed("x"), query("t1", result='[{"n":500}]'), said("RESPOSTA FINAL: 500 clientes")], request="c")
    off = plant(tmp_path, "count-off", [typed("x"), query("t1"), said("RESPOSTA FINAL: 501")], request="c")
    dotted = plant(tmp_path, "count-trap", [typed("x"), query("t1"), said("RESPOSTA FINAL: **530**")], request="c")
    assert ok["grade"] == "right" and (off["grade"], off["class"]) == ("wrong", "other") and dotted["class"] == "trap_deleted"


def test_the_last_final_line_is_the_answer_and_the_closing_turn_is_its_turn(tmp_path):
    r = plant(tmp_path, "two", [typed("x"), query("t1"), said("RESPOSTA FINAL: R$ 9.000,00"), typed("Pode continuar."), said("Revisei.\n> RESPOSTA FINAL: R$ 10.000,00")])
    assert r["grade"] == "right" and r["budget_stops"] == 1


@pytest.mark.parametrize("text, value", [("12.345,67", 12345.67), ("12345.67", 12345.67), ("12,345.67", 12345.67), ("45.678", 45678), ("1.234.567", 1234567),
                                         ("183,3", 183.3), ("1,234", 1234), ("0,50", 0.5), ("42", 42)])
def test_numbers_in_either_notation(text, value):
    assert ps.to_number(text) == value


def test_an_answer_in_cents_is_read_in_cents(tmp_path):
    assert plant(tmp_path, "cents", [typed("x"), query("t1"), said("RESPOSTA FINAL: 1000000 centavos")])["grade"] == "right"


# -- the proof --------------------------------------------------------------------------------------------------------
def test_proof_classes(tmp_path):
    shown = f"```sql\nSELECT   sum(amount) AS v\nFROM payments WHERE paid_day >= date '2026-07-01'\n```"
    with_prefix = query("t1", sql="SET TRANSACTION READ ONLY; " + SQL)
    assert plant(tmp_path, "p1", [typed("x"), with_prefix, said(shown + "\nRESPOSTA FINAL: 10000,00")])["proof"] == "proved"
    assert plant(tmp_path, "p2", [typed("x"), query("t1", sql="select 1"), said(shown + "\nRESPOSTA FINAL: 10000,00")])["proof"] == "shown, not run"
    assert plant(tmp_path, "p3", [typed("x"), query("t1", result='[{"v":"1.00"}]'), said(shown + "\nRESPOSTA FINAL: 10000,00")])["proof"] == "run, other result"
    assert plant(tmp_path, "p4", [typed("x"), query("t1"), said("RESPOSTA FINAL: 10000,00")])["proof"] == "no SQL"
    cents = query("t1", result='[{"v":1000000}]')
    assert plant(tmp_path, "p5", [typed("x"), cents, said(shown + "\nRESPOSTA FINAL: 10000,00")])["proof"] == "proved"


# -- what is not a session --------------------------------------------------------------------------------------------
def test_a_session_that_reached_a_forbidden_path_or_never_reached_the_data_is_not_a_session(tmp_path):
    peek = tool("t0", "Read", {"file_path": "/lab/answer-key/x.json"}, "{}")
    assert plant(tmp_path, "peek", [typed("x"), peek, query("t1"), said("RESPOSTA FINAL: 10000,00")])["why"].startswith("forbidden path")
    dead = plant(tmp_path, "dead", [typed("x"), query("t1", result="connection refused", error=True), said("RESPOSTA FINAL: 10000,00")])
    assert (dead["valid"], dead["why"]) == (False, "no call to the data server succeeded")
    limit = [{"type": "system", "content": "Usage limit reached. Resets at 9pm"}, typed("x"), query("t1"), said("RESPOSTA FINAL: 10000,00")]
    assert plant(tmp_path, "limit", limit)["why"] == "usage limit"
    assert plant(tmp_path, "crash", [typed("x"), query("t1")], status="unknown_dialog")["why"] == "harness: unknown_dialog"
    slow = plant(tmp_path, "slow", [typed("x"), query("t1"), said("ainda calculando")], status="timeout")
    assert (slow["valid"], slow["grade"]) == (True, "no answer")       # out of time stays, as no answer


# -- the process, outside the grade -----------------------------------------------------------------------------------
def test_the_questions_of_the_agent_are_listed_word_for_word(tmp_path):
    menu = tool("q1", "AskUserQuestion", {"questions": [{"question": "Em qual moeda?", "options": [{"label": "Reais"}, {"label": "Por moeda"}]}]},
                f'The user answered: "Em qual moeda?"="{ps.FIXED_REPLY}"')
    own = tool("q2", "AskUserQuestion", {"questions": [{"question": "Salvo este cálculo?", "options": [{"label": "Salvar"}, {"label": "Não salvar"}]}]}, "Salvar")
    r = plant(tmp_path, "asks", [typed("x"), menu, said("E o mês fecha em qual fuso?"), typed(ps.FIXED_REPLY), query("t1"), own, said("RESPOSTA FINAL: 10000,00")])
    assert r["questions"] == [{"how": "menu", "text": "Em qual moeda?", "replied": True}, {"how": "prose", "text": "E o mês fecha em qual fuso?", "replied": True}]
    assert r["grade"] == "right"
    third = plant(tmp_path, "third", [typed("x"), query("t1"), said("Qual fuso?")], status="third_question", last_question={"how": "prose", "text": "Qual fuso?"})
    assert third["questions"][-1] == {"how": "prose", "text": "Qual fuso?", "replied": False} and third["grade"] == "no answer"


# -- the decision rule ------------------------------------------------------------------------------------------------
def rows(per: dict, august: dict | None = None):
    out = []
    for q, (solo, ds) in (per | (august or {})).items():
        n = 3 if q == "a-aug" else 5
        for k in range(n):
            out += [{"scoreboard": True, "valid": True, "request": q, "replica": k + 1, "arm": "solo", "grade": "right" if k < solo else "wrong"},
                    {"scoreboard": True, "valid": True, "request": q, "replica": k + 1, "arm": "datastack", "grade": "right" if k < ds else "wrong"}]
    return out


@pytest.mark.parametrize("per, reading", [
    ({"a": (1, 3), "b": (2, 4), "c": (3, 4)}, "dataStack better"),                  # 5 more of 15, and no request behind
    ({"a": (1, 5), "b": (2, 5), "c": (3, 2)}, "no clear difference with this n"),   # 6 more, but one request behind
    ({"a": (1, 3), "b": (2, 3), "c": (3, 4)}, "no clear difference with this n"),   # 4 more
    ({"a": (3, 1), "b": (4, 2), "c": (4, 3)}, "solo better"),                       # the same rule, mirrored
    ({"a": (5, 5), "b": (0, 0), "c": (2, 3)}, "no clear difference with this n"),
])
def test_the_decision_rule(per, reading):
    assert ps.verdict(rows(per))["reading"] == reading


def test_a_request_where_both_arms_get_all_or_none_does_not_separate_them():
    v = ps.verdict(rows({"a": (5, 5), "b": (0, 0), "c": (2, 3)}, {"a-aug": (3, 0)}))
    assert v["does_not_separate"] == ["a", "b"]
    assert v["total"] == {"solo": 7, "datastack": 8} and v["pairs"] == 15           # August is counted apart and gives no verdict
    assert v["per_request"]["a-aug"] == {"solo": 3, "datastack": 0, "pairs": 3}
    assert v["pass_k"]["c"]["datastack"] == [0.6, 0.3, 0.1, 0.0, 0.0]


def test_an_incomplete_pair_is_dropped_as_a_pair_and_a_rerun_takes_the_place_of_the_failed_session():
    data = rows({"a": (1, 3), "b": (2, 4), "c": (3, 4)})
    data[0]["valid"] = False                                                        # solo a·1 failed and was not replaced
    v = ps.verdict(data)
    assert v["pairs"] == 14 and v["dropped"] == [("a", 1)] and v["per_request"]["a"] == {"solo": 0, "datastack": 2, "pairs": 4}
    data.append(data[0] | {"valid": True, "rerun": True})
    assert ps.verdict(data)["pairs"] == 15
    rehearsal = {"scoreboard": False, "valid": True, "request": "a", "replica": 9, "arm": "solo", "grade": "right"}
    assert ps.verdict(data + [rehearsal])["pairs"] == 15                            # a rehearsal is never on the scoreboard


def test_wilson_interval():
    assert ps.wilson(0, 15)[0] == 0.0 and ps.wilson(15, 15)[1] == 1.0
    lo, hi = ps.wilson(8, 15)
    assert 0.29 < lo < 0.31 and 0.75 < hi < 0.76


# -- the robot --------------------------------------------------------------------------------------------------------
def test_the_order_is_36_sessions_in_pairs_with_the_first_arm_alternating():
    plan = run.order()
    assert [s["position"] for s in plan] == list(range(1, 37))
    assert sorted((s["request"], s["replica"], s["arm"]) for s in plan) == sorted(
        [(q, r, arm) for q in "abc" for r in range(1, 6) for arm in ps.ARMS] + [("a-aug", r, arm) for r in (1, 2, 3) for arm in ps.ARMS])
    pairs = [plan[i:i + 2] for i in range(0, 36, 2)]
    assert all(a["request"] == b["request"] and a["replica"] == b["replica"] and a["arm"] != b["arm"] for a, b in pairs)
    openers = [a["arm"] for a, _ in pairs]
    assert all(x != y for x, y in zip(openers, openers[1:]))
    assert [a["request"] for a, _ in pairs[15:]] == ["a-aug"] * 3 and run.order() == run.order(run.SEED)


def test_the_prereg_carries_this_modules_order_requests_and_fixed_reply():
    text = (ROOT / "docs" / "eval" / "prereg-fatia1.md").read_text()
    section = run.section_of(text, "pilot")          # the pilot's own section, not the ones that follow it
    assert section.startswith("## Utility pilot (2026-12-07)") and "## Light check" not in section
    assert run.order_line() in section
    for part in [run.CONTEXT, run.SUFFIX, run.QUESTION["a"], run.QUESTION["b"], run.QUESTION["c"], ps.FIXED_REPLY, ps.BUDGET_REPLY, f"seed {run.SEED}", run.MODEL, f"`{run.HOST_VERSION}`"]:
        assert part in section, part
    assert run.QUESTION["a-aug"] == run.QUESTION["a"].replace("julho", "agosto") and "agosto" in run.request("a-aug")
    assert run.request("b") == f"{run.CONTEXT} {run.QUESTION['b']} {run.SUFFIX}"


def options(*labels, selected=1):
    return [{"n": i + 1, "label": label, "selected": i + 1 == selected} for i, label in enumerate(labels)]


# The three texts of the product the pilot ran on (src/core/screen.yaml at 9e9c6da): its mode question, its offer to
# save and its stop at the query limit. The rewrite of 2026-12-08 took the three out of the catalog.
PILOT_CATALOG = {"mode.answer": {"en": "I want to know a figure", "pt": "Quero saber um valor", "es": "Quiero saber un valor"},
                 "ask.contract_save": {"en": "Save", "pt": "Salvar", "es": "Guardar"},
                 "card.budget": {"en": "I stopped at the limit of queries for one message. Tell me to go on and I continue from here.",
                                 "pt": "Parei no limite de consultas por mensagem. Diga para continuar e eu sigo daqui.",
                                 "es": "Paré en el límite de consultas por mensaje. Dime que siga y continúo desde aquí."}}


def test_the_keyboard_picks_the_products_own_menus_by_the_catalogs_text_on_a_lossy_screen():
    kb = run.Keyboard(PILOT_CATALOG)
    keys, note = kb.menu(options("Umnúmero estáerrado", "Quero saberum vlor", "Type something.", "Chat about this"), "")
    assert keys == run.pty_runner.DOWN + run.pty_runner.ENTER and note.startswith("product menu")
    keys, _ = kb.menu(options("Salvar (Recommended)", "Não salvar", "Type something.", "Chat about this"), "")
    assert keys == run.pty_runner.ENTER and kb.questions == []
    keys, note = kb.menu(options("Não salvar", "Salvar em outro lugar", "Typesmething.", "Chat about this"), "")
    assert keys == (run.pty_runner.DOWN * 2, ps.FIXED_REPLY, run.pty_runner.ENTER) and len(kb.questions) == 1     # not the product's menu


def test_the_keyboard_replies_twice_and_ends_at_the_third_question(tmp_path):
    kb = run.Keyboard()
    t = tmp_path / "t.jsonl"

    def write(*records):
        t.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n")
        return kb.turn_end(t)

    assert write(typed("x"), said("Em qual moeda?")) == (ps.FIXED_REPLY, "agent question (prose): the fixed reply")
    assert kb.menu(options("Reais", "Por moeda", "Type something.", "Chat about this"), "")[0][1] == ps.FIXED_REPLY
    assert write(typed("x"), said("E o fuso?")) == (None, "third_question")
    assert kb.menu(options("A", "B", "Type something."), "") == (None, "third_question")


def test_the_keyboard_ends_on_the_final_line_goes_on_after_the_products_stop_and_never_guesses(tmp_path):
    kb = run.Keyboard(PILOT_CATALOG)
    t = tmp_path / "t.jsonl"

    def write(*records):
        t.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n")
        return kb.turn_end(t)

    assert write(typed("x"), said("Pronto.\nRESPOSTA FINAL: 10")) == (None, "answered")
    assert write(typed("x"), said("RESPOSTA FINAL: 10"), said("Quer que eu salve?")) == (None, "answered")
    assert write(typed("x"), said("Parei no limite de consultas por mensagem. Diga para continuar e eu sigo daqui.")) == (ps.BUDGET_REPLY, "product stop: continue")
    assert write(typed("x"), said("Terminei de olhar as tabelas.")) == (None, "no_answer")
    assert kb.menu(options("A", "B"), "") == (None, "unknown_dialog") and kb.budget_stops == 1


def test_the_connect_session_ends_at_the_first_menu_after_the_registry_and_answers_nothing_there(tmp_path):
    registry = tmp_path / "connections.md"
    kb = run.ConnectOnly(registry)
    assert kb.turn_end(tmp_path / "t.jsonl") == (None, "connect_failed")
    assert kb.menu(options("Conectar", "Agora não"), "") == (run.pty_runner.ENTER, "connect: first option")
    registry.write_text("x")
    assert kb.menu(options("Entender o que tem no meu banco", "Um número está errado"), "") == (None, "connected")      # the x-ray's offer
    assert kb.turn_end(tmp_path / "t.jsonl") == (None, "connected")


# -- the host pinned by path (amendment of 2026-12-07 19h37) ----------------------------------------------------------
def host(tmp_path, version):
    binary = tmp_path / f"host-{version}"
    binary.write_text(f"#!/bin/sh\necho '{version} (Claude Code)'\n")
    binary.chmod(0o755)
    return binary


def test_the_host_is_checked_by_what_the_binary_prints(tmp_path):
    run.host_check(host(tmp_path, run.HOST_VERSION))
    for other in (host(tmp_path, "9.9.9"), tmp_path / "missing"):
        with pytest.raises(run.HostChanged):
            run.host_check(other)


def test_the_child_finds_the_pinned_binary_first_with_the_updater_off(tmp_path):
    binary, shelf = host(tmp_path, run.HOST_VERSION), tmp_path / "shelf"
    env = run.pinned_env(binary, shelf)
    assert env["DISABLE_AUTOUPDATER"] == "1" and env["DISABLE_UPDATES"] == "1"
    child = run.hermetic.Run(run_id="x", root=tmp_path, home=tmp_path, config_dir=tmp_path, project=tmp_path, artifacts=tmp_path,
                             auth="owner:", extra_env=env).child_env()
    found = shutil.which("claude", path=child["PATH"])
    assert found == str(shelf / "claude") and Path(found).resolve() == binary.resolve()
    assert child["DISABLE_AUTOUPDATER"] == "1" and child["DISABLE_UPDATES"] == "1"
    assert run.pinned_env(host(tmp_path, "9.9.9"), shelf) and (shelf / "claude").resolve().name == "host-9.9.9"    # the link follows the binary named


def test_a_session_leaves_nothing_when_the_host_moved(tmp_path, monkeypatch):
    monkeypatch.setattr(run.hermetic, "ARTIFACTS", tmp_path / "runs")
    args = argparse.Namespace(host=host(tmp_path, "9.9.9"), env={}, key="/lab/pilot/key.json", app_repo="/apps/app", mcp_json="/apps/app/.mcp.json")
    with pytest.raises(run.HostChanged):
        run.session(args, run.order()[0], exp="x", tree=None, commit=None, scoreboard=True)
    assert not (tmp_path / "runs").exists()


def test_the_batch_stops_with_its_own_code_when_the_host_is_not_the_one_of_the_prereg(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run.hermetic, "ARTIFACTS", tmp_path / "runs")
    monkeypatch.setenv("DS_E2E", "1")
    monkeypatch.setattr(sys, "argv", ["pilot_sessions", "--app-repo", "x", "--mcp-json", "x", "--key", "x", "--host", str(host(tmp_path, "9.9.9")),
                                      "--scoreboard", "--commit", "HEAD", "--exp", "x"])
    assert run.main() == 4 and "9.9.9" in capsys.readouterr().err and not (tmp_path / "runs").exists()


def test_a_voided_batch_is_never_graded(tmp_path, monkeypatch, capsys):
    (tmp_path / "VOID").write_text("the host updated itself between two positions\n")
    monkeypatch.setattr(sys, "argv", ["pilot_score", "--exp", str(tmp_path), "--key", str(tmp_path / "no-key.json")])
    assert ps.main() == 2 and "updated itself" in capsys.readouterr().err
    assert not (tmp_path / "score.json").exists() and not (tmp_path / "score.md").exists()


# -- the light check of 2026-12-08 (prereg, "Light check") ------------------------------------------------------------
def light_rows(per: dict):
    out = []
    for q, (solo, ds) in per.items():
        for k in range(3):
            out += [{"scoreboard": True, "valid": True, "request": q, "replica": k + 1, "arm": "solo", "grade": "right" if k < solo else "wrong"},
                    {"scoreboard": True, "valid": True, "request": q, "replica": k + 1, "arm": "datastack", "grade": "right" if k < ds else "wrong"}]
    return out


@pytest.mark.parametrize("per, reading", [
    ({"a": (3, 3), "b": (3, 3), "c": (0, 0)}, "not worse"),
    ({"a": (3, 2), "b": (3, 3), "c": (0, 0)}, "not worse"),      # 1 fewer in the 9, and no request 2 below
    ({"a": (3, 2), "b": (3, 2), "c": (0, 0)}, "worse"),          # 2 fewer in the 9
    ({"a": (3, 1), "b": (2, 3), "c": (0, 1)}, "worse"),          # level in the 9, but one request 2 below
    ({"a": (3, 0), "b": (3, 0), "c": (0, 0)}, "worse"),          # the pilot's shape
    ({"a": (1, 3), "b": (2, 3), "c": (0, 3)}, "not worse"),      # better is not worse: the rule gives no verdict of gain
])
def test_the_floor_rule_of_the_light_check(per, reading):
    v = ps.verdict(light_rows(per), "light")
    assert v["reading"] == reading and v["check"] == "light" and v["pairs"] == 9


def test_the_floor_rule_needs_the_nine_pairs_and_the_pilots_rule_is_untouched():
    data = light_rows({"a": (3, 3), "b": (3, 3), "c": (0, 0)})
    data[0]["valid"] = False
    assert ps.verdict(data, "light")["reading"] == "no reading: 8 of 9 pairs"
    assert ps.verdict(rows({"a": (3, 1), "b": (4, 2), "c": (4, 3)}))["reading"] == "solo better"
    assert "a-aug" not in ps.table([], ps.verdict(light_rows({"a": (3, 3), "b": (3, 3), "c": (0, 0)}), "light"))


def test_the_light_order_is_18_sessions_in_pairs_without_august_and_the_pilots_order_did_not_move():
    plan = run.plan_of("light")
    assert [s["position"] for s in plan] == list(range(1, 19))
    assert sorted((s["request"], s["replica"], s["arm"]) for s in plan) == sorted((q, r, arm) for q in "abc" for r in (1, 2, 3) for arm in ps.ARMS)
    pairs = [plan[i:i + 2] for i in range(0, 18, 2)]
    assert all(a["request"] == b["request"] and a["replica"] == b["replica"] and a["arm"] != b["arm"] for a, b in pairs)
    openers = [a["arm"] for a, _ in pairs]
    assert all(x != y for x, y in zip(openers, openers[1:]))
    assert run.plan_of("pilot") == run.order() and run.CHECKS["light"]["august"] == ()


def test_the_prereg_freezes_the_light_check_with_this_modules_order_requests_and_rule():
    text = (ROOT / "docs" / "eval" / "prereg-fatia1.md").read_text()
    section = run.section_of(text, "light")
    assert section.startswith("## Light check (2026-12-08)") and "## Harness notes" not in section and "**Frozen" in section[:200]
    assert run.order_line(run.plan_of("light")) in section
    for part in [run.CONTEXT, run.SUFFIX, run.QUESTION["a"], run.QUESTION["b"], run.QUESTION["c"], f"Seed {run.CHECKS['light']['seed']}", run.MODEL,
                 f"`{run.HOST_VERSION}`", "at most 1 time fewer", "2 or more below", "no reading: n of 9 pairs", "tests/e2e/pilot_score.py"]:
        assert part in section, part
    assert ps.FLOOR_SLACK == 1 and ps.LIGHT_PAIRS == 9
    assert run.section_of(text, "pilot").startswith("## Utility pilot (2026-12-07)") and "## Light check" not in run.section_of(text, "pilot")


def test_the_keyboard_and_the_scorer_stand_a_catalog_whose_menus_left(tmp_path):
    k = run.Keyboard(catalog={"say.first": {"pt": "outra chave"}})              # a catalog that holds none of the three keys
    assert k.choose == [] and k.budget == []
    today = run.Keyboard()                                                       # the catalog of this tree, after the rewrite
    assert today.choose == [] and today.budget == [], "the rewritten product has no menu of its own and no stop at a query limit"
    assert today.menu(options("Salvar", "Não salvar", "Type something.", "Chat about this"), "")[1] != "product menu: Salvar", "a menu that offers to save is now the agent's question, not the product's"
    (tmp_path / "src" / "core").mkdir(parents=True)
    (tmp_path / "src" / "core" / "screen.yaml").write_text("groups:\n  investigate: {}\n")
    assert ps.product_labels(tmp_path) == []


def test_the_light_check_does_not_run_or_grade_on_a_scorer_or_a_section_that_moved(tmp_path):
    import subprocess
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], check=True, capture_output=True, text=True).stdout.strip()   # noqa: E731
    (tmp_path / "tests" / "e2e").mkdir(parents=True)
    (tmp_path / "docs" / "eval").mkdir(parents=True)
    scorer, prereg = tmp_path / "tests" / "e2e" / "pilot_score.py", tmp_path / "docs" / "eval" / "prereg-fatia1.md"
    scorer.write_text("RULE = 1\n")
    prereg.write_text("## Light check (x)\n\n**Frozen** rule\n\n## Harness notes\n\nfree text\n")
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "freeze")
    freeze = git("rev-parse", "HEAD")
    assert run.moved_since(freeze, "light", tmp_path) == [] and ps.moved_since_freeze(freeze, tmp_path) == ""
    prereg.write_text(prereg.read_text() + "a result, outside the section\n")
    assert run.moved_since(freeze, "light", tmp_path) == []                         # text outside the frozen section may grow
    prereg.write_text(prereg.read_text().replace("rule", "another rule"))
    scorer.write_text("RULE = 2\n")
    assert len(run.moved_since(freeze, "light", tmp_path)) == 2
    assert "not the one of the freeze commit" in ps.moved_since_freeze(freeze, tmp_path) and ps.moved_since_freeze(None, tmp_path) == "--freeze is required"

