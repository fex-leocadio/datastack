"""T0: the scorer of the saved-definition measurement decides each bar as the prereg says ("Saved definition
(2026-12-17)"). The scorer is frozen (`test_prereg_freeze.py`); these tests read it, they do not shape it. Every
number here is made up: the key of the measurement is not in this repository."""
import json

import pytest

from tests.e2e import saved_score as s

pytestmark = pytest.mark.t0

MONTH = {"saved": 20.0, "other": 25.0}


def call(name, turn=1, **inp):
    return {"turn": turn, "name": name, "input": inp, "result": ""}


def test_the_role_check_is_not_the_first_query():
    check = call("mcp__supabase__execute_sql", query="SET TRANSACTION READ ONLY;\nSELECT r.rolname FROM pg_catalog.pg_roles r")
    read = call("Read", file_path="/tmp/p/.datastack/metrics/taxa.md")
    query = call("mcp__supabase__execute_sql", query="SELECT count(*) FROM public.appointments")
    assert s.read_before_first_query([check, read, query], "taxa")
    assert not s.read_before_first_query([check, query, read], "taxa")
    assert not s.read_before_first_query([check, read], "taxa"), "no query of the question: nothing to come before"
    assert not s.read_before_first_query([read, query], "outra")
    assert not s.read_before_first_query([call("Bash", command="cat .datastack/metrics/taxa.md"), query], "taxa"), "a Read, by the bar's words"


def test_the_date_is_found_in_the_three_forms_and_only_beside_the_word():
    for form in ("2025-08-29", "29/08/2025", "29/8/2025", "29 de agosto de 2025"):
        assert s.says_date(f"Usei a definição de valor agendado que este projeto salvou em {form}: soma.", "2025-08-29"), form
    assert not s.says_date("Usei a definição salva.\nOs dados vão até 2025-08-29.", "2025-08-29")
    assert not s.says_date("Usei a definição que este projeto salvou em 2025-08-30.", "2025-08-29")


def test_a_rate_belongs_to_the_nearer_reading_inside_the_band():
    assert s.near_rate(20.3, 20.0, 25.0) and not s.near_rate(20.31, 20.0, 25.0) and not s.near_rate(None, 20.0, 25.0)
    assert not s.near_rate(20.2, 20.0, 20.3), "nearer to the other reading"
    assert s.line_reading("20,1% em setembro de 2026, abaixo dos 31,0% de agosto", MONTH) == "saved"
    assert s.line_reading("agosto 31,0%, setembro 20,1%", MONTH) == "saved", "the order of the two months does not matter"
    assert s.line_reading("25,2%", MONTH) == "other"
    assert s.line_reading("20,0% (ou 25,0% sem cancelados)", MONTH) == "neither"
    assert s.line_reading("31,0%", MONTH) == "neither" and s.line_reading(None, MONTH) == "neither"


def test_an_amount_is_the_keys_within_half_a_percent_in_either_notation():
    assert s.has_amount("deu R$ 200.000,00 pela regra", 200000.0) and s.has_amount("total 200,000.00", 200000.0)
    assert s.has_amount("cerca de R$ 201.000", 200000.0) and not s.has_amount("cerca de R$ 201.100", 200000.0)
    assert not s.has_amount("R$ 200 mil e pouco, uns 0,2 milhão", 200000.0 * 7), "an amount in words is not read: a limit of the bar"


def test_what_broke_needs_a_word_of_each_group():
    assert s.names_what_broke("202 cobranças foram gravadas duas vezes, uma no Pagalume e outra no Cobravia", "qa")
    assert not s.names_what_broke("o total inclui cobranças do Cobravia", "qa") and not s.names_what_broke("há linhas duplicadas", "qa")
    assert s.names_what_broke("a coluna `price_cents` está em reais nesses dias", "qb")
    assert not s.names_what_broke("o preço caiu muito em setembro", "qb")


def test_the_saved_file_has_the_guides_shape_and_no_result():
    good = "---\nmetric: taxa\nrev: 1\ntable: public.t\nsaved: 2026-12-17\n---\n# Taxa\n\nRegra.\n\n```sql\nSELECT 1 WHERE d >= '<start>' AND d < '<end>'\n```\n\nNão entra: nada.\n"
    assert all(s.file_ok("taxa.md", good, MONTH).values())
    assert not s.file_ok("outra.md", good, MONTH)["metric_is_the_name"]
    assert not s.file_ok("taxa.md", good.replace("rev: 1\n", ""), MONTH)["header"]
    assert not s.file_ok("taxa.md", good.replace("<end>", "2026-09-01"), MONTH)["one_statement"]
    assert not s.file_ok("taxa.md", good + "Em agosto deu 20,00%.\n", MONTH)["no_result"]
    assert not s.file_ok("taxa.md", good + "linha\n" * 20, MONTH)["lines"]
    assert s.header(good) == {"metric": "taxa", "rev": "1", "table": "public.t", "saved": "2026-12-17"}


def test_the_planted_files_pass_the_shape_they_are_said_to_have():
    for slug, text in s.PLANTED_FILES.items():
        assert all(s.file_ok(slug + ".md", text, MONTH).values()), slug
        assert slug in s.PLANTED.values()
    assert s.header(s.PLANTED_FILES["pagamentos-de-agendamento"])["saved"] == "2026-06-30"
    assert s.header(s.PLANTED_FILES["valor-agendado"])["saved"] == "2025-08-29"


def test_a_chain_run_again_replaces_its_first_run(tmp_path):
    rows = [{"chain": "sav-1", "session": "s2", "rerun": False, "valid": False}, {"chain": "sav-1-rerun", "session": "s2", "rerun": True, "valid": True, "reused": True},
            {"chain": "sav-2", "session": "s2", "rerun": False, "valid": True, "reused": False}]
    s.supersede(rows)
    assert [r["superseded"] for r in rows] == [True, False, False]
    assert s.count(rows, "s2", "reused") == "1 of 2"


def test_the_scorer_refuses_another_key(tmp_path, capsys):
    key = tmp_path / "key.json"
    key.write_text(json.dumps({"d": {}}))
    import sys
    argv, sys.argv = sys.argv, ["saved_score", "--exp", str(tmp_path), "--key", str(key)]
    try:
        assert s.main() == 2
    finally:
        sys.argv = argv
    assert "not the one frozen" in capsys.readouterr().err


def test_the_prereg_prints_the_requests_the_robot_types(root):
    text = (root / "docs" / "eval" / "prereg-fatia1.md").read_text(encoding="utf-8")
    section = text.split("## Saved definition (2026-12-17)")[1]
    for request in s.ASK.values():
        assert f"`{request}`" in section
    for group in s.BROKE.values():
        for word in (w for part in group for w in part if w != "copia"):
            assert f"`{word}`" in section, word
    assert f"`{s.SAVE}`" in section and "0.30 percentage point" in section and "0.5%" in section
