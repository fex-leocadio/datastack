"""T0: `hooks` in a template's frontmatter and the rendering per host (D102, D123; E2 of the ds-investigate session).

Claude Code gets the hooks; Codex and OpenCode run none, so their rendering drops the key and opens with the safety
sentence of the catalog. A template without hooks renders exactly as before."""
import shutil
import sys

import pytest
import yaml

from tests.t0.helpers import make_checkout, run, screen_row, setup_args, setup_dirs
from tools import gen

pytestmark = pytest.mark.t0
NAME = "ds-fixture-hooked"


@pytest.fixture(scope="module")
def tmpl(fixtures):
    return (fixtures / "skills-hooks" / NAME / "SKILL.md.tmpl").read_text(encoding="utf-8")


def render(tmpl_text, host):
    return gen.render_skill(tmpl_text, "NUCLEUS\n", "CHECKLIST\n", host=host)[0]


def test_claude_code_gets_the_hooks_as_declared(tmpl):
    fm, body = gen.split_frontmatter(render(tmpl, "claude-code"))
    assert list(fm) == ["name", "description", "license", "hooks"]
    entry = fm["hooks"]["PreToolUse"][0]
    assert entry["matcher"] == "Edit|Write|MultiEdit|NotebookEdit"
    assert entry["hooks"] == [{"type": "command", "command": 'bash -c "exec bash \\"$HOME/.datastack/bin/ds-fixture-hook\\" freeze"', "timeout": 25}]
    assert "hooks.advisory" not in body, "where the hooks run, the sentence that replaces them does not appear"


@pytest.mark.parametrize("host", ["codex", "opencode"])
def test_hosts_without_hooks_get_the_safety_sentence_instead(tmpl, host):
    text = render(tmpl, host)
    fm, body = gen.split_frontmatter(text)
    assert "hooks" not in fm and list(fm) == ["name", "description", "license"]
    assert "hooks:" not in text.split("---")[1], "no `hooks:` in the frontmatter outside Claude Code"
    assert body.startswith(gen.HEADER + "\n**The hooks of this skill do not run on this host.**")
    assert "What the host and the database enforce by themselves still applies." in body, "the hooks are an extra layer, never the only protection (D102)"
    row = screen_row(text, "hooks.advisory")
    assert row == {"en": "Here no automatic check runs on top of what I do: I check the rules of this work myself.",
                   "pt": "Neste agente, sou eu quem confere as regras deste trabalho: não há um verificador automático conferindo por cima.",
                   "es": "En este agente, soy yo quien comprueba las reglas de este trabajo: no hay un verificador automático que lo revise por encima."}
    assert body.index("hooks.advisory") < body.index("# Fixture: a skill with hooks"), "the sentence comes before the skill's own text"
    assert gen.neutral_body_violations(text) == []


def test_the_three_hosts_render_and_the_two_without_hooks_agree(tmpl):
    texts = {host: render(tmpl, host) for host in gen.HOSTS}
    assert set(texts) == {"claude-code", "codex", "opencode"}
    assert texts["codex"] == texts["opencode"] != texts["claude-code"]
    with pytest.raises(gen.GenError):
        render(tmpl, "cursor")
    # Apart from the hooks and the sentence, the body is the same text.
    advisory = gen.render_hooks_advisory() + "\n\n"
    assert gen.split_frontmatter(texts["codex"])[1].replace(advisory, "", 1) == gen.split_frontmatter(texts["claude-code"])[1]


def test_generate_writes_a_second_tree_only_for_a_skill_with_hooks(fixtures, tmp_path):
    out = tmp_path / "skills"
    gen.generate(fixtures / "skills-hooks", out_dir=out)
    claude, agents = out / NAME / "SKILL.md", tmp_path / "skills-agents" / NAME / "SKILL.md"
    assert "hooks" in gen.split_frontmatter(claude.read_text())[0]
    assert "hooks" not in gen.split_frontmatter(agents.read_text())[0] and "hooks.advisory" in agents.read_text()
    assert gen.generate(fixtures / "skills-hooks", out_dir=out, check=True) == [], "a second run is fresh"
    # The fixture without hooks never gets a second tree.
    plain = tmp_path / "plain" / "skills"
    gen.generate(fixtures / "skills", out_dir=plain)
    assert not (tmp_path / "plain" / "skills-agents").exists()


def test_a_skill_that_drops_its_hooks_loses_the_second_tree(fixtures, tmp_path):
    src = tmp_path / "src-skills"
    shutil.copytree(fixtures / "skills-hooks", src)
    out = tmp_path / "skills"
    gen.generate(src, out_dir=out)
    t = src / NAME / "SKILL.md.tmpl"
    text = t.read_text()
    t.write_text(text[:text.index("hooks:")] + text[text.index("ds_uses_eyes:"):])
    assert str(tmp_path / "skills-agents" / NAME / "SKILL.md") in gen.generate(src, out_dir=out, check=True), "the leftover is reported as stale"
    gen.generate(src, out_dir=out)
    assert not (tmp_path / "skills-agents" / NAME).exists()
    assert "hooks" not in gen.split_frontmatter((out / NAME / "SKILL.md").read_text())[0]


def with_hooks(tmpl_text, hooks):
    fm, body = gen.split_frontmatter(tmpl_text)
    fm["hooks"] = hooks
    return "---\n" + yaml.safe_dump(fm, sort_keys=False) + "---\n" + body


HOOK = {"type": "command", "command": "bash x", "timeout": 25}


@pytest.mark.parametrize("hooks, why", [
    ({"Stop": [{"hooks": [HOOK], "matcher": "*"}]}, "only PreToolUse"),
    ({"PostToolUse": [{"matcher": "*", "hooks": [HOOK]}]}, "only PreToolUse"),
    ({"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "bash x"}]}]}, "explicit `timeout`"),
    ({"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "bash x", "timeout": 0}]}]}, "explicit `timeout`"),
    ({"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "prompt", "prompt": "ok?", "timeout": 5}]}]}, "type: command"),
    ({"PreToolUse": [{"matcher": "Edit", "hooks": [dict(HOOK, once=True)]}]}, "unknown hook keys"),
    ({"PreToolUse": [{"matcher": "Edit", "hooks": [dict(HOOK, statusMessage="Checking...")]}]}, "unknown hook keys"),     # screen text outside the catalog (D96)
    ({"PreToolUse": [{"matcher": "Edit", 1: "x", "hooks": [HOOK]}]}, "exactly a non-empty `matcher` and `hooks`"),
    ({"PreToolUse": [{"matcher": "", "hooks": [HOOK]}]}, "non-empty `matcher`"),
    ({"PreToolUse": [{"matcher": "Edit", "hooks": []}]}, "has no hook"),
    ({"PreToolUse": []}, "list of matcher entries"),
    ({}, "mapping of events"),
])
def test_hooks_the_generator_refuses(tmpl, hooks, why):
    with pytest.raises(gen.GenError) as e:
        render(with_hooks(tmpl, hooks), "claude-code")
    assert why in str(e.value)
    with pytest.raises(gen.GenError):
        render(with_hooks(tmpl, hooks), "codex")        # refused for every host, not only where the hooks would run


def test_the_timeout_floor_is_the_registration_timeout_of_the_cases_file(tmpl, cases):
    """D125: a registration outlives the hook. The floor has one source, `hooks` in the cases file."""
    floor = cases["hooks"]["registration_timeout_s"]
    assert floor > cases["hooks"]["deadline_s"]
    short = with_hooks(tmpl, {"PreToolUse": [{"matcher": "Edit", "hooks": [dict(HOOK, timeout=floor - 1)]}]})
    with pytest.raises(gen.GenError) as e:
        gen.render_skill(short, "N\n", "C\n", hook_timeout_min=floor)
    assert f"at least {floor} seconds" in str(e.value)
    gen.render_skill(with_hooks(tmpl, {"PreToolUse": [{"matcher": "Edit", "hooks": [dict(HOOK, timeout=floor)]}]}), "N\n", "C\n", hook_timeout_min=floor)


def test_a_skill_with_hooks_and_the_eyes_gets_references_in_both_trees(fixtures, tmp_path):
    """The case of ds-investigate: both renderings are whole skills, each with its references and its read grant."""
    out = tmp_path / "skills"
    gen.generate(fixtures / "skills-hooks", out_dir=out)
    name = "ds-fixture-hooked-eyes"
    claude, agents = out / name, tmp_path / "skills-agents" / name
    refs = sorted(str(p.relative_to(claude)) for p in (claude / "references").rglob("*") if p.is_file())
    assert refs and refs == sorted(str(p.relative_to(agents)) for p in (agents / "references").rglob("*") if p.is_file())
    fm_claude, fm_agents = (gen.split_frontmatter((d / "SKILL.md").read_text())[0] for d in (claude, agents))
    assert list(fm_claude) == ["name", "description", "license", "allowed-tools", "hooks"] and list(fm_agents) == ["name", "description", "license", "allowed-tools"]
    assert fm_claude["hooks"]["PreToolUse"][0]["hooks"][0]["command"] == 'bash "$HOME/.datastack/bin/ds-fixture-hook" arm # a: b', "quotes, $HOME, # and : survive the YAML"


def test_check_reports_a_stale_or_missing_second_tree_and_writes_nothing(fixtures, tmp_path):
    out = tmp_path / "skills"
    gen.generate(fixtures / "skills-hooks", out_dir=out)
    agents = tmp_path / "skills-agents" / NAME / "SKILL.md"
    good = agents.read_text()
    agents.write_text(good + "edited by hand\n")
    assert str(agents) in gen.generate(fixtures / "skills-hooks", out_dir=out, check=True)
    assert agents.read_text().endswith("edited by hand\n"), "--check never writes"
    agents.unlink()
    assert str(agents) in gen.generate(fixtures / "skills-hooks", out_dir=out, check=True) and not agents.exists()


def test_the_cleanup_removes_only_what_the_generator_wrote(fixtures, tmp_path):
    src = tmp_path / "src-skills"
    shutil.copytree(fixtures / "skills-hooks", src)
    out = tmp_path / "skills"
    gen.generate(src, out_dir=out)
    gone = tmp_path / "skills-agents" / NAME
    (gone / "notes.txt").write_text("a person's file\n")
    shutil.rmtree(src / NAME)                     # the skill left the checkout
    gen.generate(src, out_dir=out)
    assert not (gone / "SKILL.md").exists() and (gone / "notes.txt").read_text() == "a person's file\n"


def test_the_cleanup_keeps_a_file_it_did_not_copy_into_references(fixtures, tmp_path):
    src = tmp_path / "src-skills"
    shutil.copytree(fixtures / "skills-hooks", src)
    out = tmp_path / "skills"
    gen.generate(src, out_dir=out)
    name = "ds-fixture-hooked-eyes"
    refs = tmp_path / "skills-agents" / name / "references"
    (refs / "mine.md").write_text("a person's note\n")
    shutil.rmtree(src / name)
    gen.generate(src, out_dir=out)
    assert [p.name for p in refs.rglob("*") if p.is_file()] == ["mine.md"], "every copied reference is gone, the person's file stays"


@pytest.mark.skipif(sys.platform == "win32", reason="needs a directory symlink")
def test_the_cleanup_never_follows_a_link_out_of_the_second_tree(fixtures, tmp_path):
    out = tmp_path / "skills"
    gen.generate(fixtures / "skills-hooks", out_dir=out)
    outside = tmp_path / "outside"
    (outside / "references").mkdir(parents=True)
    (outside / "SKILL.md").write_text("not generated here\n")
    (outside / "references" / "eyes.md").write_text("not copied here\n")
    link = tmp_path / "skills-agents" / "ds-link"
    link.symlink_to(outside, target_is_directory=True)
    stale = gen.generate(fixtures / "skills-hooks", out_dir=out)
    assert str(link / "SKILL.md") in stale, "reported, so a person sees it"
    assert (outside / "SKILL.md").read_text() == "not generated here\n" and (outside / "references" / "eyes.md").exists() and link.is_symlink()


def test_every_skill_of_the_package_declares_one_hook_the_refusal_of_a_shell_read(root, cases):
    """A search through the shell read `.mcp.json` and `.env` in the sessions of the skills with no question from the host (measured on 2026-12-05, 29 of
    32 cells). So each declares one hook, on any tool, in the mode that marks the session and gives the refusal
    (founder, 2026-12-05), and each has the second tree for the hosts without hooks. Since 2026-12-08 ds-investigate
    is one of them: of its hooks only the refusal stayed (founder; independent verifier, conditions 1 and 2: the
    constant of the lib and the frontmatter change together, and what is "held" is read from the frontmatter too)."""
    lib = (root / "bin" / "ds-hook-lib.sh").read_text()
    assert 'DS_READS_SKILLS="datastack ds-connect ds-investigate ds-review-change"' in lib, "the root too (HQ, 2026-12-08); ds-review-change since 2026-12-20"
    root_fm = [gen.split_frontmatter((root / rel).read_text())[0] for rel in ("SKILL.md.tmpl", "SKILL.md")]
    assert all(fm["name"] == "datastack" and fm["hooks"]["PreToolUse"][0]["hooks"][0]["command"].endswith('exec bash "$HOME/.datastack/bin/ds-hook" reads') for fm in root_fm)
    assert not (root / "skills-agents" / "datastack").exists(), "the root is served to the one host that runs hooks: it has no second rendering"
    assert "DS_HOOK_SKILL" not in lib, "the freeze, the snapshot, the budget, the log and the held ending left on 2026-12-08, and the name that armed them with them"
    names = sorted(p.parent.name for p in (root / "skills").glob("*/SKILL.md.tmpl"))
    assert names == ["ds-connect", "ds-investigate", "ds-review-change"]
    for name in names:
        for path in (root / "skills" / name / "SKILL.md.tmpl", root / "skills" / name / "SKILL.md"):
            fm = gen.split_frontmatter(path.read_text())[0]
            assert fm["hooks"] == {"PreToolUse": [{"matcher": "*", "hooks": [{
                "type": "command", "command": 'test -x "$HOME/.datastack/bin/ds-hook" || exit 0; exec bash "$HOME/.datastack/bin/ds-hook" reads',
                "timeout": cases["hooks"]["registration_timeout_s"]}]}]}, path
        agents = root / "skills-agents" / name / "SKILL.md"
        afm, body = gen.split_frontmatter(agents.read_text())
        assert "hooks" not in afm and gen.render_hooks_advisory() in body
        assert (root / "skills-agents" / name / "references" / "eyes.md").is_file()
    # every skill of the package that reads is held to the refusal by its own hook and by the list the settings hook reads
    assert lib.split('DS_READS_SKILLS="')[1].split('"')[0].split() == ["datastack"] + names, "a new skill declares its hook and enters this list, or this test says why not"
    # what the settings register and what the dispatcher answers to did not move: a session opened before this change
    # still calls `arm` and `freeze`, and an unknown mode exits 2, which refuses the call (verifier, conditions 3 and 4).
    # `arm` does what `reads` does; `freeze`, `post-failure` and `stop` answer and do nothing.
    assert 'DS_HOOK_EVENTS="PreToolUse:pre PostToolUse:post PostToolUseFailure:post-failure Stop:stop"' in lib
    dispatcher = (root / "bin" / "ds-hook").read_text().split('case "$MODE" in')[-1]
    for mode in ("reads|arm)", "pre)", "post)", "freeze|post-failure|stop)\n    exit 0 ;;"):
        assert f"\n  {mode}" in dispatcher, mode


def test_no_hooks_key_in_any_committed_rendering_for_the_other_hosts(root):
    for path in sorted((root / "skills-agents").glob("*/SKILL.md")) if (root / "skills-agents").is_dir() else []:
        fm, body = gen.split_frontmatter(path.read_text())
        assert "hooks" not in fm and "hooks.advisory" in body, path
        assert "hooks" in gen.split_frontmatter((root / "skills" / path.parent.name / "SKILL.md").read_text())[0], path


@pytest.mark.skipif(sys.platform == "win32", reason="symlink install is not the Windows path (D55: copies)")
def test_setup_links_the_second_tree_into_the_agents_root_only(tmp_path, fixtures):
    checkout = make_checkout(tmp_path / "datastack", init_git=False)
    gen.generate(fixtures / "skills-hooks", out_dir=checkout / "skills")
    dirs = setup_dirs(tmp_path)
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0, r.stdout + r.stderr
    assert (dirs["claude"] / NAME).resolve() == (checkout / "skills" / NAME).resolve()
    assert (dirs["agents"] / NAME).resolve() == (checkout / "skills-agents" / NAME).resolve()
    assert "hooks" in gen.split_frontmatter((dirs["claude"] / NAME / "SKILL.md").read_text())[0]
    assert "hooks" not in gen.split_frontmatter((dirs["agents"] / NAME / "SKILL.md").read_text())[0]
    # The skill without hooks keeps one tree for both roots.
    assert (dirs["agents"] / "ds-fixture-probe").resolve() == (checkout / "skills" / "ds-fixture-probe").resolve()
    # A second run owns its own entries (idempotent), and --status is green.
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    lines = status.stdout.splitlines()
    assert f"ok    agents-skills  {NAME}" in lines and f"ok    claude-skills  {NAME}" in lines
    assert not [l for l in lines if l.startswith("fail") and "skills" in l.split()[1]], status.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="symlink install is not the Windows path (D55: copies)")
def test_setup_follows_a_skill_that_gains_or_drops_its_hooks(tmp_path, fixtures):
    """The second tree appears and disappears with the skill's hooks; the agents entry follows it on the next run of
    setup, and until then --status says the link points at the wrong rendering."""
    checkout = make_checkout(tmp_path / "datastack", init_git=False)
    gen.generate(fixtures / "skills-hooks", out_dir=checkout / "skills")
    dirs = setup_dirs(tmp_path)
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0
    entry = dirs["agents"] / NAME
    # The skill drops its hooks: the generator removes skills-agents/<name>, and the link is left dangling.
    shutil.rmtree(checkout / "skills-agents")
    assert entry.is_symlink() and not entry.exists()
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert status.returncode != 0 and "is not ours" not in status.stdout, status.stdout
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0 and "not ours" not in r.stdout + r.stderr, r.stdout + r.stderr
    assert entry.resolve() == (checkout / "skills" / NAME).resolve(), "back to the one tree"
    assert f"ok    agents-skills  {NAME}" in run([str(checkout / "setup"), "--status", *setup_args(dirs)]).stdout.splitlines()
    # The skill gains hooks again and setup has not run yet: the link still points at skills/<name>.
    gen.generate(fixtures / "skills-hooks", out_dir=checkout / "skills")
    status = run([str(checkout / "setup"), "--status", *setup_args(dirs)])
    assert f"fail  agents-skills  {NAME} in {dirs['agents']} points at the wrong rendering for this host (fix: {checkout}/setup)" in status.stdout.splitlines() and status.returncode != 0
    assert run([str(checkout / "setup"), *setup_args(dirs)]).returncode == 0
    assert entry.resolve() == (checkout / "skills-agents" / NAME).resolve()
    # A skill that leaves the checkout altogether takes both entries with it, the dangling one included.
    shutil.rmtree(checkout / "skills" / NAME)
    shutil.rmtree(checkout / "skills-agents" / NAME)
    r = run([str(checkout / "setup"), *setup_args(dirs)])
    assert r.returncode == 0 and not entry.is_symlink() and not (dirs["claude"] / NAME).is_symlink(), r.stdout + r.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="needs a directory symlink")
def test_no_link_inside_the_second_tree_is_written_or_deleted_through(fixtures, tmp_path):
    """A link planted anywhere in the generated tree for the other hosts is refused or skipped, never followed."""
    name = "ds-fixture-hooked-eyes"
    # (a) cleanup: a link in the middle of a leftover's references.
    src = tmp_path / "src-skills"
    shutil.copytree(fixtures / "skills-hooks", src)
    out = tmp_path / "skills"
    gen.generate(src, out_dir=out)
    refs = tmp_path / "skills-agents" / name / "references"
    outside = tmp_path / "outside-hosts"
    shutil.move(refs / "hosts", outside)
    (refs / "hosts").symlink_to(outside, target_is_directory=True)
    kept = sorted(p.name for p in outside.iterdir())
    shutil.rmtree(src / name)
    gen.generate(src, out_dir=out)
    assert kept and sorted(p.name for p in outside.iterdir()) == kept, "nothing behind the link was deleted"
    # (b) main loop: the directory of a skill that still declares hooks is itself a link.
    out2 = tmp_path / "second" / "skills"
    victim = tmp_path / "victim"
    (victim / "references").mkdir(parents=True)
    (victim / "SKILL.md").write_text("mine\n")
    (tmp_path / "second" / "skills-agents").mkdir(parents=True)
    (tmp_path / "second" / "skills-agents" / NAME).symlink_to(victim, target_is_directory=True)
    with pytest.raises(gen.GenError) as e:
        gen.generate(fixtures / "skills-hooks", out_dir=out2)
    assert "symbolic link inside the generated tree" in str(e.value)
    assert (victim / "SKILL.md").read_text() == "mine\n" and (victim / "references").is_dir()
    # (c) the SKILL.md of the second tree is itself a link.
    out3 = tmp_path / "third" / "skills"
    gen.generate(fixtures / "skills-hooks", out_dir=out3)
    precious = tmp_path / "precious.md"
    precious.write_text("precious\n")
    rendered = tmp_path / "third" / "skills-agents" / NAME / "SKILL.md"
    rendered.unlink()
    rendered.symlink_to(precious)
    for check in (True, False):
        with pytest.raises(gen.GenError):
            gen.generate(fixtures / "skills-hooks", out_dir=out3, check=check)
    assert precious.read_text() == "precious\n"
    # (d) the second tree itself is a link: refused whole.
    out4 = tmp_path / "fourth" / "skills"
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (tmp_path / "fourth").mkdir()
    (tmp_path / "fourth" / "skills-agents").symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(gen.GenError):
        gen.generate(fixtures / "skills-hooks", out_dir=out4)
    assert list(elsewhere.iterdir()) == []

