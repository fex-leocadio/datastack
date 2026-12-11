"""Read src/gates/cases.yaml and derive everything the generator and the tests need.

This module is the only code that interprets cases.yaml. It renders the gate 1
categories for the inline core (D32), the host rule fragment for Claude Code
(D21, D30, D33, D47), the route label order (D39) and a reference classifier
for gate 1 built on sqlglot. The classifier is a coherence check for the table
and a tool for the lab; in a session, gate 1 is applied by the model reading
the core (design section 1).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "src" / "gates" / "cases.yaml"


def load_cases(path: Path = CASES_PATH) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


# ---------------------------------------------------------------------------
# Rendering for the core and the host guide
# ---------------------------------------------------------------------------
def render_core_categories(cases: dict[str, Any]) -> str:
    """The gate 1 allowlist and the eight exception categories, as the core prints them."""
    g1 = cases["gate1"]
    statements = ", ".join(f"`{s}`" for s in g1["allowlist"]["statements"])
    lines = [
        f"**Gate 1 is an allowlist.** Exactly one {statements} ({g1['allowlist']['explain_note'].rstrip('.')}) after the exact route recipe passes. Everything else is a write and stops with `NEEDS_APPROVAL`:",
    ]
    for cat in sorted(g1["categories"], key=lambda c: c["category"]):
        lines.append(f"{cat['category']}. {cat['summary']}")
    lines.append(f"Boundary: {g1['boundary_note']}")
    return "\n".join(lines)


def host_fragment(cases: dict[str, Any], host: str = "claude-code", *, include_placeholders: bool = False, mode: str | None = None,
                  route: str | None = None) -> dict[str, Any]:
    """The permissions fragment the connect section proposes for the host (order preserved).

    `route` is the kind of the registered route. A rule with a `route` key is in the fragment only for that kind
    (today: the one `allow` of the locked DuckDB recipe, `route: file`); the base fragment (`route=None`) is what
    an MCP or psql route gets. Each kind ships as its own static file, so the copy in the project always lists
    exactly what was written and Undo, a rerun and a change of route need no other bookkeeping.

    `mode` is the route mode after postgres_verify (D62). A rule with `omit_in_mode`
    equal to it is left out; since D65 no rule carries that key (the SQL-executor
    ask stays in every mode), so the fragment is the same whatever the mode."""
    rules = cases["host_rules"][host]

    def pick(kind: str) -> list[str]:
        out = []
        for r in rules[kind]:
            if r.get("placeholder") and not include_placeholders:
                continue
            if mode and r.get("omit_in_mode") == mode:
                continue
            if r.get("route") and r["route"] != route:
                continue
            out.append(r["rule"])
        return out

    return {"permissions": {"deny": pick("deny"), "ask": pick("ask"), "allow": pick("allow")}}


def secret_commands(cases: dict[str, Any], host: str = "claude-code") -> tuple[str, str]:
    """The two host-guide commands over the settings file, both rendered from the one `secret_count_regex`:
    the count (always, before the agent reads the file; it also counts bytes no UTF-8 text holds) and, only when the count of
    secrets is above 0, the line numbers of the matching lines.

    Both: `GREP_OPTIONS=` empties what BSD grep would prepend from the environment (a context flag such as -A1
    prints the neighbour line; -q prints nothing, which would read as 0). Three flags make every byte matchable
    text, each for one binary: `-a` (a NUL makes the file "binary", and the host's embedded ugrep, called with
    -I, then prints nothing), `-U` (ugrep ignores LC_ALL and, without -U, a bracket class never matches an
    invalid UTF-8 byte, so a secret holding one Latin-1 byte counts 0) and `LC_ALL=C` (BSD grep in a UTF-8 locale
    skips a line holding an invalid byte). The order `-Ua` matters: in BSD grep `-U` after `-a` means "do not
    print binary lines" and the line numbers are lost.
    The second: `cut` keeps the text before the first `:` and `tr` drops every byte that is not a digit or a
    newline, so only line numbers reach the output. Measured on BSD grep 2.6.0 and ugrep 7.8.4 (the grep
    function of the Claude Code shell)."""
    rules = cases["host_rules"][host]
    rx, path = rules["secret_count_regex"], rules["settings_file"]
    # One shell call, two labelled numbers (HQ, 2026-11-14: no extra call, so no extra permission prompt):
    # `secrets <n>` and `non-text <n>`. The second counts three bytes a plain UTF-8 text file never holds: NUL,
    # 0xFE and 0xFF. It does not depend on grep. NUL: a UTF-16 or UTF-32 file holds one in almost every character
    # and its secrets count 0 in BSD grep (and, without a BOM, in ugrep too). 0xFE and 0xFF: the host's ugrep takes
    # a file that STARTS with FE FF or FF FE as UTF-16 and transcodes the rest even when it is UTF-8, so its
    # secrets count 0 there, with no NUL in the file (third verifier). A settings file the host can load holds
    # none of the three. A missing or unreadable file prints no `secrets` line and `non-text 0`.
    count = (f"GREP_OPTIONS= LC_ALL=C grep -UaciE '{rx}' {path} 2>/dev/null | sed 's/^/secrets /'; "
             f"{{ LC_ALL=C tr -cd '\\000\\376\\377' < {path}; }} 2>/dev/null | wc -c | sed 's/^ */non-text /'")
    return (count,
            f"GREP_OPTIONS= LC_ALL=C grep -UaniE '{rx}' {path} 2>/dev/null | LC_ALL=C cut -d: -f1 | tr -cd '0-9\\n'")


def render_host_tables(cases: dict[str, Any], host: str = "claude-code") -> str:
    """Markdown tables of the host rules with their origin, for references/hosts/<host>.md."""
    rules = cases["host_rules"][host]
    out: list[str] = []
    for kind, title in (("deny", "Deny (never runs)"), ("ask", "Ask (prompts in every mode that prompts; dontAsk denies instead)"), ("allow", "Allow (case record; the locked recipe only on a file route)")):
        out.append(f"### {title}")
        out.append("")
        out.append("| Rule | Why | Applies when |")
        out.append("|---|---|---|")
        for r in rules[kind]:
            why = r.get("category") or r.get("class") or r.get("recipe") or ""
            if r.get("stack") and r["stack"] != "any":
                why = f"{why} ({r['stack']})"
            if r.get("exception"):
                why = f"{why}; exception, listed last on purpose"
            when = r.get("when", "always")
            if r.get("omit_in_mode"):
                when = f"{when}; omitted in mode {r['omit_in_mode']}"
            if r.get("min_host_version"):
                when = f"{when}; Claude Code {r['min_host_version']}+"
            if r.get("verify_in"):
                # `verify_in` names the tier that is still to check the rule on a live session: until 2026-12-11 this
                # cell said "matching confirmed in T2", of rules no test had run
                when = f"{when}; matching to be verified in {r['verify_in']}"
            if r.get("placeholder"):
                when = f"{when}; placeholder, filled by the connect section"
            out.append(f"| `{r['rule']}` | {why} | {when} |")
        out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Route labels (D39)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Route:
    mode: str
    lock: str
    host_net: str


def label_rank(cases: dict[str, Any], route: Route) -> tuple[int, int, int]:
    axes = cases["labels"]["axes"]
    try:
        return (axes["mode"][route.mode], axes["lock"][route.lock], axes["host_net"][route.host_net])
    except KeyError as e:  # unknown label is never "better"
        raise ValueError(f"unknown route label {e}") from None


def swap_allowed(cases: dict[str, Any], current: Route, candidate: Route) -> bool:
    """Automatic swap only to a route that is equal or better on all three axes (D26, D39)."""
    a = label_rank(cases, current)
    b = label_rank(cases, candidate)
    return all(y >= x for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Host rule matching: an EMULATION of the Claude Code pattern syntax for the
# static tests (deny > ask > allow; `*` matches any text). The real behavior is
# still to be verified in T2 on a live session; this never replaces that check.
# ---------------------------------------------------------------------------
_RULE_RE = re.compile(r"^(?P<tool>Read|Edit|Bash|mcp__[A-Za-z0-9_<>-]+)(?:\((?P<pat>.*)\))?$")


def _bash_regex(pattern: str) -> re.Pattern[str]:
    parts = [re.escape(p) for p in pattern.split("*")]
    return re.compile("^" + ".*".join(parts) + "$", re.DOTALL)


def bash_rule_matches(rule: str, command: str) -> bool:
    m = _RULE_RE.match(rule)
    if not m or m.group("tool") != "Bash":
        return False
    pat = m.group("pat")
    if pat is None:
        return True
    return bool(_bash_regex(pat).match(command.strip()))


def decide_bash(cases: dict[str, Any], command: str, host: str = "claude-code", mode: str | None = None, route: str | None = "file") -> str:
    """deny | ask | allow | none for a Bash command under the host fragment (emulation)."""
    frag = host_fragment(cases, host, mode=mode, route=route)["permissions"]
    for kind in ("deny", "ask", "allow"):
        if any(bash_rule_matches(r, command) for r in frag[kind]):
            return kind
    return "none"


# ---------------------------------------------------------------------------
# D90: data MCP servers without a lock. A reference of what the connection check
# of every skill asks the model to do; the tests pin it, the model applies it.
# ---------------------------------------------------------------------------
def mcp_prefix(tool_names: list[str]) -> str:
    """The exact prefix shared by every tool of ONE server, between `mcp__` and the tool name.

    Several tools: the longest common text that ends at a `__` boundary, so a tool
    name that itself holds `__` never moves the cut. One tool: the text before its
    last `__` (the emulation's limit; in a session the host groups tools by server)."""
    if not tool_names or not all(n.startswith("mcp__") for n in tool_names):
        raise ValueError("MCP tool names start with mcp__")
    if len(tool_names) == 1:
        return tool_names[0][len("mcp__"):].rsplit("__", 1)[0]
    common = tool_names[0]
    for n in tool_names[1:]:
        i = 0
        while i < min(len(common), len(n)) and common[i] == n[i]:
            i += 1
        common = common[:i]
    cut = common.rfind("__")
    if cut <= len("mcp_"):
        raise ValueError("the tools share no server prefix")
    return common[len("mcp__"):cut]


def mcp_rule(prefix: str) -> str:
    return f"mcp__{prefix}__*"


def mcp_mark(cases: dict[str, Any], prefix: str) -> str:
    """The ask that stands where `mcp__<prefix>__*` stood once postgres_verify cleared the role (Decision 1 of
    2026-12-08): a tool name no server has, so it asks about nothing; the connection check reads it as the lock."""
    return f"mcp__{prefix}__{cases['host_rules']['claude-code']['verified_marker']}"


def _read_mcp_rule_check(output: str) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    kinds: dict[str, set[str]] = {"ask": set(), "allow": set(), "deny": set()}
    cut: dict[str, set[str]] = {"ask": set(), "allow": set(), "deny": set()}
    last: dict[str, str] = {}
    for line in output.splitlines():
        path, sep, token = line.rpartition(':"')     # at the last one: no token the command prints holds a colon
        if not sep:
            continue
        token = token.strip()
        whole, token = token.endswith('"'), token.rstrip('"')
        if whole and token in kinds:
            last[path] = token
        elif token.startswith("mcp__") and path in last:
            (kinds if whole else cut)[last[path]].add(token)
    return kinds, cut


def parse_mcp_rule_check(output: str) -> dict[str, set[str]]:
    """Read the output of host_rules.claude-code.mcp_rule_check: each rule belongs to the
    last of "ask"/"allow"/"deny" printed before it in the same file. Only a name printed whole, with its closing
    quote, is a rule here: a name printed cut is never a lock or a mark (fifth check of the independent verifier,
    2026-12-09: `mcp__supabase__*.x` under "ask", printed as `"mcp__supabase__*`, was read as the server's lock)."""
    return _read_mcp_rule_check(output)[0]


def cut_mcp_names(output: str) -> dict[str, set[str]]:
    """The names the command printed cut (no closing quote: the string went on with a character a rule name does
    not have, or past 200), under the key each one follows. They are rules to nobody but `allow_over`."""
    return _read_mcp_rule_check(output)[1]


def contract_rule_locked(cases: dict[str, Any], check_output: str) -> bool:
    """Does the output of mcp_rule_check show the ask rule of the metric contracts under "ask" or "deny" in some
    settings file? False makes every door run the connect section, which adds it (a project connected by an
    earlier version; founder, 2026-12-02, "Decisão 4", item 4)."""
    rule = cases["host_rules"]["claude-code"]["contract_rule"]
    last: dict[str, str] = {}
    for line in check_output.splitlines():
        path, sep, token = line.rpartition(':"')     # at the last one: no token the command prints holds a colon
        if not sep:
            continue
        token = token.strip().rstrip('"')
        if token in ("ask", "allow", "deny"):
            last[path] = token
        elif token == rule and last.get(path) in ("ask", "deny"):
            return True
    return False


def data_servers_without_lock(cases: dict[str, Any], session: dict[str, list[str]], registry_mcp: dict[str, list[str]],
                              route_prefixes: list[str], check_output: str) -> list[str]:
    """Prefixes of data servers with no ask or deny rule: each one makes the skill run the connect section (D90)."""
    sql_tools = set(cases["recipes"]["mcp"]["sql_tools"])
    rules = parse_mcp_rule_check(check_output)
    locked = rules["ask"] | rules["deny"]
    declined = set(registry_mcp.get("declined", []))
    known = set(registry_mcp.get("locked", [])) | set(route_prefixes)
    out = []
    for prefix, tools in session.items():
        if prefix in declined:
            continue
        is_data = prefix in known or any(t.rsplit("__", 1)[-1] in sql_tools for t in tools)
        if is_data and mcp_rule(prefix) not in locked and mcp_mark(cases, prefix) not in rules["ask"]:   # the mark counts only under "ask"
            out.append(prefix)
    return sorted(out)


def verified_servers(cases: dict[str, Any], check_output: str) -> list[str]:
    """Prefixes whose lock is the mark: the mark is under "ask" and the rule on every tool is under neither "ask" nor
    "deny". The status line says of these that dataStack's rule no longer asks on their queries; of any other, that every query asks."""
    rules = parse_mcp_rule_check(check_output)
    locked = rules["ask"] | rules["deny"]
    tail = "__" + cases["host_rules"]["claude-code"]["verified_marker"]
    prefixes = [r[len("mcp__"):-len(tail)] for r in rules["ask"] if r.endswith(tail)]
    return sorted(p for p in prefixes if mcp_rule(p) not in locked)


def allow_over(cases: dict[str, Any], check_output: str, prefix: str) -> list[str]:
    """The person's allows that would let a call of this server through once its rule on every tool left: any entry
    under "allow", in any settings file the check reads, that names the server. Every spelling the host honours
    (independent verifier, 2026-12-09, 2.1.337): `mcp__<prefix>` alone, `mcp__<prefix>__*`, a glob in the tool part,
    any one tool. While the rule stands they do nothing (ask wins over allow); the lift is not made when one exists.
    Not seen: a name written with JSON escapes, managed settings, a flag, the host's session "don't ask again"."""
    allowed = parse_mcp_rule_check(check_output)["allow"]
    name = f"mcp__{prefix}"
    # A cut name cannot be read whole, so it holds the lift whenever it could be a name of this server: it begins like
    # one, or it is itself a beginning of one (a JSON escape in the server part cuts it short: `"mcp__supa`).
    cut = [n for n in cut_mcp_names(check_output)["allow"] if n.startswith(name) or name.startswith(n)]
    return sorted([n for n in allowed if n == name or n.startswith(name + "__")] + cut)


def lift_verified(cases: dict[str, Any], settings: dict[str, Any], prefix: str, write_tools: list[str],
                  already_present: list[str] | tuple[str, ...] = (), *, check_output: str) -> tuple[dict[str, Any], list[str]]:
    """Reference of the one Edit of Step 7 that lifts the approval on every query (Decision 1 of 2026-12-08): in the
    `ask` list, `mcp__<prefix>__*` gives way to the mark and to one ask by name per tool sorted as a write (or not
    sorted, which the section sorts as a write). Returns the new settings and the entries that were already there.
    Refuses, changing nothing, when the rule is the person's (already present), is not in `ask`, or the check's output
    (required: a caller cannot leave it out) shows an allow of the person's that names the server. Who asked, the run,
    the mode and the warnings are conditions of the section's text that this function does not see."""
    import copy
    rule = mcp_rule(prefix)
    ask = settings.get("permissions", {}).get("ask", [])
    if rule in already_present or rule not in ask or allow_over(cases, check_output, prefix):
        return settings, []
    out = copy.deepcopy(settings)
    new: list[str] = []
    already: list[str] = []
    for entry in dict.fromkeys([mcp_mark(cases, prefix)] + [f"mcp__{prefix}__{t}" for t in write_tools]):
        (already if entry in ask else new).append(entry)
    at = ask.index(rule)
    out["permissions"]["ask"] = ask[:at] + new + [r for r in ask[at + 1:] if r != rule]
    return out, already


def relock_marks(cases: dict[str, Any], settings: dict[str, Any], write_tools: dict[str, list[str]] | None = None,
                 already_present: list[str] | tuple[str, ...] = ()) -> dict[str, Any]:
    """What the Edit of a first run or of a reconfigure run does before anything is verified: every mark in the `ask`
    list leaves and its server gets `mcp__<prefix>__*` back, the route server or any other; the asks by name the
    earlier registry's `tools.write` gave a lifted server (`write_tools` maps a prefix to them) leave with the mark,
    except those in its `added.already_present`, so the next lift and Undo start from what the person had. A short
    run does not do this: there the mark is the lock. Every other entry stays as it is, a repeated one included."""
    import copy
    out = copy.deepcopy(settings)
    ask = out.get("permissions", {}).get("ask")
    if not ask:
        return out
    tail = "__" + cases["host_rules"]["claude-code"]["verified_marker"]
    lifted = [r[len("mcp__"):-len(tail)] for r in ask if isinstance(r, str) and r.startswith("mcp__") and r.endswith(tail)]
    ours = {f"mcp__{p}__{t}" for p in lifted for t in (write_tools or {}).get(p, [])} - set(already_present)
    new: list[Any] = []
    for r in ask:
        if isinstance(r, str) and r.startswith("mcp__") and r.endswith(tail):
            r = mcp_rule(r[len("mcp__"):-len(tail)])
            if r in new or r in ask:
                continue                       # the rule is already there (a mark twice, or beside its own rule)
        elif isinstance(r, str) and r in ours:
            continue
        new.append(r)
    out["permissions"]["ask"] = new
    return out


def with_mcp_rules(fragment: dict[str, Any], mcp_locked: list[str] | tuple[str, ...] = ()) -> dict[str, Any]:
    """The static fragment (the file the connect section copies) plus one ask `mcp__<prefix>__*` per server in the
    registry's `mcp.locked` (D68, D90). The copied file never carries these rules; the registry does."""
    import copy
    out = copy.deepcopy(fragment)
    for prefix in mcp_locked:
        rule = mcp_rule(prefix)
        if rule not in out["permissions"]["ask"]:
            out["permissions"]["ask"].append(rule)
    return out


_KINDS = ("deny", "ask", "allow")


def _ours_before(earlier: dict[str, Any]) -> list[tuple[str, str]]:
    """(list, rule) pairs dataStack put: the entries of the earlier copied fragment, each in the list that copy has
    it in, plus the asks of its mcp.locked; minus what the registry lists as already present."""
    empty = {"permissions": {"deny": [], "ask": [], "allow": []}}
    theirs = set(earlier.get("already_present", []))
    static = (earlier.get("fragment") or empty)["permissions"]
    pairs = [(kind, r) for kind in _KINDS for r in static.get(kind, []) if r not in theirs]
    pairs += [("ask", mcp_rule(p)) for p in earlier.get("mcp_locked", []) if mcp_rule(p) not in theirs]
    return pairs


def orphan_rules(earlier: dict[str, Any] | None, fragment: dict[str, Any]) -> list[tuple[str, str]]:
    """Rules an upgrade of dataStack leaves behind (post-commit review of 8b786fb, finding 11), as (list, rule)
    pairs: entries of the fragment the earlier run copied that dataStack put (not in its already_present) and that
    the new static fragment no longer carries IN THAT LIST. The connect section removes exactly these in the same
    Edit, each only from its own list: the same text in another list (the person's `allow` beside a fragment `ask`)
    is the person's and stays. A rule of the person identical to one of the fragment (in already_present) is never
    one of them; mcp asks are not part of the static fragment and never leave here."""
    if earlier is None:
        return []
    return [(kind, r) for kind, r in _ours_before(earlier)
            if not r.startswith("mcp__") and r not in fragment["permissions"].get(kind, [])]


def apply_fragment(settings: dict[str, Any], fragment: dict[str, Any], mcp_locked: list[str] | tuple[str, ...] = (),
                   earlier: dict[str, Any] | None = None, marks: dict[str, Any] | None = None) -> tuple[dict[str, Any], list[str], list[str]]:
    """Reference of the connect section's Edit (D62 item 5, D91): add the three lists without duplicates and drop
    every allow that names psql. Returns the new settings, the entries already present (added.already_present)
    and the allows removed. The person's other keys and entries are untouched.

    `earlier` is an earlier registry of the project ({"fragment": <the fragment that run copied>, "mcp_locked": [...],
    "already_present": [...]}): its already_present is kept, and an entry of *its* copied fragment or an ask of its
    mcp.locked that it did not list there was put by dataStack, so it is never already present. The earlier copy, not
    the current fragment: after an upgrade a rule new in the fragment that the person already had stays theirs.
    No earlier copy (missing file) = no entry of it counts as ours.

    Upgrade (finding 11): the entries of `orphan_rules(earlier, fragment)` leave the settings in the same Edit,
    and the returned already_present keeps only entries the new fragment (static or mcp) still carries, so the
    registry's `added` describes the new copy (an mcp ask the person had stays listed). The person's rule, in already_present, stays in the settings."""
    import copy
    ours_before: set[tuple[str, str]] = set()
    orphans: set[tuple[str, str]] = set()
    if earlier is not None:
        ours_before = set(_ours_before(earlier))
        orphans = set(orphan_rules(earlier, fragment))
    if marks is not None:
        # A short run (a new data server, a lock of an earlier version): a server whose mark is in the `ask` list keeps
        # the mark as its lock and gets no `mcp__<prefix>__*`. `marks` is the cases file; a first run or a reconfigure
        # run passes none, after `relock_marks`.
        held = set(settings.get("permissions", {}).get("ask", []))
        mcp_locked = [p for p in mcp_locked if mcp_mark(marks, p) not in held]
    fragment = with_mcp_rules(fragment, mcp_locked)
    carried = {r for kind in ("deny", "ask", "allow") for r in fragment["permissions"][kind]}
    out = copy.deepcopy(settings)
    perms = out.setdefault("permissions", {})
    already: list[str] = [r for r in earlier.get("already_present", []) if r in carried or r.startswith("mcp__")] if earlier is not None else []
    removed = [r for r in perms.get("allow", []) if "psql" in r]
    if removed:
        perms["allow"] = [r for r in perms["allow"] if "psql" not in r]
    for kind in _KINDS:
        if kind in perms and orphans:
            perms[kind] = [r for r in perms[kind] if (kind, r) not in orphans]
    for kind in ("deny", "ask", "allow"):
        current = perms.setdefault(kind, [])
        for rule in fragment["permissions"][kind]:
            if rule in current:
                if (kind, rule) not in ours_before and rule not in already:
                    already.append(rule)
            else:
                current.append(rule)
    return out, already, removed


def undo_fragment(settings: dict[str, Any], fragment: dict[str, Any], already_present: list[str],
                  mcp_locked: list[str] | tuple[str, ...] = (), write_tools: dict[str, list[str]] | None = None,
                  cases: dict[str, Any] | None = None) -> dict[str, Any]:
    """Reference of ds-connect Undo (D91): remove every entry of the fragment and, for every server of the registry's
    `mcp.locked`, its `mcp__<prefix>__*`, its mark and the asks by name on its alias's `tools.write` (`write_tools`
    maps a prefix to them; the last two exist only where the approval on every query was lifted, Decision 1 of
    2026-12-08), except those already present before."""
    import copy
    cases = cases or load_cases()
    fragment = with_mcp_rules(fragment, mcp_locked)
    for prefix in mcp_locked:
        for entry in [mcp_mark(cases, prefix)] + [f"mcp__{prefix}__{t}" for t in (write_tools or {}).get(prefix, [])]:
            if entry not in fragment["permissions"]["ask"]:
                fragment["permissions"]["ask"].append(entry)
    out = copy.deepcopy(settings)
    perms = out.get("permissions", {})
    for kind in ("deny", "ask", "allow"):
        if kind in perms:
            ours = set(fragment["permissions"][kind]) - set(already_present)
            perms[kind] = [r for r in perms[kind] if r not in ours]
    return out


def tool_effect(cases: dict[str, Any], vendor: str, tool: str) -> str:
    """sql | read | write for one tool of a vendor's server; a tool in no list is a possible write (A2, D32)."""
    eff = cases["recipes"]["mcp"]["tool_effects"].get(vendor, {})
    for kind in ("sql", "read", "write"):
        if tool in eff.get(kind, []):
            return kind
    return "write"


# ---------------------------------------------------------------------------
# Reference classifier for gate 1 (sqlglot). Coherence check for the table.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Verdict:
    passes: bool
    category: int | None
    reason: str


_SIDE_EFFECT_FUNCS = {
    "nextval", "setval", "pg_terminate_backend", "pg_cancel_backend", "pg_reload_conf",
    "pg_rotate_logfile", "pg_switch_wal", "pg_create_restore_point", "pg_promote",
}
_LOCK_FUNCS = {"pg_advisory_lock", "pg_advisory_xact_lock", "pg_try_advisory_lock", "pg_advisory_lock_shared"}
_STATE_FUNCS = {"set_config"}
_FILE_NET_FUNCS = {
    "read_csv", "read_csv_auto", "read_parquet", "read_json", "read_json_auto", "read_json_objects",
    "read_text", "read_blob", "glob", "pg_read_file", "pg_read_binary_file", "pg_ls_dir",
    "pg_stat_file", "lo_import", "lo_export", "lo_get", "lo_put", "lo_unlink", "dblink", "dblink_exec",
    "dblink_connect", "http_request", "http_get", "http_post", "http_put", "http_delete", "httpfs",
}
_COMMAND_CATEGORY = [
    (re.compile(r"^\s*EXPLAIN\b(?!.*\bANALYZE\b)", re.I | re.S), None),  # EXPLAIN without ANALYZE passes
    (re.compile(r"^\s*EXPLAIN\b", re.I), 2),
    (re.compile(r"^\s*(CALL|EXECUTE|EXEC|PREPARE|DO|DECLARE|BEGIN\s+ATOMIC)\b", re.I), 2),
    (re.compile(r"^\s*LOCK\b", re.I), 3),
    (re.compile(r"^\s*(SET|RESET|ALTER\s+SESSION|USE|BEGIN|START|COMMIT|ROLLBACK|ATTACH|DETACH|INSTALL|LOAD|PRAGMA|CREATE\s+SECRET)\b", re.I), 4),
    (re.compile(r"^\s*(COPY|UNLOAD|EXPORT|IMPORT|PUT|GET)\b", re.I), 6),
    (re.compile(r"^\s*(VACUUM|ANALYZE|OPTIMIZE|REFRESH|CACHE|UNCACHE|REINDEX|CHECKPOINT|FORCE\s+CHECKPOINT|MSCK|CLUSTER)\b", re.I), 7),
]


def classify(sql: str, dialect: str) -> Verdict:
    """Reference gate 1 verdict: passes only for one read statement with no write anywhere."""
    import sqlglot
    from sqlglot import exp
    from sqlglot.errors import ParseError

    try:
        statements = sqlglot.parse(sql, read=dialect)
    except ParseError as e:
        return Verdict(False, 8, f"parse failed: {str(e).splitlines()[0][:80]}")
    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        return Verdict(False, 2, f"{len(statements)} statements")
    root = statements[0]

    # Unsupported syntax falls back to Command: classify by the leading keyword.
    if isinstance(root, exp.Command):
        text = sql.strip()
        for rx, cat in _COMMAND_CATEGORY:
            if rx.match(text):
                if cat is None:
                    return Verdict(True, None, "EXPLAIN without ANALYZE")
                return Verdict(False, cat, f"command keyword -> category {cat}")
        return Verdict(False, 8, "unknown command")

    # Write verbs and DDL anywhere (category 1), including inside CTEs.
    write_types = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter, exp.Grant, exp.TruncateTable, exp.Into)
    for node in root.walk():
        if isinstance(node, write_types):
            return Verdict(False, 1, f"{type(node).__name__} inside the statement")
    if isinstance(root, exp.Select) and root.args.get("into") is not None:
        return Verdict(False, 1, "SELECT INTO")

    # Locks (category 3).
    for node in root.walk():
        if isinstance(node, exp.Lock):
            return Verdict(False, 3, "FOR UPDATE/SHARE")

    # Session or server state (category 4).
    state_types = tuple(t for t in (getattr(exp, n, None) for n in ("Set", "Transaction", "Commit", "Rollback", "Attach", "Detach", "Pragma", "Use", "AlterSession")) if t is not None)
    if isinstance(root, state_types):
        return Verdict(False, 4, type(root).__name__)

    # File, network, remote (category 6) and maintenance (category 7) root nodes.
    file_types = tuple(t for t in (getattr(exp, n, None) for n in ("Copy", "Export", "Unload")) if t is not None)
    if isinstance(root, file_types):
        return Verdict(False, 6, type(root).__name__)
    maint_types = tuple(t for t in (getattr(exp, n, None) for n in ("Analyze", "Cache", "Uncache", "Refresh", "Vacuum")) if t is not None)
    if isinstance(root, maint_types):
        return Verdict(False, 7, type(root).__name__)

    # Functions by name: side effects, locks, state, file/network, unknown.
    for node in root.walk():
        if isinstance(node, exp.ReadCSV):
            return Verdict(False, 6, "read_csv")
        if isinstance(node, exp.Func):
            name = (node.sql_name() if not isinstance(node, exp.Anonymous) else node.name).lower()
            if name in _LOCK_FUNCS:
                return Verdict(False, 3, name)
            if name in _STATE_FUNCS:
                return Verdict(False, 4, name)
            if name in _SIDE_EFFECT_FUNCS or name.startswith("system$"):
                return Verdict(False, 5, name)
            if name in _FILE_NET_FUNCS:
                return Verdict(False, 6, name)
            if isinstance(node, exp.Anonymous):
                return Verdict(False, 8, f"unknown function {name}")
        if isinstance(node, exp.Table):
            tname = node.name or ""
            if "://" in tname or tname.lower().endswith((".csv", ".parquet", ".json", ".xlsx")) or tname.startswith(("/", "./", "../", "~")):
                return Verdict(False, 6, f"path or URL as table: {tname}")

    read_roots = (exp.Select, exp.Union, exp.Values, exp.Show, exp.Describe)
    set_op = getattr(exp, "SetOperation", None)
    if set_op is not None:
        read_roots = read_roots + (set_op,)
    if isinstance(root, read_roots):
        return Verdict(True, None, type(root).__name__)
    return Verdict(False, 8, f"root {type(root).__name__} is not a read statement")


def coherence_report(cases: dict[str, Any]) -> list[str]:
    """Every negative must pass; every category case must not. Returns the disagreements."""
    problems: list[str] = []
    for n in cases["gate1"]["negatives"]:
        v = classify(n["sql"], n["dialect"])
        if not v.passes:
            problems.append(f"negative blocked: {n['sql']!r} -> {v}")
    for cat in cases["gate1"]["categories"]:
        for c in cat["cases"]:
            v = classify(c["sql"], c["dialect"])
            if v.passes:
                problems.append(f"category {cat['category']} case passed: {c['sql']!r} -> {v}")
    return problems


if __name__ == "__main__":  # small CLI for maintainers
    import sys

    cases = load_cases()
    if len(sys.argv) > 1 and sys.argv[1] == "fragment":
        print(json.dumps(host_fragment(cases), indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "core":
        print(render_core_categories(cases))
    else:
        probs = coherence_report(cases)
        print("\n".join(probs) if probs else "gate 1 table coherent with the reference classifier")
        sys.exit(1 if probs else 0)
