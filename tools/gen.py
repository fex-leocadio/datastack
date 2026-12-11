#!/usr/bin/env python3
"""Generate SKILL.md files and the shared references from their sources.

One tree of skills in the Agent Skills format serves Claude Code, OpenCode and
Codex (D16); the one exception is a skill that declares hooks, which renders
once per kind of host (D102, D123). For every `skills/<name>/SKILL.md.tmpl`
the generator:

- keeps only `name`, `description` and `license` in the frontmatter (D16 adj. 3),
  plus `allowed-tools`, which it adds, and `hooks` where the host runs them;
- accepts `hooks` in a template's frontmatter (D123): the output for Claude Code,
  `skills/<name>/SKILL.md`, carries them; Codex and OpenCode run no hooks, so
  they get a second tree, `skills-agents/<name>/`, whose SKILL.md has no `hooks`
  and opens with the safety sentence of `src/core/hooks-advisory.md` and the
  catalog instead (gstack: `scripts/gen-skill-docs.ts:598-601`, hosts with
  `safetyHooks: 'advisory'`, at `306ff23b9`). A template without `hooks` renders
  one tree, as before;
- replaces `<!-- ds:nucleus -->` with the inline core (D17, D32), itself
  rendered from `src/core/nucleus.md.tmpl` and `src/gates/cases.yaml`;
- replaces `<!-- ds:checklist -->` with `src/core/checklist.md`;
- or, in a template that carries `<!-- ds:core -->` in place of those two,
  replaces it with the short core of `src/core/core.md.tmpl` (2026-12-08);
- replaces `<!-- ds:connect -->` with the connection check of
  `src/core/connect-check.md` (D78, D90), required in every template that uses
  the eyes, so every door reuses the one `connect` section;
- replaces `<!-- ds:package-skills -->` with the names of the skills of this package, so
  a skill only names as a next step a skill that ships with it;
- replaces every `<!-- ds:screen <group> -->` (in a template, the core, the
  connection check or the connect section) with that group's table of
  `src/core/screen.yaml`: each ready-made screen text by key, in en, pt and es,
  checked (HQ 2026-11-15 14:15);
- copies `src/references/` into `skills/<name>/references/` when the template
  frontmatter says `ds_uses_eyes: true` (the `ds_*` keys never reach the output).

The root skill `datastack` (D44, D120 as amended on 2026-11-29: an index that
routes by rule, no hook) is the `SKILL.md.tmpl` beside `skills/`, rendered into
`SKILL.md` at the root of the checkout: only the frontmatter, the names of the
package's skills and its screen-text table. It carries no core and no
checklist, because it runs nothing: it loads the skill that does the work
(gstack's root is a router of the same kind, `SKILL.md.tmpl:23-39` at `3acc02fe`).
With `--out-dir` the root is checked and not written: its place is the root of
the checkout, outside any directory given. A generated root whose template is
gone is stale: reported by `--check`, removed by a run (never with `--out-dir`).

It also stamps the content id on `src/references/eyes.md` and renders
`src/references/hosts/claude-code.md` and `src/references/connect.md` from
their templates and the cases file, plus `src/references/hosts/claude-code.json`,
the static fragment the connect section copies with `cp` (one less file preview
on the host; the `mcp__<server>__*` rules come from the registry's `mcp.locked`).

`--check` renders in memory and exits 1 when any committed output is stale.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import gates  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
CORE = SRC / "core"
REFERENCES = SRC / "references"
SKILLS = ROOT / "skills"
AGENTS_SKILLS = ROOT / "skills-agents"      # the tree `setup` links into ~/.agents/skills for a skill that declares hooks
HOSTS = ("claude-code", "codex", "opencode")
HOOK_HOSTS = ("claude-code",)               # hosts that run the hooks of a skill's frontmatter (D102, D123)
FRONTMATTER_HOOK_EVENTS = ("PreToolUse",)   # D123 as amended on 2026-11-27: the path freeze; every other hook is registered in the settings
LICENSE = "MIT"
HEADER = "<!-- AUTO-GENERATED from SKILL.md.tmpl by tools/gen.py. Do not edit; edit the template and run tools/gen.py -->"
FRONTMATTER_KEYS = ("name", "description", "license", "hooks")   # what a template may carry; `allowed-tools` is added by the generator only
EYES_ID_RE = re.compile(r"^<!-- datastack eyes ([0-9a-f]{12}) -->\n")
_FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n(.*)\Z", re.S)


class GenError(Exception):
    pass


def split_frontmatter(text: str) -> tuple[dict, str]:
    m = _FM_RE.match(text)
    if not m:
        raise GenError("template has no YAML frontmatter")
    fm = yaml.safe_load(m.group(1)) or {}
    if not isinstance(fm, dict):
        raise GenError("frontmatter is not a mapping")
    return fm, m.group(2)


def eyes_id(body_without_id_line: str) -> str:
    return hashlib.sha256(body_without_id_line.encode("utf-8")).hexdigest()[:12]


def render_eyes(text: str) -> str:
    body = EYES_ID_RE.sub("", text, count=1)
    return f"<!-- datastack eyes {eyes_id(body)} -->\n{body}"


CORE_MARKER = "<!-- ds:core -->"     # the short core (2026-12-08): what holds in every skill after the reset of v0.0.1


def render_core(cases: dict) -> str:
    """The short core: content is data, the files no skill reads, the person's language and the version check. A
    template carries it in place of the old core and its checklist, which stay only until the connection is rewritten."""
    tmpl = (CORE / "core.md.tmpl").read_text(encoding="utf-8")
    if "<!-- ds:never-read -->" not in tmpl:
        raise GenError("core.md.tmpl lacks <!-- ds:never-read -->")
    return tmpl.replace("<!-- ds:never-read -->", render_never_read(cases)).rstrip("\n") + "\n"


def render_never_read(cases: dict) -> str:
    """The files no skill reads, in the always loaded core (B3, 2026-11-15): the `Read(...)` deny rules of the host
    fragment, so the prose and the host rule cannot drift. A `!` rule is the one exception of the rule before it."""
    rules = [r[5:-1] for r in gates.host_fragment(cases)["permissions"]["deny"] if r.startswith("Read(")]
    names: list[str] = []
    for r in rules:
        if r.startswith("!"):
            names[-1] += f" (only `{r[1:]}` is readable)"
        else:
            names.append("`" + r.replace("//**/", "") + "`")
    return ", ".join(names)


def render_nucleus(cases: dict, eyes_text: str) -> str:
    tmpl = (CORE / "nucleus.md.tmpl").read_text(encoding="utf-8")
    categories = gates.render_core_categories(cases)
    if "<!-- ds:gate1-categories -->" not in tmpl:
        raise GenError("nucleus.md.tmpl lacks <!-- ds:gate1-categories -->")
    out = tmpl.replace("<!-- ds:gate1-categories -->", categories)
    if "<!-- ds:never-read -->" not in out:
        raise GenError("nucleus.md.tmpl lacks <!-- ds:never-read -->")
    out = out.replace("<!-- ds:never-read -->", render_never_read(cases))
    m = EYES_ID_RE.match(eyes_text)
    if not m:
        raise GenError("eyes.md has no id line; run the generator without --check first")
    out = apply_screen(out, load_screen(), "nucleus.md.tmpl")
    return out.replace("{{EYES_ID}}", m.group(1)).rstrip("\n") + "\n"


SCREEN_PATH = CORE / "screen.yaml"
SCREEN_LANGS = ("en", "pt", "es")
SCREEN_MARKER_RE = re.compile(r"<!-- ds:screen ([a-z_]+) -->")
# What the machine reads and the person never sees translated: placeholders, code spans, the plan's numbers, URLs.
_SCREEN_FIXED_RE = re.compile(r"<[^<>]+>|`[^`]+`|[①②]|https://\S+")


def load_screen(path: Path = SCREEN_PATH) -> dict[str, dict[str, dict[str, str]]]:
    """The catalog of screen text (HQ 2026-11-15 14:15), checked: every entry in en, pt and es, the fixed parts equal."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if data.get("schema") != "datastack.screen/1":
        raise GenError(f"{path.name}: schema must be datastack.screen/1")
    groups = data.get("groups") or {}
    for group, entries in groups.items():
        for key, langs in entries.items():
            if not isinstance(langs, dict) or sorted(langs) != sorted(SCREEN_LANGS):
                raise GenError(f"{path.name}: {group}/{key} must have exactly {', '.join(SCREEN_LANGS)}")
            for lang, text in langs.items():
                if not isinstance(text, str) or not text.strip() or "|" in text:
                    raise GenError(f"{path.name}: {group}/{key}/{lang} is empty, not text, or holds '|'")
            fixed = {lang: sorted(_SCREEN_FIXED_RE.findall(text)) for lang, text in langs.items()}
            if len({tuple(v) for v in fixed.values()}) != 1:
                raise GenError(f"{path.name}: {group}/{key}: the fixed parts differ between languages: {fixed}")
    return groups


def render_screen_table(group: str, entries: dict[str, dict[str, str]]) -> str:
    lines = [f"**Screen text** (`{group}`). Every ready-made text the person sees here comes from this table, by its key: write the column of the session's language as it is, filling only the `<...>` parts; for another language, translate the `en` column. The id, stop codes, commands and paths stay exactly as written.",
             "", "| Key | en | pt | es |", "|---|---|---|---|"]
    lines += [f"| `{key}` | " + " | ".join(langs[lang] for lang in SCREEN_LANGS) + " |" for key, langs in entries.items()]
    return "\n".join(lines)


def apply_screen(text: str, screen: dict, what: str) -> str:
    """Replace `<!-- ds:screen <group> -->` with the group's table; every key of the group must be cited as `key`
    in the rest of the text, so no entry is shipped that no step tells the model to use."""
    for group in SCREEN_MARKER_RE.findall(text):
        if group not in screen:
            raise GenError(f"{what}: unknown screen group {group!r}")
        uncited = [k for k in screen[group] if f"`{k}`" not in text]
        if uncited:
            raise GenError(f"{what}: screen keys of {group!r} never cited: {uncited}")
        text = text.replace(f"<!-- ds:screen {group} -->", render_screen_table(group, screen[group]))
    return text


def _fill(text: str, values: dict[str, str], what: str) -> str:
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    left = re.findall(r"\{\{[A-Z_]+\}\}", text)
    if left:
        raise GenError(f"{what}: unknown placeholders {sorted(set(left))}")
    return text


def render_host_guide(cases: dict, host: str = "claude-code") -> str:
    tmpl = (REFERENCES / "hosts" / f"{host}.md.tmpl").read_text(encoding="utf-8")
    tables = gates.render_host_tables(cases, host)
    fragment = json.dumps(gates.host_fragment(cases, host), indent=2)
    rules = cases["host_rules"][host]
    out = tmpl.replace("<!-- ds:host-tables -->", tables).replace("<!-- ds:host-fragment-json -->", fragment)
    count_cmd, lines_cmd = gates.secret_commands(cases, host)
    out = _fill(out, {"SECRET_COUNT_COMMAND": count_cmd, "SECRET_LINES_COMMAND": lines_cmd, "MCP_RULE_CHECK": rules["mcp_rule_check"],
                      "MCP_RULE_CHECK_HONEST_LABEL": rules["mcp_rule_check_honest_label"],
                      "VERIFIED_MARKER": rules["verified_marker"]}, f"{host}.md.tmpl")
    return "<!-- AUTO-GENERATED from claude-code.md.tmpl and src/gates/cases.yaml by tools/gen.py. Do not edit. -->\n" + out


def render_host_fragment_file(cases: dict, host: str = "claude-code", route: str | None = None) -> str:
    """A static fragment shipped in the skill; the connect section copies the one of the route into the project with
    `cp`. `route=None` is the base (MCP and psql routes); `route="file"` adds the allow of the locked recipe."""
    return json.dumps(gates.host_fragment(cases, host, route=route), indent=2) + "\n"


def _sql_tools(cases: dict) -> str:
    names = cases["recipes"]["mcp"]["sql_tools"]
    return ", ".join(f"`{n}`" for n in names[:-1]) + f" or `{names[-1]}`"


def _write_tools(cases: dict) -> str:
    """Every tool name the table of effects lists as a write, whatever the server: a door carries only the registry,
    which knows the tools the server showed on the day of the connection, so a tool known to write that shows up
    later has to be recognized by its name."""
    names = sorted({n for eff in cases["recipes"]["mcp"]["tool_effects"].values() for n in eff.get("write", [])})
    return ", ".join(f"`{n}`" for n in names)


def render_connect_check(cases: dict) -> str:
    """The connection check every door carries inline (D78, D90)."""
    reg = cases["case_layout"]["connections"]
    text = (CORE / "connect-check.md").read_text(encoding="utf-8")
    text = _fill(text, {
        "CONNECTION_FIELDS": ", ".join(f"`{f}`" for f in reg["alias_required"]),
        "CONNECTION_VERIFIED_WHEN": "`mode.verified_at` is set, `smoke.ok` is `true`, and `mode` has the field `role`, which on a Postgres route holds a role name (`null` only on a DuckDB or file route)",
        "SQL_TOOLS": _sql_tools(cases),
        "MCP_RULE_CHECK": cases["host_rules"]["claude-code"]["mcp_rule_check"],
        "CONTRACT_RULE": cases["host_rules"]["claude-code"]["contract_rule"],
        "WRITE_TOOLS": _write_tools(cases),
        "VERIFIED_MARKER": cases["host_rules"]["claude-code"]["verified_marker"],
    }, "connect-check.md")
    apply_screen(text, load_screen(), "connect-check.md")       # every key of the group is cited in the check
    return text.replace("<!-- ds:screen connect_check -->", CONNECT_CHECK_TABLE_POINTER).rstrip("\n") + "\n"


# The text table of the connection check, in three languages, sat before the first step of every door and pushed the
# steps past the first 20,000 characters, which is all the host puts back of a skill after it compacts a session
# (measured 2026-12-01). The check keeps one line saying where the table is; `render_skill` puts it before the checklist.
CONNECT_CHECK_TABLE_POINTER = "The ready-made texts of this check are in the table \"Screen text\" (`connect_check`), right before the checklist at the end of this skill."
CONNECT_CHECK_TABLE_POINTER_CORE = "The ready-made texts of this check are in the table \"Screen text\" (`connect_check`), at the end of this skill."   # a skill on the short core has no checklist


def render_connect_check_table() -> str:
    return render_screen_table("connect_check", load_screen()["connect_check"])


def package_skills(skills_dir: Path) -> list[str]:
    """Names of the skills that ship together: every template beside this one."""
    return sorted(p.parent.name for p in skills_dir.glob("*/SKILL.md.tmpl"))


def render_tool_effects(cases: dict) -> str:
    lines = ["MCP tools by effect (`recipes.mcp.tool_effects` in the cases file; a tool in no list is a possible write):", "",
             "| Server | SQL (run a statement) | Read | Write |", "|---|---|---|---|"]
    for server, eff in cases["recipes"]["mcp"]["tool_effects"].items():
        cell = lambda k: ", ".join(f"`{n}`" for n in eff.get(k, [])) or "none measured"
        lines.append(f"| `{server}` | {cell('sql')} | {cell('read')} | {cell('write')} |")
    return "\n".join(lines)


def render_postgres_verify(cases: dict) -> str:
    """`references/postgres-verify.md`: the statement that decides the mode of a Postgres route, what makes its row
    clear and the list of definer functions. The connect section runs it once, and since Decision 1 of 2026-12-08 the
    connection check of every session runs it again, so it ships as a small file of the skill instead of being read
    out of the cases file in the checkout."""
    r = cases["recipes"]["postgres_verify"]
    return "\n".join([
        "<!-- AUTO-GENERATED from recipes.postgres_verify of src/gates/cases.yaml by tools/gen.py. Do not edit. -->",
        "# `postgres_verify`: does this Postgres access only read?",
        "",
        "One statement, run through the route under test: the `psql` recipe of the registry (in the direct recipe every `'` of the statement is written `'\\''`), or the SQL tool of the MCP server. It reads catalogs only, and it is sent exactly as written here.",
        "",
        f"**Clear** (the access only reads) when its one row has all of: `{r['verified_read_only_when']}`. `bypass_rls = t` is a warning, never a failed check. `transaction_read_only` and `default_transaction_read_only` are informative, never proof.",
        "",
        "```sql",
        r["sql"].rstrip("\n"),
        "```",
        "",
        "`definer_list_sql`, only when `definer_functions_callable` is above 0, to name the functions:",
        "",
        "```sql",
        r["definer_list_sql"].rstrip("\n"),
        "```",
        "",
    ])


def render_connect_section(cases: dict) -> str:
    tmpl = (REFERENCES / "connect.md.tmpl").read_text(encoding="utf-8")
    out = _fill(tmpl, {
        "SQL_TOOLS": _sql_tools(cases),
        "MCP_RULE_CHECK_HONEST_LABEL": cases["host_rules"]["claude-code"]["mcp_rule_check_honest_label"],
        "MCP_TOOL_EFFECTS": render_tool_effects(cases),
        "CONTRACT_RULE": cases["host_rules"]["claude-code"]["contract_rule"],
        "VERIFIED_MARKER": cases["host_rules"]["claude-code"]["verified_marker"],
    }, "connect.md.tmpl")
    out = apply_screen(out, load_screen(), "connect.md.tmpl")
    text = "<!-- AUTO-GENERATED from connect.md.tmpl and src/gates/cases.yaml by tools/gen.py. Do not edit. -->\n" + out
    violations = _neutral_violations_in(text)
    if violations:
        raise GenError("connect.md: section is not host-neutral (D16 adj. 4):\n  " + "\n  ".join(violations))
    return text


# Host-neutral body (D16 adj. 4): no host path, no slash command, no host tool
# outside the one fixed sentence of the core.
NEUTRAL_FORBIDDEN = (
    (re.compile(r"~/\.claude"), "host path ~/.claude"),
    (re.compile(r"(?<![\w`/.-])/ds-[a-z]"), "slash command /ds-"),
    (re.compile(r"AskUserQuestion"), "host tool AskUserQuestion"),
)
NEUTRAL_ALLOWED_LINE = re.compile(r"^\*\*One question at a time, with a recommendation\.\*\* Use AskUserQuestion in Claude Code or `question` in OpenCode; without a question tool, ask in text and stop with `NEEDS_CONTEXT`\.$")


def neutral_body_violations(skill_text: str) -> list[str]:
    """Lines of a rendered SKILL.md that break the host-neutral body rule."""
    _, body = split_frontmatter(skill_text)
    return _neutral_violations_in(body)


def _neutral_violations_in(body: str) -> list[str]:
    out: list[str] = []
    for i, line in enumerate(body.splitlines(), 1):
        if NEUTRAL_ALLOWED_LINE.match(line.strip()):
            continue
        for rx, what in NEUTRAL_FORBIDDEN:
            if rx.search(line):
                out.append(f"line {i}: {what}: {line.strip()[:80]}")
    return out


def check_hooks(hooks: object, name: str, min_timeout: int = 1) -> dict:
    """The `hooks` a template may declare: `PreToolUse` only, each entry a matcher and command hooks with an explicit
    timeout of at least `min_timeout` seconds (`hooks.registration_timeout_s` of the cases file). A hook the host
    kills on timeout lets the call through (D125), so no registration leaves the timeout to the host's default or
    below the hook's own deadline. No `statusMessage`: it is text on the person's screen that would not come from
    the catalog (D96)."""
    if not isinstance(hooks, dict) or not hooks:
        raise GenError(f"{name}: hooks must be a mapping of events")
    for event, entries in hooks.items():
        if event not in FRONTMATTER_HOOK_EVENTS:
            raise GenError(f"{name}: hooks.{event} is not allowed in a skill's frontmatter (only {', '.join(FRONTMATTER_HOOK_EVENTS)}; the others are registered in the settings by setup, D123)")
        if not isinstance(entries, list) or not entries:
            raise GenError(f"{name}: hooks.{event} must be a list of matcher entries")
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"hooks", "matcher"} or not isinstance(entry["matcher"], str) or not entry["matcher"].strip():
                raise GenError(f"{name}: each hooks.{event} entry has exactly a non-empty `matcher` and `hooks`")
            if not isinstance(entry["hooks"], list) or not entry["hooks"]:
                raise GenError(f"{name}: hooks.{event} matcher {entry['matcher']!r} has no hook")
            for hook in entry["hooks"]:
                if not isinstance(hook, dict) or hook.get("type") != "command" or not isinstance(hook.get("command"), str) or not hook["command"].strip():
                    raise GenError(f"{name}: a hook of {event} must be `type: command` with a `command`")
                if not isinstance(hook.get("timeout"), int) or isinstance(hook.get("timeout"), bool) or hook["timeout"] < max(min_timeout, 1):
                    raise GenError(f"{name}: a hook of {event} needs an explicit `timeout` of at least {max(min_timeout, 1)} seconds (D125)")
                unknown = sorted(str(k) for k in set(hook) - {"type", "command", "timeout"})
                if unknown:
                    raise GenError(f"{name}: unknown hook keys {unknown}")
    return hooks


def render_hooks_advisory() -> str:
    """What a host without hooks gets in their place: the safety sentence and the catalog text the person is told."""
    text = (CORE / "hooks-advisory.md").read_text(encoding="utf-8")
    return apply_screen(text, load_screen(), "hooks-advisory.md").rstrip("\n")


def render_skill(tmpl_text: str, nucleus: str, checklist: str, connect_check: str = "", *, package: list[str] | None = None,
                 allowed_tools: str = "", host: str = "claude-code", hook_timeout_min: int = 1, core: str = "") -> tuple[str, dict]:
    if host not in HOSTS:
        raise GenError(f"unknown host {host!r}")
    fm, body = split_frontmatter(tmpl_text)
    for key in ("name", "description"):
        if not fm.get(key):
            raise GenError(f"frontmatter lacks {key}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(fm["name"])) or len(fm["name"]) > 64:
        raise GenError(f"name {fm['name']!r} must be lowercase, hyphenated, at most 64 characters")
    if len(str(fm["description"])) > 1024:
        raise GenError("description longer than 1024 characters")
    out_fm = {"name": fm["name"], "description": fm["description"], "license": fm.get("license", LICENSE)}
    if allowed_tools and fm.get("ds_uses_eyes"):
        # A skill that reads its own references/: the grant for exactly those files (cases.yaml, skill_allowed_tools).
        out_fm["allowed-tools"] = allowed_tools
    extra = [k for k in fm if k not in FRONTMATTER_KEYS and not k.startswith("ds_")]
    if extra:
        raise GenError(f"frontmatter keys not allowed (D16 adj. 3): {extra}")
    advisory = ""
    if "hooks" in fm:
        hooks = check_hooks(fm["hooks"], str(fm["name"]), hook_timeout_min)
        if host in HOOK_HOSTS:
            out_fm["hooks"] = hooks
        else:
            advisory = render_hooks_advisory() + "\n\n"
    short = CORE_MARKER in body
    if short and ("<!-- ds:nucleus -->" in body or "<!-- ds:checklist -->" in body):
        raise GenError(f"{fm['name']}: a template carries {CORE_MARKER} or <!-- ds:nucleus --> with its checklist, never both")
    if short and not core:
        raise GenError(f"{fm['name']}: {CORE_MARKER} needs the short core (src/core/core.md.tmpl)")
    if not short and "<!-- ds:nucleus -->" not in body:
        raise GenError("template lacks <!-- ds:nucleus -->")
    if not short and "<!-- ds:checklist -->" not in body:
        raise GenError("template lacks <!-- ds:checklist -->")
    if fm.get("ds_uses_eyes") and "<!-- ds:connect -->" not in body:
        raise GenError(f"{fm['name']}: a skill that uses the eyes carries <!-- ds:connect --> (D78: every door reuses the connect section)")
    if "<!-- ds:connect -->" in body and not fm.get("ds_uses_eyes"):
        raise GenError(f"{fm['name']}: <!-- ds:connect --> needs ds_uses_eyes: true (the section ships in references/)")
    table = render_connect_check_table() + "\n\n" if "<!-- ds:connect -->" in body and CONNECT_CHECK_TABLE_POINTER in connect_check else ""
    if short:
        # No checklist to sit before: the table of the connection check closes the skill, and the check says so.
        connect_check = connect_check.replace(CONNECT_CHECK_TABLE_POINTER, CONNECT_CHECK_TABLE_POINTER_CORE)
        body = body.replace(CORE_MARKER, core.rstrip("\n")).rstrip() + ("\n\n" + table.rstrip("\n") if table else "") + "\n"
    body = body.replace("<!-- ds:nucleus -->", nucleus.rstrip("\n")).replace("<!-- ds:checklist -->", table + checklist.rstrip("\n"))
    body = body.replace("<!-- ds:connect -->", connect_check.rstrip("\n"))
    body = body.replace("<!-- ds:package-skills -->", ", ".join(f"`{n}`" for n in (package or [])))
    body = apply_screen(body, load_screen(), str(fm["name"]))
    fm_text = yaml.safe_dump(out_fm, sort_keys=False, allow_unicode=True, width=10_000).rstrip("\n")
    text = f"---\n{fm_text}\n---\n{HEADER}\n{advisory}{body.rstrip()}\n"
    violations = neutral_body_violations(text)
    if violations:
        raise GenError(f"{fm['name']}: body is not host-neutral (D16 adj. 4):\n  " + "\n  ".join(violations))
    options = {k[3:]: v for k, v in fm.items() if k.startswith("ds_")}
    options["hooks"] = "hooks" in fm
    return text, options


ROOT_SKILL = "datastack"          # D44: the name of the checkout, of the clone and of the root skill
ROOT_MAX_LINES = 60               # a router: gstack's is 126 lines for some 45 rules; this one has 3


def render_root(tmpl_text: str, package: list[str], hook_timeout_min: int = 1) -> str:
    """The root skill: a router with an index. No core, no checklist, no references. Since 2026-12-08 (HQ) it declares
    the one hook every skill of the package declares, the refusal of a shell read of what no skill may read, so a
    session that loaded only the root is held to it too. The root is this checkout itself, served only to the host
    that runs hooks, so it has one rendering: its command also leaves when `setup --no-hooks` turned the hooks off
    (the other skills get their rendering without hooks linked instead). Every skill of the package has to be named
    in it, so a skill that ships can never be one the front door does not know."""
    fm, body = split_frontmatter(tmpl_text)
    if fm.get("name") != ROOT_SKILL:
        raise GenError(f"the root template must be named {ROOT_SKILL!r} (D44)")
    if not fm.get("description") or len(str(fm["description"])) > 1024:
        raise GenError("the root template needs a description of at most 1024 characters")
    extra = [k for k in fm if k not in ("name", "description", "license", "hooks")]
    if extra:
        raise GenError(f"the root template carries frontmatter keys it may not: {extra}")
    hooks = check_hooks(fm.get("hooks"), ROOT_SKILL, hook_timeout_min)
    commands = [h.get("command", "") for entries in hooks.values() for entry in entries for h in entry["hooks"]]
    if not commands or any('test ! -e "$HOME/.datastack/hooks-off"' not in c or not c.endswith(" reads") for c in commands):
        raise GenError(f"{ROOT_SKILL}: its hook is `ds-hook reads`, and its command leaves when setup --no-hooks turned the hooks off")
    for marker in ("<!-- ds:nucleus -->", "<!-- ds:checklist -->", "<!-- ds:connect -->"):
        if marker in body:
            raise GenError(f"the root template carries {marker}: it runs nothing, it only routes")
    if "<!-- ds:package-skills -->" not in body:
        raise GenError("the root template lacks <!-- ds:package-skills -->")
    rules = [line for line in body.splitlines() if re.match(r"\d+\. ", line)]
    unnamed = [n for n in package if not any(f"`{n}`" in line for line in rules)]       # a numbered rule, not a mention elsewhere
    if unnamed:
        raise GenError(f"the root template has no rule for: {unnamed}")
    body = body.replace("<!-- ds:package-skills -->", ", ".join(f"`{n}`" for n in package))
    body = apply_screen(body, load_screen(), ROOT_SKILL)
    out_fm = {"name": ROOT_SKILL, "description": fm["description"], "license": fm.get("license", LICENSE), "hooks": hooks}
    fm_text = yaml.safe_dump(out_fm, sort_keys=False, allow_unicode=True, width=10_000).rstrip("\n")
    text = f"---\n{fm_text}\n---\n{HEADER}\n{body.rstrip()}\n"
    violations = neutral_body_violations(text)
    if violations:
        raise GenError(f"{ROOT_SKILL}: body is not host-neutral (D16 adj. 4):\n  " + "\n  ".join(violations))
    if len(text.splitlines()) > ROOT_MAX_LINES:
        raise GenError(f"{ROOT_SKILL}: the root is a router of at most {ROOT_MAX_LINES} lines")
    return text


def link_on_the_way(path: Path, base: Path) -> Path | None:
    """The first symbolic link among `path` and its parents below `base`, or None. The second tree is generated
    output: the generator neither writes nor deletes through a link someone planted in it."""
    here = path
    while here != base and base in here.parents:
        if here.is_symlink():
            return here
        here = here.parent
    return None


def iter_templates(skills_dir: Path):
    for tmpl in sorted(skills_dir.glob("*/SKILL.md.tmpl")):
        yield tmpl.parent, tmpl


def reference_files() -> list[Path]:
    return sorted(p for p in REFERENCES.rglob("*") if p.is_file() and not p.name.endswith(".tmpl"))


def generate(skills_dir: Path = SKILLS, *, check: bool = False, cases_path: Path = gates.CASES_PATH, out_dir: Path | None = None) -> list[str]:
    """Render everything. Returns the list of stale paths (empty when fresh)."""
    stale: list[str] = []
    agents_dir = (out_dir.parent / (out_dir.name + "-agents")) if out_dir else (AGENTS_SKILLS if skills_dir == SKILLS else skills_dir.parent / (skills_dir.name + "-agents"))
    cases = gates.load_cases(cases_path)

    def emit(path: Path, text: str) -> None:
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path))
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")

    # Shared references: eyes id and host guide.
    eyes_path = REFERENCES / "eyes.md"
    eyes_text = render_eyes(eyes_path.read_text(encoding="utf-8"))
    emit(eyes_path, eyes_text)
    emit(REFERENCES / "hosts" / "claude-code.md", render_host_guide(cases))
    emit(REFERENCES / "hosts" / "claude-code.json", render_host_fragment_file(cases))
    emit(REFERENCES / "hosts" / "claude-code-file.json", render_host_fragment_file(cases, route="file"))
    emit(REFERENCES / "connect.md", render_connect_section(cases))
    emit(REFERENCES / "postgres-verify.md", render_postgres_verify(cases))

    nucleus = render_nucleus(cases, eyes_text)
    checklist = (CORE / "checklist.md").read_text(encoding="utf-8")
    connect_check = render_connect_check(cases)
    core = render_core(cases)
    package = package_skills(skills_dir)

    # The root skill, when the tree has one: the template beside `skills/`, rendered beside it.
    root_tmpl = skills_dir.parent / "SKILL.md.tmpl"
    if root_tmpl.is_file():
        if ROOT_SKILL in package:
            raise GenError(f"skills/{ROOT_SKILL} clashes with the root skill, which is the SKILL.md.tmpl beside skills/ (D44)")
        root_text = render_root(root_tmpl.read_text(encoding="utf-8"), package, hook_timeout_min=int(cases["hooks"]["registration_timeout_s"]))
        if out_dir is None:                          # never written outside the directory the caller gave
            emit(skills_dir.parent / "SKILL.md", root_text)
    elif out_dir is None:
        # A generated root whose template is gone would go on being installed by `setup`. Only this generator's own
        # output (a regular file whose body opens with its header, as `render_root` writes it) is reported and removed,
        # and only beside the `skills/` it was rendered from; a file that merely quotes the header is not ours.
        orphan = skills_dir.parent / "SKILL.md"
        text = orphan.read_text(encoding="utf-8", errors="replace") if orphan.is_file() and not orphan.is_symlink() else ""
        if text.startswith("---\n") and text.split("\n---\n", 1)[-1].startswith(HEADER + "\n"):      # right after the frontmatter, nowhere else
            stale.append(str(orphan.relative_to(ROOT)) if orphan.is_relative_to(ROOT) else str(orphan))
            if not check:
                orphan.unlink()

    allowed_tools = " ".join(cases["host_rules"]["claude-code"].get("skill_allowed_tools", []))
    hooked: set[str] = set()
    for skill_dir, tmpl in iter_templates(skills_dir):
        tmpl_text = tmpl.read_text(encoding="utf-8")
        render = lambda host: render_skill(tmpl_text, nucleus, checklist, connect_check,   # noqa: E731
                                           package=package, allowed_tools=allowed_tools, host=host,
                                           hook_timeout_min=int(cases["hooks"]["registration_timeout_s"]), core=core)
        text, options = render("claude-code")
        targets = [((out_dir / skill_dir.name) if out_dir else skill_dir, text)]
        if options["hooks"]:
            # Codex and OpenCode read the same install root (~/.agents/skills), so they share one rendering.
            others = {host: render(host)[0] for host in HOSTS if host not in HOOK_HOSTS}
            if len(set(others.values())) != 1:
                raise GenError(f"{skill_dir.name}: the hosts without hooks share one tree and must render the same text")
            hooked.add(skill_dir.name)
            written = [agents_dir / skill_dir.name / "SKILL.md", agents_dir / skill_dir.name / "references"]
            written += [agents_dir / skill_dir.name / "references" / ref.relative_to(REFERENCES) for ref in reference_files()]
            link = agents_dir if agents_dir.is_symlink() else next((l for path in written if (l := link_on_the_way(path, agents_dir))), None)
            if link is not None:
                raise GenError(f"{link} is a symbolic link inside the generated tree for the hosts without hooks; remove it and run the generator again")
            targets.append((agents_dir / skill_dir.name, next(iter(others.values()))))
        for target_dir, skill_text in targets:
            emit(target_dir / "SKILL.md", skill_text)
            if options.get("uses_eyes"):
                for ref in reference_files():
                    rel = ref.relative_to(REFERENCES)
                    emit(target_dir / "references" / rel, ref.read_text(encoding="utf-8"))
            elif (target_dir / "references").exists() and not check:
                shutil.rmtree(target_dir / "references")
    # A skill that no longer declares hooks (or is gone) leaves no second rendering behind. Only what this generator
    # writes is removed: SKILL.md and the reference files it copies. Anything else in the directory stays, and an
    # entry that is a link (the directory or its SKILL.md) is reported as stale and never followed.
    for leftover in sorted(agents_dir.glob("*/SKILL.md")) if agents_dir.is_dir() else []:
        if leftover.parent.name in hooked:
            continue
        stale.append(str(leftover.relative_to(ROOT)) if leftover.is_relative_to(ROOT) else str(leftover))
        if check or agents_dir.is_symlink() or link_on_the_way(leftover, agents_dir) is not None:
            continue
        leftover.unlink()
        refs = leftover.parent / "references"
        if refs.is_dir() and link_on_the_way(refs, agents_dir) is None:
            for ref in reference_files():
                copy = refs / ref.relative_to(REFERENCES)
                if copy.is_file() and link_on_the_way(copy, agents_dir) is None:
                    copy.unlink()
            for folder in sorted((p for p in refs.rglob("*") if p.is_dir() and not p.is_symlink()), reverse=True) + [refs]:
                try:
                    folder.rmdir()
                except OSError:
                    pass
        try:
            leftover.parent.rmdir()
        except OSError:
            pass
    return stale


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 when any generated file is stale; write nothing")
    ap.add_argument("--skills-dir", type=Path, default=SKILLS)
    ap.add_argument("--out-dir", type=Path, default=None, help="render skills into this directory instead of beside the templates (tests)")
    args = ap.parse_args(argv)
    try:
        stale = generate(args.skills_dir, check=args.check, out_dir=args.out_dir)
    except GenError as e:
        print(f"gen.py: {e}", file=sys.stderr)
        return 2
    if args.check:
        if stale:
            print("stale generated files:\n  " + "\n  ".join(stale))
            return 1
        print("generated files are fresh")
        return 0
    print(f"generated {len(stale)} file(s)" if stale else "nothing to do")
    return 0


if __name__ == "__main__":
    sys.exit(main())
