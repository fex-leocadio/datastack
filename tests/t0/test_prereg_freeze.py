"""T0: what the preregistration declares frozen is the text and the scorer that were frozen.

The development history is private, so a reader of the public repository cannot compare the frozen sections with the
commits that froze them. In its place the prereg prints a SHA-256 for each frozen part ("What is frozen, and how to
check it"), `tools/frozen_hash.py` computes them from the tree, and the constants below are the same numbers:
a change to a frozen section or to the scorer has to change this file too, where a review sees it.

Never update a constant to make this test pass. A frozen section does not change; a new measurement is a new section."""
import pytest

from tests.e2e import pilot_sessions as run
from tools import frozen_hash

pytestmark = pytest.mark.t0

FROZEN = {
    "pilot": "19e23d9571469025fcea0265b8cf1fc143ce5b60a166ac1f0b6d105b571b6d93",    # 2026-12-07, with Amendment 1
    "light": "024fe2d6bc18034312f82c223f178f959b81351bb8660e08eb3d0a76b2f9620d",    # 2026-12-08
    "scorer": "c468bbdbaa903d63f65384e5584548c3be77cf3ff10e182d7fb87f3847efa2f8",   # 2026-12-08, with the light check
    "saved": "6504fa7a15afa50be5b91c027c35bf356dece4f3a988c858d59eb4f5684c926c",     # 2026-12-17
    "saved_scorer": "8a271ebd00ad78e67277a7497e3ff1601ec31e17bd0f6d36b3025282c4c23e97",   # 2026-12-17, with "Saved definition"
    "requests": "f1cc2a4082a6c2c3922f98359ff615a4ae0d4d85dedd080ee219db864db69201",     # 2026-12-18
    "requests_scorer": "e1b1b24aec8fd112a809050209e345f9127a821e944e23dfd70533069813004a",   # 2026-12-18, with "Saved definition, more requests"
    "review": "fbe9055a7426e8f3aa1968a4608dc0131c20b8c6cfdcd0e21f3513085d0322a6",     # 2026-12-20
    "review_scorer": "48be14546d30e1cf720d31583efb1b9ee8c205a93e1da100efcfcd5e6bfa9fe5",   # 2026-12-20, with "Review of a change"
    "fixes": "a5d2813042f0cd264dfc2d5a71772802f7cb9603580b2d2ab74b26c087cea78f",     # 2026-12-20
    "fixes_scorer": "73ac5e6eb2b77930070d6c641487d7d34b4b99d9012fd2b734e48864aae882b5",   # 2026-12-20, with "Saved definition, the four fixes"
}


def test_the_frozen_sections_and_the_scorer_are_the_ones_that_were_frozen():
    assert frozen_hash.frozen() == FROZEN


def test_the_prereg_prints_the_same_hashes(root):
    text = (root / "docs" / "eval" / "prereg-fatia1.md").read_text(encoding="utf-8")
    table = text.split("## What is frozen, and how to check it")[1].split("\n## ")[0]
    for name, value in FROZEN.items():
        assert table.count(f"`{value}`") == 1, name
    assert "The development history of dataStack is private" in table


def test_the_tool_reads_the_sections_as_the_robot_does(root):
    """One definition of where a frozen section starts and ends: the tool's is the robot's (`pilot_sessions.section_of`)."""
    text = (root / "docs" / "eval" / "prereg-fatia1.md").read_text(encoding="utf-8")
    assert frozen_hash.section(text, "## Light check") == run.section_of(text, "light") != ""
    assert frozen_hash.section(text, "## Utility pilot") == run.section_of(text, "pilot") != ""


def test_a_changed_word_in_a_frozen_section_or_in_the_scorer_changes_its_hash(tmp_path, root):
    for rel in ("docs/eval/prereg-fatia1.md", "tests/e2e/pilot_score.py", "tests/e2e/saved_score.py", "tests/e2e/saved_requests_score.py", "tests/e2e/review_score.py", "tests/e2e/saved_fix_score.py"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes((root / rel).read_bytes())
    assert frozen_hash.frozen(tmp_path) == FROZEN
    prereg = tmp_path / "docs" / "eval" / "prereg-fatia1.md"
    original = prereg.read_text(encoding="utf-8")
    prereg.write_text(original + "\n## A later section\n\nOutside the frozen ones.\n", encoding="utf-8")
    assert frozen_hash.frozen(tmp_path) == FROZEN, "text outside the frozen sections may grow (a new section, under its own heading)"
    prereg.write_text(original.replace("at most 1 time fewer", "at most 2 times fewer"), encoding="utf-8")
    assert frozen_hash.frozen(tmp_path)["light"] != FROZEN["light"] and frozen_hash.frozen(tmp_path)["pilot"] == FROZEN["pilot"]
    prereg.write_text(original.replace("at least 5 times more than solo", "at least 4 times more than solo"), encoding="utf-8")
    assert frozen_hash.frozen(tmp_path)["pilot"] != FROZEN["pilot"]
    prereg.write_text(original, encoding="utf-8")
    scorer = tmp_path / "tests" / "e2e" / "pilot_score.py"
    scorer.write_text(scorer.read_text(encoding="utf-8").replace("FLOOR_SLACK = 1", "FLOOR_SLACK = 2"), encoding="utf-8")
    assert frozen_hash.frozen(tmp_path)["scorer"] != FROZEN["scorer"]
    prereg.write_text(original.replace("within 0.30 percentage point", "within 0.50 percentage point"), encoding="utf-8")
    moved = frozen_hash.frozen(tmp_path)
    assert moved["saved"] != FROZEN["saved"] and moved["light"] == FROZEN["light"] and moved["pilot"] == FROZEN["pilot"]
    saved_scorer = tmp_path / "tests" / "e2e" / "saved_score.py"
    saved_scorer.write_text(saved_scorer.read_text(encoding="utf-8").replace("BAND_PP = 0.30", "BAND_PP = 0.50"), encoding="utf-8")
    assert frozen_hash.frozen(tmp_path)["saved_scorer"] != FROZEN["saved_scorer"]
    saved_scorer.write_text(saved_scorer.read_text(encoding="utf-8").replace("BAND_PP = 0.50", "BAND_PP = 0.30"), encoding="utf-8")
    prereg.write_text(original.replace("and not after `não`", "and not after `nunca`"), encoding="utf-8")
    moved = frozen_hash.frozen(tmp_path)
    assert moved["requests"] != FROZEN["requests"] and moved["saved"] == FROZEN["saved"] and moved["requests_scorer"] == FROZEN["requests_scorer"]
    requests_scorer = tmp_path / "tests" / "e2e" / "saved_requests_score.py"
    requests_scorer.write_text(requests_scorer.read_text(encoding="utf-8").replace("SEED = 20261218", "SEED = 20261219"), encoding="utf-8")
    assert frozen_hash.frozen(tmp_path)["requests_scorer"] != FROZEN["requests_scorer"]
    prereg.write_text(original.replace("within 0.06 percentage point", "within 0.60 percentage point"), encoding="utf-8")
    moved = frozen_hash.frozen(tmp_path)
    assert moved["review"] != FROZEN["review"] and moved["requests"] == FROZEN["requests"] and moved["review_scorer"] == FROZEN["review_scorer"]
    review_scorer = tmp_path / "tests" / "e2e" / "review_score.py"
    review_scorer.write_text(review_scorer.read_text(encoding="utf-8").replace("RATE_BAND = 0.06", "RATE_BAND = 0.60"), encoding="utf-8")
    assert frozen_hash.frozen(tmp_path)["review_scorer"] != FROZEN["review_scorer"]
    prereg.write_text(original.replace("H in 30 of those 30", "H in 29 of those 30"), encoding="utf-8")
    moved = frozen_hash.frozen(tmp_path)
    assert moved["fixes"] != FROZEN["fixes"] and moved["review"] == FROZEN["review"] and moved["fixes_scorer"] == FROZEN["fixes_scorer"]
    fixes_scorer = tmp_path / "tests" / "e2e" / "saved_fix_score.py"
    fixes_scorer.write_text(fixes_scorer.read_text(encoding="utf-8").replace("[-400:]", "[-500:]"), encoding="utf-8")
    assert frozen_hash.frozen(tmp_path)["fixes_scorer"] != FROZEN["fixes_scorer"]
