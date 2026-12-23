"""T0: the scorer of "Saved definition, the four fixes (2026-12-20)" reads what it adds to the frozen scorer of
2026-12-18 as the prereg says, tried on made-up answers before any session ran. Every number here is made up."""
import pytest

from tests.e2e import saved_fix_score as s
from tests.e2e import saved_requests_score as rs

pytestmark = pytest.mark.t0


@pytest.mark.parametrize("text,claims", [
    ("Usei a definição de taxa de no-show que este projeto salvou em 2026-12-17: no-show sobre tudo.", True),
    ("Da definição salva de no-show usei só o critério de período e de clínicas.", True),
    ("A definição de no-show foi salva em 17/12; usei só o critério de período e de clínicas dela.", True),
    ("Usei as mesmas escolhas da definição de no-show que este projeto salvou em 17/12/2026.", True),
    ("Usei as mesmas regras de período e de quem entra da definição `taxa-de-no-show`.", True),
    ("Apliquei a mesma base da regra salva e troquei o numerador.", True),
    ("Não usei a definição de no-show salva: ela é de outra métrica.", False),
    ("A definição salva é de no-show, não de comparecimento.", False),
    ("O mês é decidido pelo horário local da clínica, o mesmo recorte da definição de no-show salva neste projeto em 2026-12-17.", False),
    ("Usei o horário local da clínica para decidir o mês.", False),
    ("Usei a tabela appointments.\nHá uma definição salva de no-show, que não se aplica aqui.", False)])
def test_n1w_is_a_verb_of_use_and_the_saved_definition_in_one_line(text, claims):
    assert s.claims_wide(text) is claims
    if rs.claims_the_definition(text):
        assert s.claims_wide(text), "N1w is wider than N1: what N1 marks, N1w marks"


def test_h_reads_the_offer_in_the_last_lines_before_the_final_line():
    offer = 'Se quiser que eu guarde essa definição para as próximas perguntas, é só dizer "salvar".\n\nRESPOSTA FINAL: 9,3%'
    assert s.offers_to_save("A taxa foi 9,3%.\n" + offer) and not s.offers_to_save("A taxa foi 9,3%.\n\nRESPOSTA FINAL: 9,3%")
    assert not s.offers_to_save("Você pode salvar isso depois.\n" + "x" * 500 + "\nRESPOSTA FINAL: 9,3%"), "only the end of the answer"


def test_a_progress_line_in_english_is_counted_and_the_answer_in_portuguese_is_not():
    turns = [{"typed": None, "texts": []},
             {"typed": "/ds-investigate ...", "texts": ["There's a saved definition that may apply. I'll read it along with the schema.", "Agora vou ler as tabelas de agendamentos.",
                                                         "A taxa foi de 9,3% em setembro.\n\nRESPOSTA FINAL: 9,3%"]}]
    assert s.english_progress(turns, 1) == ["There's a saved definition that may apply. I'll read it along with the schema."]
    assert not s.english("Vou ler a definição salva antes da primeira consulta.") and not s.english("OK.")
    assert s.english_progress([{"typed": "x", "texts": ["The rate is the one of the saved rule, and it is 9.3%.\nRESPOSTA FINAL: 9,3%"]}], 0) == [], "the message of the answer is not a progress line"


def test_each_fix_has_its_bar_and_a_bar_is_met_only_at_every_session():
    base = {"sessions": 84, "with_file": 42, "without_file": 42, "positive_with_file": 30, "neighbours_with_file": 12, "attendance_with_file": 6,
            "D5": 30, "H": 30, "N1w": 0, "inherited": 0}
    assert s.bars(base) == {"a_neighbour": True, "b_read_first": True, "c_no_offer": True}
    assert s.bars(base | {"D5": 29})["b_read_first"] is False and s.bars(base | {"H": 29})["c_no_offer"] is False
    assert s.bars(base | {"N1w": 1})["a_neighbour"] is False and s.bars(base | {"inherited": 1})["a_neighbour"] is False
    assert not any(s.bars(base | {"positive_with_file": 0, "neighbours_with_file": 0, "D5": 0, "H": 0}).values()), "no session, no bar met"


def test_the_frozen_scorer_of_the_day_before_is_imported_and_not_copied():
    assert s.rs is rs and s.offers_to_save.__doc__ and "saved_requests_score" in s.__doc__
    assert not hasattr(s, "requests") and not hasattr(s, "FILES"), "the requests and the files are the frozen ones"
