#!/usr/bin/env bash
# ds-hook-lib.sh: the JSON reader and the state helpers of dataStack's hooks.
# Sourced by bin/ds-hook, never executed. Mechanism mirrors gstack's
# careful/bin/hook-extract.sh (one shared copy; python3 first, node as the
# fallback; the caller decides what a missing reader means).
#
# Why a reader at all: a hook gets its input as JSON on stdin and bash cannot
# parse JSON. python3 ships with macOS and most Linux distributions; node ships
# with Claude Code's own install on many machines. Neither is installed by
# dataStack. Without both, `setup` registers no hook and says so.
#
# The programs below exist twice, once per language. For every value a hook
# acts on (ids, the statement, its hash, the text of a result, the servers the
# lock names, the settings file) they print the same bytes for the same input;
# tests/t0/test_hooks_evidence.py runs both and compares. They never print a
# value re-serialized from a number, so the two languages' number formats
# cannot differ in anything a hook reads.

DS_STATE_DIR="${DS_STATE_DIR:-${HOME:-}/.datastack}"
DS_HOOK_STATE="$DS_STATE_DIR/hooks"
# The skills of the package, the root included (one rule: every skill of dataStack holds that read back from the
# moment it loads): each declares one hook, the refusal of a shell read of what no skill may read. Loading one marks the session with `reads`, and from then on the hook of its frontmatter and
# the PreToolUse of the settings refuse that read. Until 2026-12-08 one more constant named the skill whose load armed
# a freeze, a snapshot, a query budget, an evidence log and a held ending; they left with the reset of v0.0.1.
DS_READS_SKILLS="datastack ds-connect ds-investigate ds-review-change"
# What `setup` registers in the Claude Code settings, as EVENT:MODE: the
# PreToolUse of the settings gives the refusal where a frontmatter hook does not run, inside a subagent and after a
# resume, and the PostToolUse marks a session that loaded a skill through the Skill tool. The other two do
# nothing since 2026-12-08; they stay registered so that a settings file written by an earlier `setup` and one written
# today are the same.
DS_HOOK_EVENTS="PreToolUse:pre PostToolUse:post PostToolUseFailure:post-failure Stop:stop"
DS_HOOK_TIMEOUT=25         # seconds; cases.yaml hooks.registration_timeout_s (a T0 test keeps the two equal)
DS_HOOK_DEADLINE=20        # seconds; cases.yaml hooks.deadline_s: a hook ends by itself before the host kills it

ds_reader() {            # prints python3 | node | nothing
  if command -v python3 >/dev/null 2>&1 && python3 -c 'import json, hashlib' >/dev/null 2>&1; then printf 'python3'; return 0; fi
  if command -v node >/dev/null 2>&1; then printf 'node'; return 0; fi
  return 1
}

_DS_PY='
import hashlib, json, re, sys
prog, args = sys.argv[1], sys.argv[2:]
out = sys.stdout.buffer
def bad_constant(name):
    raise ValueError(name)
def load(text):
    return json.loads(text, parse_constant=bad_constant)
def utf8(s):
    return re.sub("[\ud800-\udfff]", "�", s).encode("utf-8")
def result_text(r):
    if isinstance(r, str):
        return r
    if isinstance(r, list):
        return "\n".join(b["text"] for b in r if isinstance(b, dict) and isinstance(b.get("text"), str))
    if isinstance(r, dict) and isinstance(r.get("content"), list):
        return result_text(r["content"])
    return ""
def statement(d):
    i = d.get("tool_input")
    if isinstance(i, dict):
        for k in ("query", "sql", "statement"):
            if isinstance(i.get(k), str):
                return i[k]
    return ""
def get(d, path):
    if path == "@result_text":
        return result_text(d.get("tool_response"))
    if path == "@statement":
        return statement(d)
    if path == "@statement_sha256":
        return hashlib.sha256(utf8(statement(d)).rstrip(b"\n")).hexdigest()
    if path == "@background_running":
        t = d.get("background_tasks")
        return "1" if isinstance(t, list) and any(isinstance(x, dict) and x.get("type") == "subagent" and x.get("status") == "running" for x in t) else ""
    if path == "@tool_use_tag":
        v = d.get("tool_use_id")
        return hashlib.sha256(utf8(v if isinstance(v, str) else "")).hexdigest()[:4]
    for part in path.split("."):
        d = d.get(part) if isinstance(d, dict) else None
    return d if isinstance(d, str) else ""
if prog == "fields":
    try:
        d = load(sys.stdin.buffer.read().decode("utf-8"))
    except ValueError:
        sys.exit(1)
    if not isinstance(d, dict):
        sys.exit(3)
    for p in args:
        out.write(utf8(get(d, p)) + b"\0")
elif prog == "sha256":
    out.write(hashlib.sha256(sys.stdin.buffer.read().rstrip(b"\n")).hexdigest().encode())
elif prog == "same-content":
    # same-content FILE: is tool_input.content, written as UTF-8, byte for byte that file? exit 0 yes, 4 no.
    try:
        d = load(sys.stdin.buffer.read().decode("utf-8"))
    except ValueError:
        sys.exit(1)
    i = d.get("tool_input") if isinstance(d, dict) else None
    c = i.get("content") if isinstance(i, dict) else None
    try:
        same = isinstance(c, str) and c.encode("utf-8") == open(args[0], "rb").read()
    except (OSError, ValueError):
        same = False
    sys.exit(0 if same else 4)
elif prog == "line":
    o = {}
    for a in args:
        k, _, rest = a.partition("=")
        t, _, v = rest.partition(":")
        at = o
        *parents, leaf = k.split(".")
        for p in parents:
            at = at.setdefault(p, {})
        at[leaf] = v if t == "s" else load(v)
    out.write(utf8(json.dumps(o, ensure_ascii=False, separators=(",", ":"))) + b"\n")
elif prog == "ask-servers":
    for path in args:
        try:
            d = load(open(path, encoding="utf-8").read())
        except (OSError, ValueError):
            continue
        ask = d.get("permissions", {}).get("ask") if isinstance(d, dict) and isinstance(d.get("permissions"), dict) else None
        for r in ask if isinstance(ask, list) else []:
            m = re.fullmatch(r"mcp__(.+)__\*", r, re.S) if isinstance(r, str) else None
            if m and "\n" not in m.group(1):
                out.write(utf8(m.group(1)) + b"\n")
elif prog == "rule-held":
    # rule-held RULE FILE...   prints `held` when some file has RULE, as written, under permissions.ask or permissions.deny
    for path in args[1:]:
        try:
            d = load(open(path, encoding="utf-8-sig").read())   # the host reads a settings file that starts with a byte order mark
        except (OSError, ValueError):
            continue
        perms = d.get("permissions") if isinstance(d, dict) else None
        if any(isinstance(perms.get(kind), list) and args[0] in perms[kind] for kind in ("ask", "deny")) if isinstance(perms, dict) else False:
            out.write(b"held\n")
            break
elif prog == "settings-hooks":
    # settings-hooks FILE on|off TIMEOUT HOOK_PATH EVENT:MODE...   prints the new settings; exit 10 = nothing to change.
    # Ours is exactly the hook object whose command is the one this install registers for HOOK_PATH.
    path, switch, timeout, hook = args[0], args[1], int(args[2]), args[3]
    try:
        text = open(path, encoding="utf-8").read()
    except FileNotFoundError:
        text = ""
    except (OSError, ValueError):
        sys.exit(1)
    def finite(s):
        f = float(s)
        if f != f or f in (float("inf"), float("-inf")):
            raise ValueError(s)
        return f
    try:
        d = json.loads(text, parse_constant=bad_constant, parse_float=finite) if text.strip() else {}
    except ValueError:
        sys.exit(1)
    if not isinstance(d, dict) or not isinstance(d.get("hooks", {}), dict):
        sys.exit(3)
    before = json.dumps(d, ensure_ascii=False, sort_keys=True)
    prefix = "test -x \"" + hook + "\" || exit 0; exec bash \"" + hook + "\" "
    hooks = d.get("hooks", {})
    for event in list(hooks):
        if not isinstance(hooks[event], list):
            sys.exit(3)
        groups = []
        for g in hooks[event]:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                kept = [h for h in g["hooks"] if not (isinstance(h, dict) and isinstance(h.get("command"), str) and h["command"].startswith(prefix))]
                if len(kept) != len(g["hooks"]):
                    if not kept:
                        continue
                    g = dict(g, hooks=kept)
            groups.append(g)
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if switch == "on":
        for pair in args[4:]:
            event, _, mode = pair.partition(":")
            h = [{"type": "command", "command": prefix + mode, "timeout": timeout}]
            hooks.setdefault(event, []).append({"hooks": h} if event == "Stop" else {"matcher": "*", "hooks": h})
    if hooks:
        d["hooks"] = hooks
    else:
        d.pop("hooks", None)
    if json.dumps(d, ensure_ascii=False, sort_keys=True) == before and text.strip():
        sys.exit(10)
    out.write(utf8(json.dumps(d, ensure_ascii=False, indent=2)) + b"\n")
else:
    sys.exit(2)
'

_DS_JS='
const crypto = require("crypto"), fs = require("fs");
const [prog, ...args] = process.argv.slice(1);
const isObj = v => v !== null && typeof v === "object" && !Array.isArray(v);
const own = (o, k) => isObj(o) && Object.prototype.hasOwnProperty.call(o, k) ? o[k] : undefined;
const utf8 = s => Buffer.from(s, "utf8");
const stripNl = b => { let n = b.length; while (n > 0 && b[n - 1] === 10) n--; return b.subarray(0, n); };
const sha = b => crypto.createHash("sha256").update(b).digest("hex");
const resultText = r => typeof r === "string" ? r
  : Array.isArray(r) ? r.filter(b => isObj(b) && typeof own(b, "text") === "string").map(b => own(b, "text")).join("\n")
  : (isObj(r) && Array.isArray(own(r, "content"))) ? resultText(own(r, "content")) : "";
const statement = d => { const i = own(d, "tool_input"); if (isObj(i)) for (const k of ["query", "sql", "statement"]) if (typeof own(i, k) === "string") return own(i, k); return ""; };
const get = (d, path) => {
  if (path === "@result_text") return resultText(own(d, "tool_response"));
  if (path === "@statement") return statement(d);
  if (path === "@statement_sha256") return sha(stripNl(utf8(statement(d))));
  if (path === "@background_running") { const t = own(d, "background_tasks"); return Array.isArray(t) && t.some(x => own(x, "type") === "subagent" && own(x, "status") === "running") ? "1" : ""; }
  if (path === "@tool_use_tag") { const v = own(d, "tool_use_id"); return sha(utf8(typeof v === "string" ? v : "")).slice(0, 4); }
  for (const part of path.split(".")) d = own(d, part);
  return typeof d === "string" ? d : "";
};
const stdin = () => fs.readFileSync(0);
const strict = path => new TextDecoder("utf-8", { fatal: true }).decode(fs.readFileSync(path));   // an invalid byte throws, as in the other reader
const unsafeNumber = v => Array.isArray(v) ? v.some(unsafeNumber) : isObj(v) ? Object.keys(v).some(k => unsafeNumber(v[k])) : (typeof v === "number" && (!Number.isFinite(v) || (Number.isInteger(v) && !Number.isSafeInteger(v))));
if (prog === "fields") {
  let d; try { d = JSON.parse(stdin().toString("utf8")); } catch (e) { process.exit(1); }
  if (!isObj(d)) process.exit(3);
  process.stdout.write(Buffer.concat(args.map(p => Buffer.concat([utf8(get(d, p)), Buffer.from([0])]))));
} else if (prog === "sha256") {
  process.stdout.write(sha(stripNl(stdin())));
} else if (prog === "same-content") {
  let d; try { d = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(stdin())); } catch (e) { process.exit(1); }
  const c = own(own(d, "tool_input"), "content");
  let same = false;   // a lone surrogate has no UTF-8 form: never the same as a file
  try { same = typeof c === "string" && !/[\ud800-\udbff](?![\udc00-\udfff])|(?<![\ud800-\udbff])[\udc00-\udfff]/.test(c) && Buffer.compare(utf8(c), fs.readFileSync(args[0])) === 0; } catch (e) { same = false; }
  process.exit(same ? 0 : 4);
} else if (prog === "line") {
  const o = new Map();
  for (const a of args) {
    const i = a.indexOf("="), k = a.slice(0, i), rest = a.slice(i + 1), j = rest.indexOf(":"), t = rest.slice(0, j), v = rest.slice(j + 1);
    const parts = k.split("."), leaf = parts.pop(); let at = o;
    for (const p of parts) { if (!at.has(p)) at.set(p, new Map()); at = at.get(p); }
    at.set(leaf, t === "s" ? JSON.stringify(v) : JSON.stringify(JSON.parse(v)));
  }
  const dump = m => "{" + [...m].map(([k, v]) => JSON.stringify(k) + ":" + (v instanceof Map ? dump(v) : v)).join(",") + "}";
  process.stdout.write(utf8(dump(o) + "\n"));
} else if (prog === "ask-servers") {
  for (const path of args) {
    let d; try { d = JSON.parse(strict(path)); } catch (e) { continue; }
    const ask = own(own(d, "permissions"), "ask");
    for (const r of Array.isArray(ask) ? ask : []) { const m = typeof r === "string" && /^mcp__([\s\S]+)__\*$/.exec(r); if (m && !m[1].includes("\n")) process.stdout.write(utf8(m[1] + "\n")); }
  }
} else if (prog === "rule-held") {
  for (const path of args.slice(1)) {
    let d; try { d = JSON.parse(strict(path)); } catch (e) { continue; }
    const perms = own(d, "permissions");
    if (["ask", "deny"].some(kind => { const rules = own(perms, kind); return Array.isArray(rules) && rules.includes(args[0]); })) { process.stdout.write("held\n"); break; }
  }
} else if (prog === "settings-hooks") {
  const [path, sw, timeout, hook] = [args[0], args[1], parseInt(args[2], 10), args[3]];
  let text = ""; try { text = strict(path); } catch (e) { if (e.code !== "ENOENT") process.exit(1); }
  let d; try { d = text.trim() ? JSON.parse(text) : {}; } catch (e) { process.exit(1); }
  if (!isObj(d) || !(own(d, "hooks") === undefined || isObj(own(d, "hooks")))) process.exit(3);
  if (unsafeNumber(d)) process.exit(1);     // an integer this language would round is never rewritten
  const sorted = v => Array.isArray(v) ? v.map(sorted) : isObj(v) ? Object.keys(v).sort().reduce((o, k) => (o[k] = sorted(v[k]), o), {}) : v;
  const before = JSON.stringify(sorted(d));
  const prefix = "test -x \"" + hook + "\" || exit 0; exec bash \"" + hook + "\" ";
  const hooks = own(d, "hooks") || {};
  for (const event of Object.keys(hooks)) {
    if (!Array.isArray(hooks[event])) process.exit(3);
    const groups = [];
    for (let g of hooks[event]) {
      if (isObj(g) && Array.isArray(own(g, "hooks"))) {
        const kept = g.hooks.filter(h => !(isObj(h) && typeof own(h, "command") === "string" && h.command.startsWith(prefix)));
        if (kept.length !== g.hooks.length) { if (!kept.length) continue; g = Object.assign({}, g, { hooks: kept }); }
      }
      groups.push(g);
    }
    if (groups.length) hooks[event] = groups; else delete hooks[event];
  }
  if (sw === "on") for (const pair of args.slice(4)) {
    const i = pair.indexOf(":"), event = pair.slice(0, i), mode = pair.slice(i + 1);
    const h = [{ type: "command", command: prefix + mode, timeout }];
    (hooks[event] = own(hooks, event) || []).push(event === "Stop" ? { hooks: h } : { matcher: "*", hooks: h });
  }
  if (Object.keys(hooks).length) d.hooks = hooks; else delete d.hooks;
  if (JSON.stringify(sorted(d)) === before && text.trim()) process.exit(10);
  process.stdout.write(utf8(JSON.stringify(d, null, 2) + "\n"));
} else process.exit(2);
'

# ds_json PROGRAM [ARG...]   stdin and stdout pass through. Returns 1 with no
# reader, or the reader's own failure (a payload that is not a JSON object).
ds_json() {
  case "${DS_READER:=$(ds_reader)}" in
    python3) python3 -c "$_DS_PY" "$@" ;;
    node) node -e "$_DS_JS" "$@" ;;
    *) return 1 ;;
  esac
}

# Session state lives outside the checkout and outside the project:
#   ~/.datastack/hooks/<session id>/reads          a skill of DS_READS_SKILLS loaded in this session
#   ~/.datastack/hooks/<session id>/armed          the same, in a session the ds-investigate of before 2026-12-08 loaded in
#   ~/.datastack/hooks/<session id>/fired.<mode>   that mode ran in this session at least once
#   ~/.datastack/hooks/errors                      one line each time a hook stopped at its own deadline
# A session id is used as a directory name only when it is a plain token.
ds_session_dir() {
  case "$1" in ''|*[!A-Za-z0-9_-]*) return 1 ;; esac
  printf '%s/%s' "$DS_HOOK_STATE" "$1"
}

# The markers of a session: `reads`, and `armed` (the default here), which a session of before 2026-12-08 may still carry.
ds_armed() { [ -f "$(ds_session_dir "$1")/${2:-armed}" ]; }   # SESSION_ID [MARKER]

# Nothing armed anywhere: every hook leaves before it reads its input.
ds_any_armed() {         # [MARKER]
  local f
  for f in "$DS_HOOK_STATE"/*/"${1:-armed}"; do [ -f "$f" ] && return 0; done
  return 1
}

# Can this input belong to an armed session? Answered without the reader, so a session that never loaded the skill
# pays a `grep`, not an interpreter start, on every tool call. It may say yes for a session that is not armed (the
# reader decides after); it never says no for one that is: the real id is among the ids the text shows.
ds_maybe_armed() {       # PAYLOAD [MARKER]
  local id
  while IFS= read -r id; do
    id="${id#*:}"; id="${id#"${id%%[!$' \t']*}"}"; id="${id#\"}"; id="${id%\"}"
    ds_armed "$id" "${2:-armed}" && return 0
  done < <(printf '%s' "$1" | LC_ALL=C grep -oE '"session_id":[[:space:]]*"[A-Za-z0-9_-]+"')
  return 1
}

# ds_normalize PATH BASE: an absolute path with `.` and `..` resolved by text, then every directory that exists
# resolved for real, so a link on the way cannot carry a read or a write somewhere else. Prints nothing and
# returns 1 when the path climbs above the root, holds a line break, or its existing part cannot be entered.
ds_normalize() {
  local path="$1" base="$2" part parts out=() existing rest=() i
  case "$path" in *$'\n'*) return 1 ;; /*) ;; *) path="$base/$path" ;; esac
  IFS=/ read -r -a parts <<< "$path"
  for part in ${parts[@]+"${parts[@]}"}; do
    case "$part" in ''|.) ;; ..) [ "${#out[@]}" -gt 0 ] || return 1; unset 'out[${#out[@]}-1]' ;; *) out+=("$part") ;; esac
  done
  i="${#out[@]}"
  existing="/$(IFS=/; printf '%s' "${out[*]}")"
  while [ "$i" -gt 0 ] && [ ! -d "$existing" ]; do
    i=$((i - 1))
    rest=("${out[$i]}" ${rest[@]+"${rest[@]}"})
    existing="/$(IFS=/; printf '%s' "${out[*]:0:$i}")"
  done
  existing="$(cd -P "$existing" 2>/dev/null && pwd)" || return 1
  # A link where a folder of the path would be made (a link to nowhere, or to a file) could carry the write elsewhere.
  if [ "${#rest[@]}" -gt 1 ] && [ -L "${existing%/}/${rest[0]}" ]; then return 1; fi
  if [ "${#rest[@]}" -gt 0 ]; then printf '%s/%s' "${existing%/}" "$(IFS=/; printf '%s' "${rest[*]}")"; else printf '%s' "$existing"; fi
}

# The project a session works in: the folder the host started the session in (it hands every hook
# CLAUDE_PROJECT_DIR, where the session's `.claude/` and `.datastack/` live), else the nearest folder at or above
# the working directory that holds `.datastack` or `.git`, else the working directory itself. Resolved for real.
ds_project_root() {  # CWD
  local dir at
  if [ -n "${CLAUDE_PROJECT_DIR:-}" ] && dir="$(cd -P "$CLAUDE_PROJECT_DIR" 2>/dev/null && pwd)"; then printf '%s' "$dir"; return 0; fi
  dir="$(cd -P "$1" 2>/dev/null && pwd)" || return 1
  at="$dir"
  while [ -n "$at" ] && [ "$at" != / ]; do
    if [ -e "$at/.datastack" ] || [ -e "$at/.git" ]; then printf '%s' "$at"; return 0; fi
    at="$(dirname "$at")"
  done
  printf '%s' "$dir"
}

# A hook ends by itself at the deadline, with a line in the hooks' `errors` file: the host would kill it a few
# seconds later and let the call through anyway, with no trace of ours. The work runs as a job in a process
# group of its own, so the whole group goes at the deadline (a reader started inside a pipeline included) and
# nothing is left holding the hook's pipes. Returns the work's status, or 124 at the deadline.
ds_with_deadline() { # MODE COMMAND [ARG...]
  local mode="$1" job dog rc
  shift
  set -m
  "$@" &
  job=$!
  ( sleep "$DS_HOOK_DEADLINE" && kill -TERM $$ 2>/dev/null ) >/dev/null 2>&1 &
  dog=$!
  set +m
  DS_DEADLINE_HIT=0
  trap 'DS_DEADLINE_HIT=1' TERM
  wait "$job" 2>/dev/null
  rc=$?
  trap - TERM
  if [ "$DS_DEADLINE_HIT" -eq 1 ]; then
    kill -TERM -- "-$job" 2>/dev/null; kill -KILL -- "-$job" 2>/dev/null
    wait "$job" 2>/dev/null
    mkdir -p "$DS_HOOK_STATE" && printf '%s %s deadline of %ss\n' "$(ds_now)" "$mode" "$DS_HOOK_DEADLINE" >> "$DS_HOOK_STATE/errors"
    printf 'ds-hook %s: stopped at its own deadline\n' "$mode" >&2
    rc=124
  fi
  # The watchdog is a subshell with one child, its `sleep`. The first kill can arrive while the subshell is creating
  # that child: the subshell dies and the `sleep`, born a moment later, is left alone in the group until the deadline
  # (measured on macOS with bash 3.2: 23 in 1,500 runs of a job that ends at once). So the group is killed again once
  # the subshell is known to be dead (`wait` returned): whatever it created is in the group by then, and nothing can
  # join it afterwards.
  kill -KILL -- "-$dog" 2>/dev/null
  wait "$dog" 2>/dev/null
  kill -KILL -- "-$dog" 2>/dev/null
  return "$rc"
}

ds_now() { date -u +%Y%m%dT%H%M%SZ; }
