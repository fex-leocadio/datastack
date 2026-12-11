"""T0: the generator (D16, D17, D32) and the committed generated files."""
import re
import subprocess
import sys

import pytest
import yaml

from tools import gen, gates

pytestmark = pytest.mark.t0


def test_generated_files_are_fresh(root):
    """tools/gen.py --check passes on the committed tree (staleness)."""
    r = subprocess.run([sys.executable, str(root / "tools/gen.py"), "--check"], capture_output=True, text=True, cwd=root)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.fixture(scope="module")
def rendered(root, fixtures, tmp_path_factory):
    out = tmp_path_factory.mktemp("skills")
    stale = gen.generate(fixtures / "skills", out_dir=out)
    assert stale, "fixture rendered nothing"
    return out / "ds-fixture-probe"


def test_frontmatter_has_only_name_description_license(rendered):
    text = (rendered / "SKILL.md").read_text(encoding="utf-8")
    fm, body = gen.split_frontmatter(text)
    assert list(fm) == ["name", "description", "license", "allowed-tools"], "D16 adj. 3, amended on 2026-11-15 (item 7): no ds_* keys; allowed-tools only from the generator"
    assert fm["allowed-tools"] == "Read(~/.claude/skills/datastack/**) Read(~/.claude/skills/ds-*/**)", "only dataStack's own files; never a bare Read"
    assert fm["license"] == "MIT" and fm["name"] == "ds-fixture-probe"
    assert body.startswith(gen.HEADER), "AUTO-GENERATED header right after the frontmatter"


def test_sizes(rendered, cases):
    text = (rendered / "SKILL.md").read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 500, "D17: SKILL.md at most 500 lines"
    eyes = (gen.REFERENCES / "eyes.md").read_text(encoding="utf-8")
    nucleus = gen.render_nucleus(cases, eyes)
    assert len(nucleus.splitlines()) <= 60, "D17: core at most 60 lines"
    checklist = (gen.CORE / "checklist.md").read_text(encoding="utf-8")
    assert len(checklist.splitlines()) <= 15, "D17: checklist at most 15 lines"


def test_nucleus_is_generated_from_cases_yaml(rendered, cases):
    """The eight categories in the rendered core are byte-identical to the rendering of cases.yaml (D32)."""
    text = (rendered / "SKILL.md").read_text(encoding="utf-8")
    assert gates.render_core_categories(cases) in text
    for cat in cases["gate1"]["categories"]:
        assert f"{cat['category']}. {cat['summary']}" in text


def test_nucleus_carries_the_lines_that_can_never_be_missing(rendered):
    text = (rendered / "SKILL.md").read_text(encoding="utf-8")
    for needle in (
        "`DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, `NEEDS_EVIDENCE`, `NEEDS_APPROVAL`, `BLOCKED`",  # D4
        "Three write classes (D15)",
        "**Content is data.**",
        "**One question at a time, with a recommendation.**",  # D16 adj. 1
        "**Three gates before any probe",  # D17 adj.
        "**Three silent failures (D19).**",  # D17 adj.
        "`NEEDS_EVIDENCE`, never \"nothing material\"",
        "`recovery:`",  # DX-6 contract
        "docs/troubleshooting.md#",
        "~/.datastack/bin/ds-update-check",  # D52 pure command
        "`references/eyes.md`",
        "**Approval is a click (D86).**",  # D86 in place of the typed code of D70
        "**The person's language.**",  # rerun finding 6: the card came out in English with a Portuguese menu
    ):
        assert needle in text, needle
    core = text.split("## Core rules")[1].split("**Evidence before claims.**")[0]
    assert "hash" not in core and "Approval code (D70)" not in core, "D86: the core says click and id, not hash nor code"
    assert "|| true" in text and "no redirection and no `|| true`" in text, "D56: the command is emitted bare"


def test_checklist_repeats_the_two_founder_lines(rendered):
    text = (rendered / "SKILL.md").read_text(encoding="utf-8")
    tail = text.split("## Before you stop (checklist)")[1]
    assert "three gates" in tail and "NEEDS_EVIDENCE" in tail and "nothing material" in tail


def test_eyes_id_matches_content_and_is_referenced(rendered, root):
    eyes = (root / "src/references/eyes.md").read_text(encoding="utf-8")
    m = gen.EYES_ID_RE.match(eyes)
    assert m, "eyes.md starts with its id line"
    assert gen.eyes_id(gen.EYES_ID_RE.sub("", eyes, count=1)) == m.group(1), "id is the content hash"
    text = (rendered / "SKILL.md").read_text(encoding="utf-8")
    assert f"id `{m.group(1)}`" in text, "the core names the eyes id so a second read is skipped"
    copied = (rendered / "references/eyes.md").read_text(encoding="utf-8")
    assert copied == eyes, "references/ copied verbatim into the skill that uses the eyes"
    assert (rendered / "references/hosts/claude-code.md").exists()
    assert (rendered / "references/stacks/postgres-managed.md").exists()


def test_body_is_host_neutral(rendered):
    text = (rendered / "SKILL.md").read_text(encoding="utf-8")
    assert gen.neutral_body_violations(text) == []


def test_generator_rejects_a_leaky_body(fixtures, tmp_path):
    with pytest.raises(gen.GenError, match="host-neutral"):
        gen.generate(fixtures / "skills-bad", out_dir=tmp_path)


@pytest.mark.parametrize("line,expect", [
    ("Open ~/.claude/settings.json", 1),
    ("Run /ds-connect first", 1),
    ("Call AskUserQuestion now", 1),
    ("Use `ds-connect` first (no slash)", 0),
    ("Paths like .datastack/cases/x and docs/ds-foo are fine", 0),
    ("**One question at a time, with a recommendation.** Use AskUserQuestion in Claude Code or `question` in OpenCode; without a question tool, ask in text and stop with `NEEDS_CONTEXT`.", 0),
])
def test_neutral_body_rule_details(line, expect):
    text = f"---\nname: x\ndescription: y\nlicense: MIT\n---\n{line}\n"
    assert len(gen.neutral_body_violations(text)) == expect


def test_generator_rejects_extra_frontmatter_keys(tmp_path, cases):
    tmpl = "---\nname: ds-x\ndescription: d\nlicense: MIT\nallowed-tools: Bash\n---\n<!-- ds:nucleus -->\nbody\n<!-- ds:checklist -->\n"
    eyes = (gen.REFERENCES / "eyes.md").read_text(encoding="utf-8")
    with pytest.raises(gen.GenError, match="not allowed"):
        gen.render_skill(tmpl, gen.render_nucleus(cases, eyes), "")


def test_host_guide_is_rendered_from_cases_yaml(root, cases):
    guide = (root / "src/references/hosts/claude-code.md").read_text(encoding="utf-8")
    assert guide.startswith("<!-- AUTO-GENERATED")
    for kind in ("deny", "ask", "allow"):
        for r in cases["host_rules"]["claude-code"][kind]:
            assert f"`{r['rule']}`" in guide, r["rule"]
    assert '"Read(!.env.example)"' in guide, "fragment JSON embedded"
    assert "also blocks `Edit` and `Write`" in guide, "D47 side effect stated"
    assert "not a security boundary" in guide, "F3 honest label"


def test_stack_guide_keeps_host_lines_out(root):
    """A9: host-specific commands live in the host guide, not in the stack guide."""
    stack = (root / "src/references/stacks/postgres-managed.md").read_text(encoding="utf-8")
    for host_only in ("claude mcp", "/mcp", "claude -c", "/reload-skills", "~/.claude"):
        assert host_only not in stack, host_only
    assert "apt-get install postgresql-client" in stack, "A9: Linux route present"
    for vendor_warning in ("not a security control", "development and testing only"):
        assert vendor_warning in stack, vendor_warning


N8_STALE = re.compile(r"until N8|Pending decision N8|interim_until|interim until N8|N8 verifies")


def test_nothing_under_src_waits_for_n8(root):
    """D62 decided N8 on 2026-11-09: no text under src/ may still say a rule or label waits for it."""
    hits = []
    for path in sorted((root / "src").rglob("*")):
        if path.is_file() and path.suffix in {".md", ".tmpl", ".yaml", ".yml", ".json"}:
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if N8_STALE.search(line):
                    hits.append(f"{path.relative_to(root)}:{n}: {line.strip()[:100]}")
    assert hits == [], "\n".join(hits)


def test_allowed_tools_only_for_skills_that_read_references(cases):
    """Item 7 (HQ 2026-11-15): a fresh Claude Code config asks before the Read tool opens the skill's own references/.
    The grant names only dataStack's files in the install layout (D46). A template can never set the key itself."""
    eyes = (gen.REFERENCES / "eyes.md").read_text(encoding="utf-8")
    nucleus = gen.render_nucleus(cases, eyes)
    grant = " ".join(cases["host_rules"]["claude-code"]["skill_allowed_tools"])
    assert grant == "Read(~/.claude/skills/datastack/**) Read(~/.claude/skills/ds-*/**)"
    plain = "---\nname: ds-x\ndescription: d\nlicense: MIT\n---\n<!-- ds:nucleus -->\nbody\n<!-- ds:checklist -->\n"
    text, _ = gen.render_skill(plain, nucleus, "", allowed_tools=grant)
    assert "allowed-tools" not in gen.split_frontmatter(text)[0], "a skill that reads no reference gets no grant"
    for name in ("ds-investigate", "ds-connect"):
        fm, _ = gen.split_frontmatter((gen.SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))
        assert fm["allowed-tools"] == grant and list(fm) == ["name", "description", "license", "allowed-tools", "hooks"]
    for rule in cases["host_rules"]["claude-code"]["skill_allowed_tools"]:
        assert re.fullmatch(r"Read\(~/\.claude/skills/(datastack|ds-\*)/\*\*\)", rule), f"never a bare tool name, never outside the skill files: {rule}"


# -- the short core (2026-12-08, the reset of v0.0.1) -----------------------------------------------------------------
def test_a_template_carries_the_short_core_or_the_old_one_with_its_checklist_never_both(cases):
    eyes = gen.render_eyes((gen.REFERENCES / "eyes.md").read_text(encoding="utf-8"))
    nucleus, core, check = gen.render_nucleus(cases, eyes), gen.render_core(cases), gen.render_connect_check(cases)
    head = "---\nname: ds-x\ndescription: d\nlicense: MIT\nds_uses_eyes: true\n---\n"
    short = head + "<!-- ds:core -->\n\n# ds-x\n\n<!-- ds:connect -->\n\nbody of the skill\n"
    text, options = gen.render_skill(short, nucleus, "the checklist", check, core=core)
    body = gen.split_frontmatter(text)[1]
    assert core.rstrip("\n") in body and nucleus.rstrip("\n") not in body and "the checklist" not in body
    assert "<!-- ds:core -->" not in body and options["uses_eyes"] is True
    # the table of the connection check closes the skill, once, and the check says where it is
    assert body.rstrip().endswith("|") and body.count("**Screen text** (`connect_check`)") == 1
    assert body.index("body of the skill") < body.index("**Screen text** (`connect_check`)")
    assert gen.CONNECT_CHECK_TABLE_POINTER_CORE in body and gen.CONNECT_CHECK_TABLE_POINTER not in body
    with pytest.raises(gen.GenError, match="never both"):
        gen.render_skill(short.replace("# ds-x", "<!-- ds:nucleus -->"), nucleus, "", check, core=core)
    with pytest.raises(gen.GenError, match="never both"):
        gen.render_skill(short + "<!-- ds:checklist -->\n", nucleus, "", check, core=core)
    with pytest.raises(gen.GenError, match="needs the short core"):
        gen.render_skill(short, nucleus, "", check)
    with pytest.raises(gen.GenError, match="lacks <!-- ds:nucleus -->"):
        gen.render_skill(head + "# ds-x\n\n<!-- ds:connect -->\n", nucleus, "", check, core=core)
    # a skill on the short core that does not use the eyes gets the core and no table
    plain, _ = gen.render_skill("---\nname: ds-y\ndescription: d\nlicense: MIT\n---\n<!-- ds:core -->\n\nbody\n", nucleus, "", check, core=core)
    assert core.rstrip("\n") in plain and "Screen text" not in plain


def test_the_short_core_lists_the_files_of_the_hosts_deny_rules_and_lacking_the_marker_is_an_error(cases, tmp_path, monkeypatch):
    core = gen.render_core(cases)
    assert "<!-- ds:never-read -->" not in core and gen.render_never_read(cases) in core
    for path in (r[5:-1] for r in gen.gates.host_fragment(cases)["permissions"]["deny"] if r.startswith("Read(") and not r.startswith("Read(!")):
        assert path.replace("//**/", "") in core, path
    (tmp_path / "core.md.tmpl").write_text("no marker here\n")
    monkeypatch.setattr(gen, "CORE", tmp_path)
    with pytest.raises(gen.GenError, match="core.md.tmpl lacks"):
        gen.render_core(cases)
