"""T0: the decision ids (`D` plus a number, as in D62) in a generated SKILL.md never go up (environment pause, 2026-11-24).

Rule given by the HQ on 2026-11-24, in two counts:

1. What the skill itself brings: every id of the generated SKILL.md that is outside the three blocks below. That is the
   text of `skills/<name>/SKILL.md.tmpl` plus the blocks that only this skill asks for (the x-ray contract, its screen
   table). A skill carries at most what it carried that day, and a skill that is not in the table starts at zero.
2. What the generator puts in every skill (the core, the checklist and the connection check): one ceiling for the three
   together, the count of that day. Taking the ids out of the core is work for a Skill-Diet.

Lower a number here when ids go away; never raise one."""
import re

import pytest

from tools import gen

pytestmark = pytest.mark.t0

DECISION_ID = re.compile(r"\bD[0-9]+\b")

# The three blocks every skill gets from the generator, on 2026-11-24: core 18, checklist 0, connection check 9.
SHARED_CEILING = 27
SHORT_CEILING = 13        # the short core (4) and the connection check (9), on 2026-12-08

# Occurrences outside those blocks in skills/<name>/SKILL.md on 2026-11-24 (the references/ files are not counted).
OWN_CEILING = {
    "ds-connect": 2,        # both in the template
}


def count_ids(text: str) -> int:
    return len(DECISION_ID.findall(text))


def shared_blocks() -> dict[str, str]:
    """Marker in the template -> the text the generator puts there, the same for every skill."""
    cases = gen.gates.load_cases(gen.gates.CASES_PATH)
    eyes_text = gen.render_eyes((gen.REFERENCES / "eyes.md").read_text(encoding="utf-8"))
    return {
        "<!-- ds:nucleus -->": gen.render_nucleus(cases, eyes_text),
        "<!-- ds:checklist -->": (gen.CORE / "checklist.md").read_text(encoding="utf-8"),
        "<!-- ds:core -->": gen.render_core(cases),
        "<!-- ds:connect -->": gen.render_connect_check(cases),
    }


def own_ids(generated: str, template: str, blocks: dict[str, str]) -> int:
    """Ids of the generated skill that did not come from a shared block the template asks for."""
    return count_ids(generated) - sum(count_ids(text) for marker, text in blocks.items() if marker in template)


def problem(name: str, generated: str, template: str, blocks: dict[str, str]) -> str | None:
    n, ceiling = own_ids(generated, template, blocks), OWN_CEILING.get(name, 0)
    if n <= ceiling:
        return None
    in_template = count_ids(template)
    return (f"{name}/SKILL.md brings {n} decision ids of its own, above its ceiling of {ceiling} "
            f"({'a skill not in the table starts at zero' if name not in OWN_CEILING else 'the count of 2026-11-24'}). "
            f"{in_template} are in SKILL.md.tmpl and {n - in_template} come from blocks only this skill asks for; "
            f"the core, the checklist and the connection check are not in this count.")


def test_the_blocks_every_skill_gets_carry_no_more_decision_ids_than_the_ceiling():
    counts = {marker: count_ids(text) for marker, text in shared_blocks().items()}
    # No skill gets the two cores: the generator refuses a template with both (2026-12-08). So the ceiling is on what
    # one skill carries: the old core with its checklist, or the short core, each with the connection check.
    old = counts["<!-- ds:nucleus -->"] + counts["<!-- ds:checklist -->"] + counts["<!-- ds:connect -->"]
    short = counts["<!-- ds:core -->"] + counts["<!-- ds:connect -->"]
    assert old <= SHARED_CEILING, f"the old core, its checklist and the connection check carry {old} decision ids, above {SHARED_CEILING}: {counts}"
    assert short <= SHORT_CEILING, f"the short core and the connection check carry {short} decision ids, above {SHORT_CEILING}: {counts}"


def test_no_skill_brings_more_decision_ids_of_its_own_than_its_ceiling():
    names = gen.package_skills(gen.SKILLS)
    assert set(OWN_CEILING) <= set(names), "a skill of the table no longer exists: drop its row"
    blocks = shared_blocks()
    problems = []
    for name in names:
        generated = (gen.SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        template = (gen.SKILLS / name / "SKILL.md.tmpl").read_text(encoding="utf-8")
        problems.append(problem(name, generated, template, blocks))
    assert [p for p in problems if p] == []


@pytest.mark.parametrize("text, n", [
    ("as D62 says, amended by D65 (D62 item 3)", 3),      # occurrences, not distinct ids
    ("FD14, WS12, N8, R22 and A11 are not decisions", 0),
    ("D9+ and D1–D76", 3),
    ("the D of DuckDB, UUID4, md5", 0),
])
def test_what_counts_as_a_decision_id(text, n):
    assert count_ids(text) == n


FAKE_BLOCKS = {"<!-- ds:nucleus -->": "core rule (D15, D17)", "<!-- ds:checklist -->": "no id", "<!-- ds:connect -->": "check (D90)"}


def test_only_the_shared_blocks_a_template_asks_for_are_taken_out():
    with_connect = "<!-- ds:nucleus -->\n<!-- ds:connect -->\nbody (D4)\n<!-- ds:checklist -->"
    without_connect = "<!-- ds:nucleus -->\nbody (D4)\n<!-- ds:checklist -->"
    assert own_ids("core rule (D15, D17) check (D90) body (D4) no id", with_connect, FAKE_BLOCKS) == 1
    assert own_ids("core rule (D15, D17) body (D4) no id", without_connect, FAKE_BLOCKS) == 1


def test_a_skill_at_its_ceiling_passes_and_one_more_id_fails():
    template = "<!-- ds:nucleus -->\n" + " ".join(["D1"] * OWN_CEILING["ds-connect"])
    at = "core rule (D15, D17) " + " ".join(["D1"] * OWN_CEILING["ds-connect"])
    assert problem("ds-connect", at, template, FAKE_BLOCKS) is None
    assert "above its ceiling of 2" in problem("ds-connect", at + " D2", template + " D2", FAKE_BLOCKS)


def test_a_new_skill_starts_at_zero_and_the_shared_blocks_do_not_count_against_it():
    template = "<!-- ds:nucleus -->\n<!-- ds:connect -->\nbody\n<!-- ds:checklist -->"
    generated = "core rule (D15, D17) check (D90) body no id"
    assert problem("ds-new-door", generated, template, FAKE_BLOCKS) is None
    msg = problem("ds-new-door", generated + " as D4 says", template + " as D4 says", FAKE_BLOCKS)
    assert "brings 1 decision ids of its own, above its ceiling of 0" in msg and "starts at zero" in msg and "1 are in SKILL.md.tmpl and 0 come from blocks" in msg
