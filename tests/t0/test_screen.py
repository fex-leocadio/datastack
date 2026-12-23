"""Screen text catalog (HQ 2026-11-15 14:15): every ready-made text the person sees, by key, in en, pt and es.

The model no longer translates English text of a skill; what the machine reads (the id, stop codes, commands, paths)
stays fixed in every language, and the generator refuses a catalog that breaks that.
"""
from __future__ import annotations

import pytest
import yaml

from tests.t0.helpers import screen_row
from tools import gen

pytestmark = pytest.mark.t0


@pytest.fixture(scope="module")
def screen() -> dict:
    return gen.load_screen()


def _write(tmp_path, groups: dict):
    p = tmp_path / "screen.yaml"
    p.write_text(yaml.safe_dump({"schema": "datastack.screen/1", "groups": groups}, allow_unicode=True), encoding="utf-8")
    return p


def test_every_entry_has_three_languages_and_the_same_fixed_parts(screen):
    assert set(screen) == {"core", "connect_check", "connect", "ds_connect", "hooks", "investigate", "review", "root", "setup"}
    for group, entries in screen.items():
        for key, langs in entries.items():
            assert set(langs) == {"en", "pt", "es"}, (group, key)


@pytest.mark.parametrize("bad, why", [
    ({"g": {"a.b": {"en": "x", "pt": "y"}}}, "exactly en, pt, es"),
    ({"g": {"a.b": {"en": "x", "pt": "", "es": "z"}}}, "empty"),
    ({"g": {"a.b": {"en": "Approve (<id>)", "pt": "Aprovar", "es": "Aprobar (<id>)"}}}, "fixed parts differ"),
    ({"g": {"a.b": {"en": "run `/ds-connect`", "pt": "rode /ds-connect", "es": "ejecuta `/ds-connect`"}}}, "fixed parts differ"),
    ({"g": {"a.b": {"en": "a | b", "pt": "a", "es": "a"}}}, "'|'"),
])
def test_the_generator_refuses_a_broken_catalog(tmp_path, bad, why):
    with pytest.raises(gen.GenError, match=why.replace("(", r"\(").replace(")", r"\)").replace("|", r"\|")):
        gen.load_screen(_write(tmp_path, bad))


def test_a_key_never_cited_is_refused(screen):
    with pytest.raises(gen.GenError, match="never cited"):
        gen.apply_screen("only `hint.save` here\n<!-- ds:screen investigate -->", screen, "t")
    with pytest.raises(gen.GenError, match="unknown screen group"):
        gen.apply_screen("<!-- ds:screen nope -->", screen, "t")


def test_every_marker_is_rendered_and_no_table_is_left_out(root):
    for path in ("skills/ds-investigate/SKILL.md", "skills/ds-connect/SKILL.md", "skills/ds-connect/references/connect.md", "SKILL.md"):
        text = (root / path).read_text(encoding="utf-8")
        assert "<!-- ds:screen" not in text, path
    connect = (root / "skills/ds-connect/SKILL.md").read_text(encoding="utf-8")
    for group in ("core", "connect_check", "ds_connect"):
        assert f"**Screen text** (`{group}`)" in connect, group
    investigate = (root / "skills/ds-investigate/SKILL.md").read_text(encoding="utf-8")
    for group in ("connect_check", "investigate"):
        assert f"**Screen text** (`{group}`)" in investigate, group
    assert "**Screen text** (`connect`)" in (root / "skills/ds-connect/references/connect.md").read_text(encoding="utf-8")


def test_the_approved_pt_recovery_labels(root):
    connect = (root / "src/references/connect.md").read_text(encoding="utf-8")
    assert screen_row(connect, "recovery.approve")["pt"] == "O bloqueio está errado: escreva as regras de proteção (<id>)"
    assert screen_row(connect, "recovery.question")["pt"].startswith("A proteção automática do Claude Code bloqueou a gravação das regras de segurança do dataStack.")


D96_CORE_RULES = (
    # text by the catalog
    "A text with a key (`approval.approve`) comes from a screen-text table, in the column of that language; "
    "never English from this skill otherwise.",
    # a tool's output never raw on the screen
    "A tool's output, an error or a host message in another language never goes to the screen as it came: "
    "say what happened in one plain sentence in the person's language.",
)


@pytest.mark.parametrize("skill", ["ds-connect"])
def test_the_d96_rules_are_in_the_nucleus_of_every_door(root, skill):
    """D96 (HQ 2026-11-15 14:15): the two core rules that replaced the English sentences pinned in the prose; without
    them the catalog tables are only data the model may ignore."""
    tmpl = (root / "src/core/nucleus.md.tmpl").read_text(encoding="utf-8")
    text = (root / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    for rule in D96_CORE_RULES:
        assert rule in tmpl, rule
        assert rule in text, (skill, rule)
