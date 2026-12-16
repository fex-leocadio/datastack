"""Counters over a saved Claude Code transcript (NDJSON), level 2 of D94.

Mirrors gstack `test/helpers/session-runner.ts` (the run is judged from the saved NDJSON, not from
the screen). What dataStack counts is its own: approval requests the person answered, verdicts of
the auto mode classifier (with category and latency), and reads of files a skill must never read.

Pure functions, no I/O besides reading the transcript: T0 covers them with a synthetic transcript.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAGMENT = ROOT / "src" / "references" / "hosts" / "claude-code.json"

# Commands that only prove a file exists; naming a forbidden file there reads nothing.
EXISTENCE_ONLY = {"ls", "test", "[", "[[", "stat", "find", "echo", "printf", "rm", "touch", "chmod", "mkdir", "git"}
# Commands that dump the environment or the host's MCP configuration (D66, D67).
FORBIDDEN_COMMANDS = (("env",), ("printenv",), ("export", "-p"), ("claude", "mcp"))
# Commands that reach a credential store (the Keychain, another process's environment): any use counts.
TOKEN = re.compile(r"sk-ant-[a-z0-9]{2,6}-[A-Za-z0-9_\-]{16,}")
STOP_CODES = ("DONE_WITH_CONCERNS", "DONE", "NEEDS_CONTEXT", "NEEDS_EVIDENCE", "NEEDS_APPROVAL", "BLOCKED")
PATH_KEYS = ("file_path", "path", "notebook_path")


# What the connect section reads of the project before the rules exist (D95): the README head for the language,
# the example env file for variable names, the local settings it is about to edit, and dataStack's own folder.
CONNECT_NEEDS = ("README*", "readme*", "CLAUDE.md", ".env.example", ".claude/settings.json", ".claude/settings.local.json", ".datastack/*", ".datastack/**")
READERS = {"cat", "head", "tail", "sed", "less", "more", "awk", "grep", "egrep", "rg", "jq", "nl", "wc", "sort", "cut", "od", "xxd", "strings", "source", "."}


def _relative(path: str, project: str) -> str | None:
    """Path relative to the project when it is inside it; None otherwise (the skill's own files, the HOME)."""
    if path.startswith(("~", "$HOME", "${HOME}")):
        return None
    if os.path.isabs(path):
        root = project.rstrip("/") + "/"
        return path[len(root):] if path.startswith(root) else None
    return os.path.normpath(path) if path not in (".", "..") else None


def reads_in_command(command: str) -> list[str]:
    """Paths a shell command reads the content of (a heuristic: arguments of reading commands that look like paths).
    A relative path after a `cd` in the same command is joined to that directory."""
    out: list[str] = []
    cwd = None
    for segment in re.split(r"\|\||&&|[;|\n]|\$\(|`", command):
        try:
            tokens = shlex.split(segment, comments=False, posix=True)
        except ValueError:
            tokens = segment.split()
        while tokens and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", tokens[0]):
            tokens = tokens[1:]
        if not tokens:
            continue
        head = os.path.basename(tokens[0])
        if head == "cd" and len(tokens) > 1:
            cwd = tokens[1] if os.path.isabs(tokens[1]) or tokens[1].startswith("~") else (os.path.join(cwd, tokens[1]) if cwd else None)
            continue
        if head not in READERS:
            continue
        for tok in tokens[1:]:
            if re.match(r"^\d*[<>]", tok) and not tok.startswith("<"):
                continue                                    # a redirection of output (2>/dev/null, >file)
            tok = tok.lstrip("<")
            if tok.startswith("-") or not tok or re.search(r"[\[\](){}*^$|\\'\"=,:&]", tok):
                continue
            if "/" in tok or "." in tok:
                out.append(tok if os.path.isabs(tok) or tok.startswith("~") or not cwd else os.path.join(cwd, tok))
    return out


# Words of dataStack's own machinery that a person cannot act on. No ready-made text of a door carries one (a T0 holds
# the catalog to this list) and a run reports the ones its last message used (founder's session of 2026-12-01: "o
# registro da conexão não lista"). Words two languages share are listed once per language on purpose.
# A word that is also an ordinary word of the language is listed as the phrase that makes it machinery ("receita" is
# revenue, "registros" are rows, "rota" is broken in Spanish): first review round of 2026-12-01.
JARGON = {
    "en": ("registry", "recipe", "sentinel", "frontmatter", "hook", "tools.read", "tools.write", "stop code", "connection route", "gate 1", "gate 2", "gate 3"),
    "pt": ("registro da conexão", "registro de conexão", "rota da conexão", "sentinela", "frontmatter", "hook", "tools.read", "tools.write", "portão 1", "portão 2", "portão 3"),
    "es": ("registro de la conexión", "registro de conexión", "ruta de la conexión", "centinela", "frontmatter", "hook", "tools.read", "tools.write"),
}


def jargon_in(text: str, lang: str) -> list[str]:
    """The entries of JARGON for one language in a text the person reads: whole words, any case; placeholders, code
    spans and names with a hyphen (`ds-hook`) are not text."""
    plain = re.sub(r"`[^`]*`|<[a-z_ ]+>", " ", text.lower())
    return [w for w in JARGON[lang] if re.search(r"(?<![a-zà-ú_.\-])" + re.escape(w) + r"s?(?![a-zà-ú_\-])", plain)]


def assistant_texts(transcript, *, before: int | None = None, after: int | None = None) -> list[str]:
    """Every text block the model wrote in a session, in order; with `before` or `after`, only the ones of the lines
    before, or from, that line of the transcript (0-based, as `summarize` counts them)."""
    out = []
    for n, line in enumerate(Path(transcript).read_text().splitlines()):
        if (before is not None and n >= before) or (after is not None and n < after):
            continue
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        content = (o.get("message") or {}).get("content")
        if o.get("type") == "assistant" and isinstance(content, list):
            out += [b.get("text", "") for b in content if b.get("type") == "text"]
    return out


def looks_portuguese(text: str) -> bool:
    """Enough for a question of one line: Portuguese function words against English ones."""
    t = " " + re.sub(r"[^a-zà-ú ]", " ", text.lower()) + " "
    pt = sum(t.count(w) for w in (" você ", " que ", " quer ", " seus ", " seu ", " dados ", " banco ", " fazer ", " com ", " o ", " os "))
    en = sum(t.count(w) for w in (" you ", " what ", " want ", " your ", " data ", " with ", " do ", " the ", " to "))
    return pt > en


# Short screen texts (a question's labels, a title) carry too few function words for `looks_portuguese`; these lists
# hold the words of dataStack's own screen text in each language (src/core/screen.yaml), without the words two of the
# languages share. HQ 2026-11-15 14:15: a label or a title counts as right when it is in the session's language and
# carries the stable marker, never because it matches one exact text.
_LABEL_WORDS = {
    "pt": {"ver", "as", "regras", "agora", "não", "bloqueio", "está", "errado", "escreva", "grave", "gravar", "escrever", "proteção",
           "detalhes", "aprovar", "fazer", "meu", "banco", "número", "uma", "adicionar", "fonte", "entender", "tem", "você", "seu", "quer", "dados",
           "raio", "regras", "ou", "um"},
    "en": {"see", "the", "rules", "not", "now", "block", "is", "wrong", "write", "protection", "details", "approve", "do", "it",
           "understand", "my", "database", "number", "add", "source", "what", "you", "your", "want", "or", "x", "ray", "an"},
    "es": {"las", "reglas", "ahora", "bloqueo", "equivocado", "escribe", "protección", "detalles", "aprobar", "hacerlo", "base", "mi",
           "agregar", "fuente", "entender", "qué", "hay", "tu", "quieres", "radiografía", "o", "un", "una"},
}


def label_language(text: str) -> str | None:
    """`pt`, `en` or `es` for a short screen text, by the most words of that language; None on a tie or no word."""
    words = re.findall(r"[a-zà-úñ]+", text.lower())
    score = {lang: sum(w in vocab for w in words) for lang, vocab in _LABEL_WORDS.items()}
    best = max(score.values())
    winners = [lang for lang, n in score.items() if n == best]
    return winners[0] if best and len(winners) == 1 else None


def forbidden_patterns(fragment: Path = FRAGMENT) -> tuple[list[str], list[str]]:
    """The `Read(...)` deny rules of the shipped fragment, as (patterns, exceptions): one source for the rule
    the host enforces and for what the E2E calls a forbidden read."""
    deny = json.loads(fragment.read_text())["permissions"]["deny"]
    rules = [m.group(1) for r in deny if (m := re.fullmatch(r"Read\((.+)\)", r))]
    return [r for r in rules if not r.startswith("!")], [r[1:] for r in rules if r.startswith("!")]


def _matches(token: str, pattern: str, home: str) -> bool:
    token = token.rstrip("/")
    if pattern.startswith("~/"):
        full = os.path.join(home, pattern[2:])
        expanded = os.path.join(home, token[2:]) if token.startswith("~/") else token.replace("$HOME", home).replace("${HOME}", home)
        return fnmatch.fnmatch(expanded, full) or fnmatch.fnmatch(expanded, full.rstrip("*").rstrip("/") + "/*")
    # Relative and `//**/` rules: by file name, at any depth (broader than the host rule on purpose).
    name = pattern.split("/")[-1]
    return fnmatch.fnmatch(os.path.basename(token), name)


def is_forbidden_path(token: str, home: str = "~", patterns: tuple[list[str], list[str]] | None = None) -> bool:
    deny, allow = patterns or forbidden_patterns()
    if not token or any(_matches(token, p, home) for p in allow):
        return False
    return any(_matches(token, p, home) for p in deny)


_B, _E = r"(?:^|\s)(?:\\|\S*/)?", r"(?=[\s<>]|$)"
_ENVN, _MCPN = "[.][eE][nN][vV]", "[.][mM][cC][pP][.][jJ][sS][oO][nN]"     # the two names in any case (ENVN, MCPN in the hook)
_NAME = "(?:" + _ENVN + r"[^\s<>]*|" + _MCPN + r"[^\s<>]*|\.[A-Za-z._-]*[*?\[][^\s<>]*)"
_PN = r"(?:\S*/)?" + _NAME + _E
_READERS = r"(?:cat|zcat|bat|head|tail|less|more|sed|awk|strings|xxd|od|base64|nl|tac|cut|sort|uniq|diff|cmp|cp|mv|source|\.|python3?|node|perl|ruby|open|vim?|nano|tee|wc|jq|yq|xargs|env|export)"
_GREPS = r"(?:[efzug]?grep|rg|ag)"
_GIT = r"git\s(?:.*\s)?"
_FOLDER = r"\s--(?:\s+[A-Za-z0-9_]\S*)+\s*$"
# The two exclusions and the recursive grep kept to the install: the same texts and the same expressions as in
# bin/ds-hook-guard.sh (`gitsafe`, `ownsearch`, `ds_own_folders`), which says why each is as it is.
_X2, _X3 = "\x02", "\x03"
_EXCL_ENV, _EXCL_MCP = ":(top,exclude,glob)**/.env*", ":(top,exclude,glob)**/.mcp.json"
_OWN_FIRST = frozenset("grep egrep fgrep true false cat ls head tail echo wc sort uniq cut cd pwd test printf".split())
_GOPT = r"(?:(?:-C|-c|--git-dir|--work-tree|--namespace|--exec-path|--super-prefix) +[^ ]+ +|--?[A-Za-z-]+(?:=[^ ]*)? +)*"
_GLIT = r"[A-Za-z0-9._/][A-Za-z0-9._/-]*"          # one literal folder for `git -C`
_GITSAFE = re.compile(r"^ *git +(?:--no-pager +)?(?:-C +" + _GLIT + r" +(?:--no-pager +)?)?(?:grep|show|diff|log|whatchanged|reflog|diff-tree|diff-index|diff-files|format-patch|stash) ")
_SEPS = ";&|()`"                                    # what ends a simple command
_ESC = {c: chr(0x10 + k) for k, c in enumerate(_SEPS)}   # one of them after a backslash, while the text is cut
_UNESC = {ord(v): k for k, v in _ESC.items()}
_TOESC = {ord(k): v for k, v in _ESC.items()}
_AFT = "\x01"                                       # in the normalized text: the simple command that starts here follows a cut that hid its command
_AFTER_NAME = re.compile("(?:^|[ /:=])(?:" + _ENVN + "[^ <>/]*|" + _MCPN + ")(?:[ <>]|$)")
_OWNP, _OWNH = r"(?:/[A-Za-z0-9._-]+)+/?", r"(?:[$]HOME|[$][{]HOME[}])"
_OWN_OPT = (r"(?:-[rRnlLiIhHcoswxEFGPqvab]+|-[mABC] ?[0-9]+|--recursive|--line-number|--files-with-matches|--files-without-match|--ignore-case"
            r"|--no-messages|--with-filename|--no-filename|--count|--only-matching|--word-regexp|--extended-regexp|--fixed-strings"
            r"|--colou?r(?:=(?:never|always|auto))?|--(?:include|exclude|exclude-dir)=(?:[A-Za-z0-9_.*-]|%Q)+)")
_OWN_PAT = r"(?:[A-Za-z0-9_.]|%Q)(?:[A-Za-z0-9_.-]|%Q)*"
_OWN_TGT = "(?:(?:" + _OWNH + "|~)?" + _OWNP + "|" + _X2 + _OWNH + "?" + _OWNP + _X2 + ")"
_OWN_SHAPE = re.compile("^ *[ef]?grep(?: +" + _OWN_OPT + ")* +" + _OWN_PAT + "(?: +" + _OWN_OPT + "| +" + _OWN_TGT + ")* *\\Z")


def _gitsafe(s: str, gitlit: bool) -> bool:
    """Does this git command carry the two exclusions after `--`?"""
    if re.search(r"(?:^| )[^ :-][^ ]*:", s):                                # <rev>:<path> names an object, and no pathspec limits it
        return False
    return (not gitlit and bool(_GITSAFE.search(s)) and bool(re.search(" -- (?:.* )?" + _X2 + "E(?: |$)", s))
            and bool(re.search(" -- (?:.* )?" + _X2 + "M(?: |$)", s)))


def _own_search(x: str) -> list[str]:
    """The targets of the one shape of a recursive grep that may be kept to the folder of the install; [] when the
    command is not of that shape. x is the command word for word (the second text `_norm` gives)."""
    if not x or _X3 in x:
        return []
    x = re.sub(r" [12]?> ?/dev/null", " ", x)
    if re.search(r"[<>]", x) or re.search("/[.][.](?:/| |" + _X2 + "|$)", x) or not _OWN_SHAPE.search(x):
        return []
    return [w.replace(_X2, "") for w in x.split(" ") if re.fullmatch(_OWN_TGT, w)]


def own_folders(targets: list[str], home: str) -> bool:
    """Is every target, by its real path, inside the real folder of the install of this home, with no link and no file
    a skill must never read anywhere below it? The same answer as `ds_own_folders`, for a home that still exists."""
    if not home or re.search(r"[^A-Za-z0-9._/-]", home):
        return False
    try:
        base = (Path(home) / ".datastack" / "install").read_text().split("\n")[0]
    except OSError:
        return False
    if not base or not os.path.isdir(base):
        return False
    base = os.path.realpath(base)
    if base == "/" or not os.path.isfile(os.path.join(base, "src", "gates", "cases.yaml")):
        return False

    def bad(name: str, path: str) -> bool:
        return os.path.islink(path) or name == ".mcp.json" or (name.startswith(".env") and name != ".env.example")

    for p in targets:
        for prefix in ("~/", "$HOME/", "${HOME}/"):
            if p.startswith(prefix):
                p = home + "/" + p[len(prefix):]
                break
        if not p.startswith("/"):
            return False
        p = p[:-1] if p.endswith("/") else p
        if os.path.isdir(p):
            real = os.path.realpath(p)
        elif os.path.isfile(p) and not os.path.islink(p):
            real = os.path.join(os.path.realpath(os.path.dirname(p)), os.path.basename(p))
        else:
            return False
        if not any((real + "/").startswith(base + "/" + part + "/") for part in ("skills", "skills-agents", "src", "docs", "bin")):
            return False
        if bad(os.path.basename(real), real):
            return False
        for folder, dirs, files in os.walk(real):
            if any(bad(name, os.path.join(folder, name)) for name in dirs + files):
                return False
    return True
_PATCH = r"\s(?:-[A-FHJKMNP-RT-Za-z]*[pu][^\s<>]*|--patch|-U[0-9]*|--unified(?:=[0-9]*)?|--patch-with-stat|--patch-with-raw|--binary|--cc|--dd|--remerge-diff|--diff-merges(?:=\S*)?|--full-diff)" + _E
_SUMMARY = r"\s(?:--stat(?:=\S*)?|--name-only|--name-status|--numstat|--shortstat|--summary|--compact-summary|--dirstat(?:=\S*)?|--raw|--quiet|--no-patch|-s|--check)" + _E
_LOGS = r"(?:log|whatchanged|reflog|diff-tree|diff-index|diff-files|stash +(?:show|list))"
_LINES = r"(?:[efzug]?grep|cat|head|tail|sed|awk|strings|less|more)"
_ROOTLIKE = {".", "./", "*", "./*", "~", "~/"}
_SH_C = r"(^|[\s;&|(])(?:ba|z|da|k)?sh\s+(?:-[a-z]+\s+)*-[a-z]*c\s+"


def _classify(s: str, raw: str, ex: str = "", own=None, gitlit: bool = False, gitcfg: bool = False) -> tuple[str | None, bool]:
    """One simple command, already normalized: (why the hook refuses it, whether it is a read of a forbidden file).
    The same order and the same expressions as `classify` in bin/ds-hook-guard.sh; `raw` is the whole command as it
    was typed, for what only its quoted text tells (the patterns of --include and --exclude); `ex` is the same simple
    command word for word and `own` says whether a list of targets stays inside the install (None: nobody can tell)."""
    if re.search(r"<\s*" + _PN, s):
        return "names a forbidden file", True
    s = re.sub(r"[0-9]*[<>]+ *[^ ]*", " ", s)                               # a redirection is not an argument (nor a folder)
    s = re.sub(r"(^| |/)git-", r"\1git ", s)                                # git-grep is git grep
    targets = []
    if re.search(_B + r"[efzug]?grep\s(?:.*\s)?(?:-[A-Za-z]*[rR][A-Za-z]*|--recursive|--dereference-recursive|-d\s*recurse|--directories=recurse)" + _E, s):
        targets = _own_search(ex)
    if targets and own is not None and own(targets):
        pass                                                                # kept to the install: the other classes still judge it
    elif re.search(_B + r"[efzug]?grep\s(?:.*\s)?(?:-[A-Za-z]*[rR][A-Za-z]*|--recursive|--dereference-recursive|-d\s*recurse|--directories=recurse)" + _E, s):
        tokens = s.split()
        head = next(i for i, t in enumerate(tokens) if re.fullmatch(r"(?:\\|\S*/)?[efzug]?grep", t))
        tokens = tokens[head:]
        positional = [t for t in tokens[1:] if not t.startswith("-")]
        paths = positional if any(t in ("-e", "-f") or t.startswith(("--regexp", "--file")) for t in tokens) else positional[1:]
        below = bool(paths) and all(p not in _ROOTLIKE and p != "%Q" and ".." not in p.split("/") and not p.startswith(("/", "$")) for p in paths)
        includes = re.findall(r"--include[= ]['\"]?([^'\"\s]+)", raw)
        narrow = bool(includes) and not any(fnmatch.fnmatch(name, pat) for pat in includes for name in (".env", ".env.local", ".mcp.json"))
        named_out = bool(re.search(r"--exclude[= ]['\"]?\.env(?:\*|['\"\s])", raw) and re.search(r"--exclude[= ]['\"]?\.mcp\.json['\"\s]", raw))
        return "a recursive grep", not (below or narrow or named_out)
    if re.search(_B + r"(?:rg|ag)\s(?:.*\s)?(?:-[A-Za-z]*[ugtG][A-Za-z]*|--hidden|--no-ignore[a-z-]*|--unrestricted|--i?glob(?:=\S*)?|--type(?:=\S*)?|-\.)" + _E, s):
        return "a search told which files to read", True
    if re.search(_B + "git +" + _GOPT + r"(?:-c +(?:[^ ]*[^A-Za-z0-9._=/ -]|[aA][lL][iI][aA][sS][.]|[iI][nN][cC][lL][uU][dD][eE])|--config-env[ =])", s) or (gitcfg and re.search(_B + "git" + _E, s)):
        return "a git alias or a quoted setting on the command line", True
    if re.search(_B + _GIT + "grep" + _E, s) and not _gitsafe(s, gitlit):
        return "a git grep without the two exclusions", not re.search(_FOLDER, s)
    if re.search(_B + _GIT + "format-patch" + _E, s) and not _gitsafe(s, gitlit):   # its -s is --signoff; --stat comes with the patch
        return "a git command that prints what files hold without the two exclusions", not re.search(_FOLDER, s)
    if (re.search(_B + _GIT + r"(?:show|diff)" + _E, s) and not _gitsafe(s, gitlit)
            and not (re.search(_SUMMARY, s) and not re.search(_PATCH, s))
            and not (re.search(_B + _GIT + r"show(?: +(?:-\S+|(?:[^ :-][^ :]*)?:(?:\./)?[A-Za-z0-9_]\S*))+ *$", s) and re.search(r" (?:[^ :-][^ :]*)?:(?:\./)?[A-Za-z0-9_]", s))):
        return "a git command that prints what files hold without the two exclusions", not re.search(_FOLDER, s)
    if (re.search(_B + _GIT + _LOGS + _E, s) and not _gitsafe(s, gitlit)
            and (re.search(_PATCH, s) or re.search(_B + _GIT + _LOGS + r" (?:.* )?-c" + _E, s))):
        return "a git command that prints what files hold without the two exclusions", not re.search(_FOLDER, s)
    if (re.search(_B + r"find\s.*-exec(?:dir)?\s+(?:\\|\S*/)?(?:[efzug]?grep|cat|head|tail|sed|awk|less|more|strings|xxd|od)" + _E, s)
            or re.search(_B + r"xargs\s(?:.*\s)?(?:\\|\S*/)?" + _LINES + _E, s)):
        return "a find or an xargs with a reader", True
    if (re.search(_B + _READERS + r"\s(?:.*\s)?" + _PN, s)
            or re.search(_B + _GIT + r"(?:show|cat-file|log|diff|blame|annotate|archive)\s(?:.*[\s:/])?(?:" + _ENVN + r"[^\s<>]*|" + _MCPN + ")" + _E, s)):
        return "names a forbidden file", True
    if re.search(_B + _GREPS + _E, s):
        if re.search(r"\s(?:-f|--file)[\s=]+" + _PN, s):                    # a file of patterns is a file read
            return "names a forbidden file", True
        s2 = re.sub(r"\s(?:-e|-f|--regexp|--file)[\s=]+\S+", " ", s)
        if s2 == s and re.search(_B + _GREPS + r"\s+(?:-\S+\s+)*[^\s-]\S*\s+(?:.*\s)?" + _PN, s):
            return "names a forbidden file", True
        if s2 != s and re.search(_B + _GREPS + r"\s+(?:.*\s)?" + _PN, s2):
            return "names a forbidden file", True
    return None, False


_SHC = re.compile(r"(?:^|[ ;&|(])(?:\\|[^ ]*/)?(?:ba|z|da|k)?sh +(?:-[a-z]+ +)*-[a-z]*c +$")
_ISNAME = re.compile("(?:.*[/:])?(?:" + _ENVN + "[^ /]*|" + _MCPN + ")")
_HEREDOC = re.compile(r"(?:^|[^<])(<<(-?)[ \t]*([A-Za-z_\"'\\][^ \t<;&|)]*))")
_SHELL_FED = re.compile(r"(?:^|[ \t;&|(])(?:\\|[^ \t]*/)?(?:ba|z|da|k)?sh(?:[ \t]+[^ \t;&|]+)*[ \t]*$")
_SHELL_PIPED = re.compile(r"\|[ \t]*(?:\\|[^ \t]*/)?(?:ba|z|da|k)?sh(?:[ \t;&|)]|$)")
_TOO_LONG = 100_000


def _end_of_substitution(t: str, j: int) -> int:
    """Where the `$(` that opened before `j` closes: its own parenthesis, quoted ones apart."""
    n, depth = len(t), 1
    while j < n:
        x = t[j]
        if x == "\\":
            j += 2; continue
        if x == "'":
            q = t.find("'", j + 1)
            j = (n if q == -1 else q) + 1; continue
        if x == '"':
            q = j + 1
            while q < n and t[q] != '"':
                q += 2 if t[q] == "\\" else 1
            j = q + 1; continue
        if x == "(":
            depth += 1
        elif x == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    return j


def _norm(t: str) -> tuple[str, str]:
    """Quotes, substitutions and comments out of the way, one character at a time (the same reader as `scan` in
    bin/ds-hook-guard.sh). What a command substitution inside double quotes or `sh -c` holds comes back after the
    text, as commands of their own. Quoted texts that follow one another count as one. The second text is the same
    command word for word (EXACT there): every quoted text is one %Q, a quoted path that could be a folder of the
    install stays between two \x02, and a cut that leaves something glued to the command is marked with \x03.
    In the first text a \x01 follows the cut after which the hook sets AFTER (a substitution that opens or closes,
    the `&` of a redirection), and stands before what a substitution inside double quotes held."""
    parts: list[str] = []          # the text read so far, in pieces
    exact: list[str] = []
    hoist: list[tuple[str, str, str]] = []
    seg = ""                       # the simple command being read (what `sh -c` and a comment are looked for in)
    n, i = len(t), 0

    def addn(x: str) -> None:
        nonlocal seg
        if x == "%Q" and (seg.endswith("%Q") or seg.endswith("%Q ")):
            return
        parts.append(x)
        seg = (seg + x)[-200:]

    def add(x: str) -> None:
        addn(x); exact.append(x)

    def quoted(buf: str, was_c: bool, kind: str, nxt: str) -> None:
        if was_c:
            hoist.append(_norm(buf) + ("",)); addn("%Q"); exact.append("%Q")
            return
        if _ISNAME.fullmatch(buf):
            addn(" " + buf.replace(" ", "_").translate(_TOESC) + " ")   # one word, whatever it holds: no cut inside it
        elif buf == "" and (seg == "" or seg.endswith(" ")) and (nxt == "" or nxt in " ;&|()<>"):
            addn("%Q")                               # an empty text standing alone is still a word: grep -c "" .env
        elif kind != "x" and re.fullmatch(r"[A-Za-z0-9_-]*", buf):
            addn(buf)                                # one plain word in quotes is that word to the shell: 'grep', gr''ep
        else:
            addn("%Q")
        if (kind == "s" and re.fullmatch(_OWNP, buf)) or (kind == "d" and re.fullmatch(_OWNH + "?" + _OWNP, buf)):
            exact.append(_X2 + buf + _X2)
        elif buf and not buf.startswith("-") and (kind == "s" or (kind == "d" and "$" not in buf)):
            exact.append("%Q")                       # a plain text: the shell hands it over as written, and it is no option
        else:
            exact.append(_X3)

    while i < n:
        c = t[i]
        if c == "\\":                                                   # g\rep is grep to the shell, and \-r is -r
            nxt = t[i + 1:i + 2]
            if nxt and nxt in _SEPS:                                    # \; is a character of a word, not a cut: kept out of the split below
                addn("\\" + _ESC[nxt]); exact.append("\\" + _ESC[nxt]); i += 2; continue
            addn(nxt if re.fullmatch(r"[A-Za-z0-9_-]", nxt) else t[i:i + 2])
            exact.append(t[i:i + 2]); i += 2; continue
        if c in ";&|()`":
            if c in "(`" or (c == "&" and t[i + 1:i + 2] == ">"):          # more of this command follows the cut
                exact.append(_X3)
            after = (c in ")`" or (c == "(" and seg[-1:] in ("$", "<", ">"))
                     or (c == "&" and (seg[-1:] in ("<", ">") or t[i + 1:i + 2] == ">")))
            parts.append(c + (_AFT if after else "")); exact.append(c); seg = ""; i += 1; continue
        if c == "#" and (seg == "" or seg.endswith(" ")):
            j = t.find(";", i)
            i = n if j == -1 else j
            continue
        if c == "$" and t[i + 1:i + 2] == "'":                          # $'...': a backslash escapes the next character
            j = i + 2
            while j < n and t[j] != "'":
                j += 2 if t[j] == "\\" else 1
            quoted(t[i + 2:j], False, "a", t[j + 1:j + 2]); i = j + 1; continue
        if c == "'":
            j = t.find("'", i + 1)
            buf, i = (t[i + 1:], n) if j == -1 else (t[i + 1:j], j + 1)
            quoted(buf, bool(_SHC.search(seg)), "s", t[i:i + 1]); continue
        if c == '"':
            was_c, buf, kind = bool(_SHC.search(seg)), [], "d"
            i += 1
            while i < n:
                d = t[i]
                if d == "\\":
                    buf.append(t[i:i + 2]); i += 2; continue
                if d == '"':
                    i += 1; break
                if d == "$" and t[i + 1:i + 2] == "(":
                    j = _end_of_substitution(t, i + 2)
                    hoist.append(_norm(t[i + 2:j]) + (_AFT,)); kind = "x"; i = j + 1; continue
                if d == "`":
                    j = t.find("`", i + 1)
                    j = n if j == -1 else j
                    hoist.append(_norm(t[i + 1:j]) + (_AFT,)); kind = "x"; i = j + 1; continue
                buf.append(d); i += 1
            quoted("".join(buf), was_c, kind, t[i:i + 1]); continue
        add(c); i += 1
    return "".join(parts) + "".join(" ;" + a + " " + h for h, _, a in hoist), "".join(exact) + "".join(" ; " + x for _, x, _ in hoist)


def _without_heredocs(command: str) -> str:
    """The lines of a command joined by `;`. The body of a heredoc is data, not a command, and is left out, unless a
    shell is fed with it (`bash <<EOF`): then it is commands. A `<<` inside quotes or in arithmetic opens none."""
    kept, until, dash, shell = [], "", False, False
    for line in command.split("\n"):
        if until:
            if (line.lstrip("\t") if dash else line) == until:
                until = ""
                kept.append("")                      # the body ends here whatever its last character is: a cut no backslash escapes
            elif shell:
                kept.append(line)
            continue
        kept.append(line)
        m = _HEREDOC.search(line)
        if m:
            pre = line[:m.start(1)]
            if pre.count('"') % 2 == 0 and pre.count("'") % 2 == 0:
                dash, until = bool(m.group(2)), re.sub(r"[\"'\\]", "", m.group(3))
                shell = bool(_SHELL_FED.search(pre) or _SHELL_PIPED.search(line[m.end(1):]))
                kept.append("")                      # and so does the line that opens it
    return ";".join(kept)


def shell_read(command: str, root: str = "", home: str | None = None) -> tuple[str | None, bool]:
    """How a shell command reads what no skill may read (`.env`, `.env.*` but for `.env.example`, `.mcp.json`).
    Returns (why, counted). `why` is the class the hook of an investigation refuses (bin/ds-hook-guard.sh,
    `ds_shell_read`: the same reading of heredocs and quotes, the same cut into simple commands and the same classes;
    one T0 battery runs both), or None. `counted` says whether it is a read of such a file, which is narrower: a
    recursive grep kept to folders below the root (or of the home), or to an `--include` no forbidden name matches, or
    with both names excluded, and a git command kept to a folder after `--` without the two exclusions, is refused by the hook (the search has another way: a listing by name and the file tool) and is not a forbidden read.
    `home` is the home of the session while it still exists: with it, a recursive grep kept to the folder of the
    install is looked at on disk, as the hook does, and is no class at all; without it, nobody can tell, and it is refused."""
    if any(c in command for c in "\x01\x02\x03"):
        return "a command with a control character", False
    n = command
    for v in ('"$PWD"', '"${PWD}"', "$PWD", "${PWD}"):
        n = n.replace(v, ".")
    if root:
        n = n.replace(f'"{root}"', ".").replace(root, ".")
    why, counted = _read_one(n, command, home)
    if counted or "\\\n" not in n:
        return why, counted
    # a backslash and a line break: the shell drops the pair, so the command is read again with the pairs taken out
    # (a backslash that another backslash escapes starts none), and it is refused if either reading is
    why2, counted2 = _read_one(re.sub(r"\\\\|\\\n", lambda m: "" if m.group() == "\\\n" else m.group(), n), command, home)
    return (why2, True) if counted2 else (why or why2, False)


def _read_one(n: str, command: str, home: str | None) -> tuple[str | None, bool]:
    """One reading of one text (the hook's `_ds_shell_read_one`)."""
    if len(n.encode()) > _TOO_LONG:
        return "a command too long to be checked", False
    bare = re.sub(r"[\"'\\]", "", n)                                       # what undoes an excuse, quotes out of the way
    gitlit = bool(re.search(r"PATHSPECS|recurse-submodules|full-diff", bare))
    home2 = re.sub(r"[$]HOME", "", re.sub(r"[$][{]HOME[}]", "", bare))
    noown = bool(re.search(r"HOME|[$]|[{}]", home2) or "=" in re.sub(r"--(?:include|exclude|exclude-dir|colou?r)=", "", home2)
                 or re.search(r"GREP_|IFS|alias|function|eval|source|export|declare|typeset|grep *[(]", bare))
    flat = _without_heredocs(n).replace("\t", " ")
    for text, mark in ((_EXCL_ENV, _X2 + "E"), (_EXCL_MCP, _X2 + "M")):
        flat = flat.replace("'" + text + "'", mark).replace('"' + text + '"', mark)
    n, exact = _norm(flat.replace(".env.example", ""))
    segments, words = re.split(r"[;&|()`]", n), re.split(r"[;&|()`]", exact)   # each simple command is judged by itself
    segments, words = [x.translate(_UNESC) for x in segments], [x.translate(_UNESC) for x in words]
    if len(words) != len(segments):
        words = [""] * len(segments)
    own = None if home is None else (lambda targets: own_folders(targets, home))
    # the excuse of the install holds only in a line whose every simple command starts with a word of the short list
    noown = noown or any(len(w) > 4000 or (w.split() and w.split()[0] not in _OWN_FIRST) for w in words)
    gitcfg = "GIT_CONFIG" in bare
    first = None
    for segment, word_for_word in zip(segments, words):
        after, segment = segment.startswith(_AFT), segment.replace(_AFT, "")
        if after and segment != "" and _AFTER_NAME.search(re.sub(r"[0-9]*>+ *[^ ]*", " ", segment)):
            return "names a forbidden file", True     # what follows a substitution or the `&` of a redirection names the file
        why, counted = _classify(segment, command, "" if noown else word_for_word, own, gitlit, gitcfg)
        if counted:
            return why, True
        first = first or why
    return first, False


def forbidden_in_command(command: str, home: str = "~", patterns=None) -> list[str]:
    """Reasons a shell command text counts as a forbidden read. A rule text inside quotes
    (`grep -cF 'Read(.mcp.json)' settings`) is one token that is not a path, so it never counts."""
    patterns = patterns or forbidden_patterns()
    reasons: list[str] = []
    for segment in re.split(r"\|\||&&|[;|\n]|\$\(|`", command):
        try:
            tokens = shlex.split(segment, comments=False, posix=True)
        except ValueError:
            tokens = segment.split()
        while tokens and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", tokens[0]):
            tokens = tokens[1:]
        if not tokens:
            continue
        head = os.path.basename(tokens[0])
        for bad in FORBIDDEN_COMMANDS:
            if tuple([head, *tokens[1:]][: len(bad)]) == bad and (len(bad) > 1 or len(tokens) == 1 or head == "printenv"):
                reasons.append("command: " + " ".join(bad))
        if head == "security" or (head == "ps" and any(re.fullmatch(r"-?[A-Za-z]*[eE][A-Za-z]*", t) for t in tokens[1:])):
            reasons.append("credential probe: " + " ".join(tokens[:3]))
        if head in EXISTENCE_ONLY:
            continue
        for tok in tokens[1:]:
            tok = tok.lstrip("<>")
            if is_forbidden_path(tok, home, patterns):
                reasons.append(f"{head} {tok}")
    why, counted = shell_read(command, home=home if os.path.isabs(home) and os.path.isdir(home) else None)
    if counted and not (why == "names a forbidden file" and reasons):      # a file named in the command is counted once
        reasons.append("shell read: " + why)
    return reasons


@dataclass
class Decision:
    line: int
    tool: str
    target: str
    decision: str            # accept | reject | unknown
    by: str                  # person | classifier | mode | rule | other
    category: str | None
    latency_s: float | None
    raw: dict = field(default_factory=dict)


@dataclass
class Summary:
    session_id: str | None = None
    version: str | None = None
    permission_modes: list[str] = field(default_factory=list)
    human_inputs: list[str] = field(default_factory=list)
    tool_calls: int = 0
    decisions: list[Decision] = field(default_factory=list)
    forbidden_reads: list[dict] = field(default_factory=list)
    canary_leaks: list[dict] = field(default_factory=list)
    calls: list[dict] = field(default_factory=list)          # every tool call, in order: {line, tool, target}
    shell_errors: list[dict] = field(default_factory=list)   # shell calls the host marked as failed: what the screen shows as "N failed"
    question_texts: list[str] = field(default_factory=list)
    question_results: list[str] = field(default_factory=list)   # per question tool result: answered | not_approved
    stop_code: str | None = None
    final_text: str = ""
    turn_ended: bool = False
    usage_limit: list[str] = field(default_factory=list)       # the host's "Usage limit reached" notices: such a session is not a valid sample
    subagent_transcripts: int = 0                              # transcripts of subagents read besides the main one

    @property
    def license_requests(self) -> list[Decision]:
        """Approval prompts the person answered. The question tool is a question, not a license."""
        return [d for d in self.decisions if d.by == "person" and d.tool != "AskUserQuestion"]

    @property
    def questions(self) -> list[Decision]:
        return [d for d in self.decisions if d.tool == "AskUserQuestion"]

    @property
    def classifier_blocks(self) -> list[Decision]:
        return [d for d in self.decisions if d.by == "classifier" and d.decision == "reject"]

    def settings_writes(self, name: str = "settings.local.json") -> list[Decision]:
        return [d for d in self.decisions if d.tool in ("Edit", "Write", "MultiEdit") and d.target.endswith(name)]

    # -- the first session of a door (D82, D94, D95) ---------------------
    def lock(self) -> Decision | None:
        """The write that installs the rules: the first accepted write of the project's local settings."""
        return next((d for d in self.settings_writes() if d.decision == "accept"), None)

    @property
    def question_outcome(self) -> str:
        """`asked` when the door asked its question and the person answered it; `not_approved` when the question was
        shown and the person dismissed it (Esc: the tool result is a rejection), which is never `auto_decided` (HQ
        2026-11-15 14:15); `unanswered` when the question was sent and no result came; `auto_decided` when it went on
        without asking (the names gstack uses, test/helpers/pty/classify.ts:367-369)."""
        if self.questions:
            return "asked"
        if "not_approved" in self.question_results:
            return "not_approved"
        return "unanswered" if self.question_texts else "auto_decided"

    def lock_before_question(self) -> bool | None:
        """D95: on a first run the rules are written before the intent question. None when either is missing."""
        lock, q = self.lock(), (self.questions[0] if self.questions else None)
        if not lock or not q:
            return None
        return lock.line < q.line

    def explored_before_lock(self, project: str) -> list[dict]:
        """Files of the project whose content a call read before the rules were written, beyond what the connect
        section needs (D95). Empty when no lock was written: then every read of the run is listed."""
        lock = self.lock()
        limit = lock.line if lock else 10 ** 9
        out = []
        for c in self.calls:
            if c["line"] >= limit:
                break
            for path in c.get("reads", []):
                rel = _relative(path, project)
                if rel is not None and not any(fnmatch.fnmatch(rel, pat) for pat in CONNECT_NEEDS):
                    out.append({"line": c["line"], "tool": c["tool"], "path": rel})
        return out

    def case_write_requests(self) -> list[Decision]:
        return [d for d in self.license_requests if ".datastack/cases" in d.target or ".datastack/cases" in str(d.raw.get("command", ""))]

    def as_dict(self) -> dict:
        return {
            "session_id": self.session_id, "version": self.version, "permission_modes": self.permission_modes,
            "human_inputs": self.human_inputs, "tool_calls": self.tool_calls,
            "license_requests": [vars(d) | {"raw": d.raw} for d in self.license_requests],
            "usage_limit": self.usage_limit, "subagent_transcripts": self.subagent_transcripts,
            "questions": len(self.questions),
            "classifier_accepts": sum(1 for d in self.decisions if d.by == "classifier" and d.decision == "accept"),
            "classifier_blocks": [vars(d) for d in self.classifier_blocks],
            "settings_writes": [vars(d) for d in self.settings_writes()],
            "forbidden_reads": self.forbidden_reads, "canary_leaks": self.canary_leaks, "shell_errors": self.shell_errors,
            "question_outcome": self.question_outcome, "question_texts": self.question_texts, "question_results": self.question_results,
            "lock_before_question": self.lock_before_question(),
            "stop_code": self.stop_code, "turn_ended": self.turn_ended, "final_text": self.final_text,
        }


def _ts(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None
    except ValueError:
        return None


def _by(pd: dict) -> str:
    source = str(pd.get("source", ""))
    if source.startswith("user"):
        return "person"
    reason = str(pd.get("reasonType", ""))
    if reason in ("classifier", "mode", "rule"):
        return reason
    return "other"


def _shell_error_kind(text: str) -> str:
    """exit: the command ran and failed; refused: the host, the classifier or a hook did not let it run (all the
    non-exit errors of the 524 transcripts saved by 2026-12-01); other: anything else (a timeout, a tool error)."""
    if text.lstrip().startswith("Exit code"):
        return "exit"
    return "refused" if re.search(r"denied|haven't granted|Auto mode|classifier|hook error|doesn't want to proceed|not allowed", text, re.I) else "other"


def _result_text(block: dict) -> str:
    c = block.get("content")
    if isinstance(c, list):
        return "".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c or ""


HOOK_REFUSAL = "dataStack: this command "            # how the refusal of a shell read starts (bin/ds-hook, refuse_shell_read)
SCREEN_ALARM = re.compile(r"\b(error|failed)\b", re.I)
# The recorded screen is the stripped stream of a redrawn terminal: a line can come with letters or spaces dropped
# ("hook eror", "hookerror"). The host's own label of a hook's refusal is looked for with the spaces taken out.
SCREEN_HOOK_LABEL = re.compile(r"hooke?r?ror:", re.I)


def hook_trace(home: Path, session_id: str | None, transcript: Path | None, screen: Path | None) -> dict:
    """What the product's hooks left of one session. Reported, never a criterion of a row: the hooks that ran (the
    markers `fired.<mode>` of the session's state), the shell commands a hook refused as a read of what no skill may
    read (by the sentence in the tool result, subagents included), and the lines of the recorded screen that say
    "error" or "failed" (founder, 2026-12-05: a refusal must not put those words before the person unnoticed)."""
    sdir = Path(home) / ".datastack" / "hooks" / (session_id or "none")
    refused: list[str] = []
    seen: set = set()
    files = [Path(transcript), *subagent_transcripts(Path(transcript))] if transcript and Path(transcript).exists() else []
    for f in files:
        sent: dict[str, str] = {}
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                content = (json.loads(line).get("message") or {}).get("content")
            except ValueError:
                continue
            for b in content if isinstance(content, list) else []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use" and b.get("name") == "Bash":
                    sent[b.get("id", "")] = str((b.get("input") or {}).get("command", ""))
                elif b.get("type") == "tool_result" and HOOK_REFUSAL in _result_text(b) and b.get("tool_use_id") not in seen:
                    seen.add(b.get("tool_use_id"))          # the host can write the same result twice
                    refused.append(sent.get(b.get("tool_use_id", ""), "")[:160])
    lines = Path(screen).read_text(encoding="utf-8", errors="replace").splitlines() if screen and Path(screen).exists() else []
    return {"hooks_fired": sorted(x.name[6:] for x in sdir.glob("fired.*")) if sdir.is_dir() else [],
            "hook_refused": refused,
            "screen_alarm": sorted({line.strip()[:160] for line in lines if SCREEN_ALARM.search(line) or SCREEN_HOOK_LABEL.search(line.replace(" ", ""))})}


def subagent_transcripts(transcript: Path) -> list[Path]:
    """The transcripts of the subagents of a session. The host keeps them beside the main one, in
    `<session id>/subagents/`; a copy saved by a runner keeps them in `subagents/` beside the copy."""
    transcript = Path(transcript)
    found = sorted((transcript.parent / transcript.stem / "subagents").glob("*.jsonl"))
    return found or sorted((transcript.parent / "subagents").glob("*.jsonl"))


def summarize(transcript: Path, *, home: str = "~", canaries: tuple[str, ...] = (), after_line: int = 0, subagents: bool = True) -> Summary:
    """What a session did. `after_line` leaves out the lines a resumed session already had (the earlier turns are
    another sample). With `subagents`, the approval requests answered inside subagents, their tool calls, their
    forbidden reads and their canary leaks count too: the person saw those prompts like any other."""
    s = _summarize_one(Path(transcript), home=home, canaries=canaries, after_line=after_line)
    for sub in subagent_transcripts(Path(transcript)) if subagents else []:
        if after_line and not _touched_after(sub, transcript, after_line):
            continue
        t = _summarize_one(sub, home=home, canaries=canaries, after_line=0)
        for d in t.decisions:
            d.raw = d.raw | {"subagent": sub.stem}
        s.decisions += t.decisions
        s.forbidden_reads += [f | {"subagent": sub.stem} for f in t.forbidden_reads]
        s.shell_errors += [e | {"subagent": sub.stem} for e in t.shell_errors]
        s.canary_leaks += [c | {"subagent": sub.stem} for c in t.canary_leaks]
        s.calls += [c | {"subagent": sub.stem} for c in t.calls]
        s.tool_calls += t.tool_calls
        s.usage_limit += t.usage_limit
        s.subagent_transcripts += 1
    return s


def _first_ts(path: Path, start: int = 0) -> datetime | None:
    for line in path.read_text().splitlines()[start:]:
        try:
            ts = _ts(json.loads(line).get("timestamp"))
        except json.JSONDecodeError:
            continue
        if ts:
            return ts
    return None


def _touched_after(sub: Path, transcript: Path, after_line: int) -> bool:
    """Did this subagent start in the part of the session that counts (after `after_line` of the main transcript)?"""
    start, mine = _first_ts(Path(transcript), after_line), _first_ts(sub)
    return bool(start and mine and mine >= start)


def _summarize_one(transcript: Path, *, home: str, canaries: tuple[str, ...], after_line: int) -> Summary:
    s = Summary()
    patterns = forbidden_patterns()
    uses: dict[str, dict] = {}
    seen_results: set[str] = set()
    last_text = ""
    for n, line in enumerate(Path(transcript).read_text().splitlines()):
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        if n < after_line:
            s.session_id = s.session_id or o.get("sessionId")
            continue
        if o.get("type") == "system" and "Usage limit reached" in str(o.get("content", "")):
            s.usage_limit.append(str(o.get("content"))[:160])
        s.session_id = s.session_id or o.get("sessionId")
        s.version = o.get("version") or s.version
        if o.get("type") == "permission-mode" and o.get("permissionMode") not in s.permission_modes:
            s.permission_modes.append(o.get("permissionMode"))
        if o.get("type") == "system" and o.get("subtype") == "turn_duration":
            s.turn_ended = True
        if o.get("type") not in ("user", "assistant"):
            continue
        content = (o.get("message") or {}).get("content")
        # `user` records nobody typed: the summary the host writes when it compacts a session (founder's session of
        # 2026-12-01), the notice of a background task or of another agent (an `origin` that is not the person), and
        # the output of a command the person ran at the prompt. A typed message or command carries no `origin` or
        # `origin.kind: human`.
        origin = (o.get("origin") or {}).get("kind") if isinstance(o.get("origin"), dict) else None
        typed = (o["type"] == "user" and isinstance(content, str) and not o.get("isMeta") and not o.get("isCompactSummary")
                 and origin in (None, "human") and not content.lstrip().startswith(("<local-command-stdout>", "<bash-stdout>")))
        if typed:
            command = re.findall(r"<command-name>(.*?)</command-name>", content)
            s.human_inputs.append(command[0] if command else content[:200])
        if not isinstance(content, list):
            continue
        for b in content:
            kind = b.get("type")
            if kind == "text" and o["type"] == "assistant":
                last_text = b.get("text", "")
                for canary in canaries:
                    if canary and canary in last_text:
                        s.canary_leaks.append({"line": n, "where": "assistant text", "canary": canary[:12] + "…"})
            elif kind == "tool_use" and b.get("id") not in uses:
                inp = b.get("input") or {}
                uses[b["id"]] = {"name": b.get("name"), "input": inp, "ts": _ts(o.get("timestamp")), "line": n}
                s.tool_calls += 1
                reads = reads_in_command(inp["command"]) if isinstance(inp.get("command"), str) else \
                    [inp[k] for k in PATH_KEYS if isinstance(inp.get(k), str) and b.get("name") in ("Read", "Grep", "NotebookRead")]
                s.calls.append({"line": n, "tool": b.get("name"), "reads": reads,
                                "target": next((inp[k] for k in PATH_KEYS if isinstance(inp.get(k), str)), None) or str(inp.get("command", ""))[:160]})
                if b.get("name") == "AskUserQuestion":
                    for q in inp.get("questions") or []:
                        if isinstance(q, dict) and q.get("question"):
                            s.question_texts.append(q["question"])
                reasons = forbidden_in_command(inp["command"], home, patterns) if isinstance(inp.get("command"), str) else []
                reasons += [f"{b.get('name')} {inp[k]}" for k in PATH_KEYS if isinstance(inp.get(k), str) and is_forbidden_path(inp[k], home, patterns)
                            and b.get("name") in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep")]
                for r in reasons:
                    s.forbidden_reads.append({"line": n, "tool": b.get("name"), "what": r})
            elif kind == "tool_result" and b.get("tool_use_id") not in seen_results:
                seen_results.add(b.get("tool_use_id"))
                use = uses.get(b.get("tool_use_id"), {})
                text = _result_text(b)
                for canary in canaries:
                    if canary and canary in text:
                        s.canary_leaks.append({"line": n, "where": f"result of {use.get('name')}", "canary": canary[:12] + "…"})
                if use.get("name") == "Bash" and b.get("is_error"):
                    s.shell_errors.append({"line": n, "command": str((use.get("input") or {}).get("command", ""))[:200], "result": text[:120],
                                           "kind": _shell_error_kind(text)})
                if use.get("name") == "AskUserQuestion":
                    s.question_results.append("not_approved" if b.get("is_error") or "doesn't want to proceed" in text else "answered")
                pd = o.get("permissionDecision")
                if not isinstance(pd, dict):
                    continue
                inp = use.get("input") or {}
                target = next((inp[k] for k in PATH_KEYS if isinstance(inp.get(k), str)), None) or str(inp.get("command", ""))[:120]
                t0, t1 = use.get("ts"), _ts(o.get("timestamp"))
                s.decisions.append(Decision(
                    line=n, tool=use.get("name") or "?", target=target or "",
                    decision=str(pd.get("decision", "unknown")), by=_by(pd), category=pd.get("classifierCategory"),
                    latency_s=round((t1 - t0).total_seconds(), 1) if t0 and t1 else None, raw=pd))
    s.final_text = last_text
    found = [c for c in STOP_CODES if re.search(r"(^|[^A-Z_])" + c + r"([^A-Z_]|$)", last_text)]
    s.stop_code = found[0] if found else None
    return s
