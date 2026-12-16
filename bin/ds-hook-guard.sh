#!/usr/bin/env bash
# ds-hook-guard.sh: what the one hook of dataStack's skills holds: the refusal of a shell command that would read
# a file no skill may read. Sourced by bin/ds-hook after ds-hook-lib.sh, never executed.
#
# The freeze of the paths, the snapshot of the repository, the query budget, the evidence log and the held ending
# of the earlier ds-investigate left on 2026-12-08 (the reset of v0.0.1) with the skill they belonged to.
#
# Session state used here, under ~/.datastack/hooks/<session id>/:
#   reads           a skill of DS_READS_SKILLS loaded in this session (never taken back)

# Session directories untouched for 7 days go (gstack does the same when a gate arms).
ds_sweep() { find "$DS_HOOK_STATE" -mindepth 1 -maxdepth 1 -type d -mtime +7 -exec find {} -depth -delete \; 2>/dev/null; return 0; }

# ds_reads_mark SESSION_DIR: a skill of DS_READS_SKILLS loaded in this session. The marker holds nothing and is never
# taken back: what it turns on is one refusal, of a read the host's own rules of the project already forbid.
ds_reads_mark() {
  if [ -f "$1/reads" ]; then touch "$1" 2>/dev/null; return 0; fi
  mkdir -p "$1" 2>/dev/null && [ ! -L "$1/reads" ] && : > "$1/reads" 2>/dev/null || return 1
  ds_sweep
}

# -- reading through the shell ---------------------------------------------------------------------------------------

# ds_shell_read COMMAND ROOT: would this shell command read what no skill may read (`.env`, `.env.*` but for
# `.env.example`, `.mcp.json`)? It leans to yes: the search itself has another way (the files listed by name and one opened with
# the file tool, or a git grep that carries the two exclusions below). The
# command is read as text, by one awk program:
#   - the body of a heredoc is data, not a command, and is left out;
#   - quotes are read one character at a time: a quoted text is put out of the way (a pattern often holds a `|`;
#     what stands for it is not a folder name), unless it is a path that ends in one of those names, which stays;
#     a command substitution inside double quotes, and the text given to `sh -c`, are commands and are judged too;
#   - then every simple command of the line (cut at `;`, `&`, `|` and parentheses) is judged by itself, redirections
#     apart, so what excuses one does not excuse the next;
#   - the body of a heredoc fed to a shell (`bash <<EOF`, `cat <<EOF | sh`) is commands; a command above 100 KB is
#     refused unread. The read grows faster than the size. Measured on 2026-12-10 with the awk of macOS (20200816),
#     machine idle: short quoted words, 0.9 s at 100 KB and 6.7 s at 300 KB, the limit until that day (19 s there
#     with every core busy, at the edge of the 20 s deadline); a command of newlines only, 2.6 s at 100 KB. The
#     longest of 16,433 shell commands in real sessions here was 37 KB. The limit keeps an ordinary long command
#     away from the deadline. It does not bound every shape: command substitutions nested thousands deep take
#     longer than the deadline at 15 KB, and what refuses those is the deadline itself (ds_with_deadline).
# The project root and $PWD are written as `.` first. Returns 0 and says why in DS_WHY. The E2E counter
# (tests/e2e/counters.py, `shell_read`) reads a command the same way; one T0 battery runs both. The program uses no
# character class by name, so an awk that does not know them (mawk 1.3) answers the same.
#   a recursive grep, whatever its target             grep, egrep, fgrep, zgrep, ugrep with -r, -R, --recursive, -d recurse;
#                                                     but for one kept to the folder of this install (below)
#   rg or ag told what to read                        -u, --hidden, --no-ignore, -., -g/--glob/--iglob, -t/--type, -G
#   git that prints what files hold                   git grep, show, diff, format-patch, and the log family (log, reflog,
#                                                     stash show/list, diff-tree, diff-index, diff-files) told to print the patch
#                                                     (-p, -u, -U<n>, --unified, --binary, --patch-with-stat, --cc, -c, ...),
#                                                     unless it carries the two exclusions, or `show <rev>:<path>` or, for show
#                                                     and diff, only a summary (--stat, -s). format-patch always carries the patch.
#   find or xargs with a reader                       find -exec grep|cat|..., xargs grep|cat|...
#   a reader given one of those files by name         cat .env, /bin/cat .env*, sed -n 1p config/.env.local, < .mcp.json,
#                                                     grep x .env and grep -f .env (the name as a file, not as the pattern),
#                                                     git show HEAD:.mcp.json
# The two exclusions (2026-12-06). A folder after `--` excused a git command until then, and a `.mcp.json` or
# a `.env` one folder below was read (`git grep token -- apps`). Now only the two pathspecs below excuse it, each written
# exactly so, in single or double quotes, after `--`, in a command that starts with `git <subcommand>` (or
# `git --no-pager <subcommand>`): measured with git 2.54, with them no tracked, untracked or ignored file of those names
# is read, from any folder of the repository and with any other pathspec beside them. `top` makes them count from the
# root of the repository (without it, `-- :/` or `-- ..` from a subfolder reads the root's file). A command that names
# GIT_LITERAL_PATHSPECS or --recurse-submodules is not excused (the first turns the exclusions into plain names).
#   ':(top,exclude,glob)**/.env*' ':(top,exclude,glob)**/.mcp.json'
# Two holes closed on 2026-12-15, and the `-C` of git read. Each of the two only adds refusals: the command is cut
# where it always was, and every simple command is still judged as before. (1) A `&` that is part of a redirection
# (`2>&1`, `>&2`, `&>`) ends the simple command for this reader, and so does a substitution (`$(...)`, backquotes,
# `<(...)`): the file named after it was left in a "command" with no reader (`cat 2>&1 .env` and `cat $(true) .env`
# passed). What follows such a cut, and the first command inside a substitution, is now refused when it names one of
# the files, whatever reads it (AFTER). (2) A backslash and a line break inside a word (`cat .e\` + line break +
# `nv`): the line break was read as the end of the command, and the shell drops the pair. A command that holds the
# pair is read twice, as it is written and with the pairs taken out (ds_shell_read), and is refused if either
# reading is. (3) `git -C <folder> diff` with the two exclusions was refused: `-C` and one literal folder before the
# subcommand are now read (the exclusions count from the top of whatever repository that folder is in). This is the
# one thing that is let through and was not. A show, a diff or a log that prints the patch without the exclusions
# is refused in every repository, as before.
# A recursive grep kept to the folder of this install (2026-12-06). A model looks for a recipe by name in the files of
# the skill it runs (`grep -rl postgres_verify "$HOME/.claude/skills/ds-connect/"`), which reads no file of the
# project. That one shape is let through: `grep`, options that take no value from the next word, one pattern, and
# targets that are each a whole word written from the root, from `~/` or from `$HOME/` with letters, digits, `.`, `_`
# and `-` only (no `..`, no glob, no variable, no substitution), with no redirection but to /dev/null and nothing glued
# after it; and then only when ds_own_folders finds every target, by its real path, inside the real folder of this
# install, with no link and no file of those names anywhere below it. Everything else about the command is judged as before.
_DS_EXCL_ENV="':(top,exclude,glob)**/.env*'"
_DS_EXCL_MCP="':(top,exclude,glob)**/.mcp.json'"
unset _DS_SHELL_READ_AWK          # never the environment's: when the here-document below fails, nothing else may stand in for the program
IFS= read -r -d '' _DS_SHELL_READ_AWK <<'AWK' || true
function isname(t) { return t ~ ("^(.*[/:])?(" ENVN "[^ /]*|" MCPN ")$") }
function bare(t) { gsub(/ /, "_", t); return " " t " " }      # the path of a quoted name, as one word
function shc(s) { return s ~ /(^| )(\\|[^ ]*\/)?(ba|z|da|k)?sh +(-[a-z]+ +)*-[a-z]*c +$/ }
function find(t, from, ch,    k, p) {                          # where ch next stands in t, read a window at a time
  for (k = from; k <= length(t); k += 512) { p = index(substr(t, k, 512), ch); if (p) return k + p - 1 }
  return 0
}
# What is added to the command being read. The pieces are joined in batches (PEND) and the last 80 characters are
# kept apart (TAIL), so a long command is neither copied nor searched again at every piece; it is judged whole, at
# its end. Quoted texts that follow one another count as one.
function addn(x) {
  if (x == "%Q" && TAIL ~ /%Q ?$/) return
  PEND = PEND x; TAIL = TAIL x; if (length(TAIL) > 80) TAIL = substr(TAIL, length(TAIL) - 79)
  if (length(PEND) > 2000) { CUR = CUR PEND; PEND = "" }
}
# The same command a second time, word for word (EXACT): every quoted text is one %Q, never joined with the next, and
# a quoted path that could be a folder of this install stays, between two X2. Only the recursive grep kept to the
# install reads it, and such a command is short: past 4000 characters it is dropped (EOFF) and nothing is excused.
function adde(x) {
  if (EOFF) return
  if (length(EX) + length(x) > 4000) { EOFF = 1; EX = ""; return }
  EX = EX x
}
function add(x) { addn(x); adde(x) }
function flush(    ex, w, v) {
  if (PEND != "") { CUR = CUR PEND; PEND = "" }
  ex = EX; EX = ""
  # The grep kept to the install is excused only in a line whose every simple command starts with a word of a short
  # list: none of them can change what the word `grep` runs or what its words mean.
  w = ex; sub(/^ +/, "", w); sub(/ .*$/, "", w)
  if (EOFF || (w != "" && w !~ /^(grep|egrep|fgrep|true|false|cat|ls|head|tail|echo|wc|sort|uniq|cut|cd|pwd|test|printf)$/)) OWNBAD = 1
  EOFF = 0
  if (WHY == "" && CUR != "") {
    # What follows a substitution or the `&` of a redirection is still the command that came before it, which the
    # cut hid: a name there is refused whatever reads it (`cat $(true) .env`). A redirection is not an argument.
    v = CUR; gsub(/[0-9]*>+ *[^ ]*/, " ", v)
    if (AFTER && v ~ ("(^|[ /:=])(" ENVN "[^ <>/]*|" MCPN ")([ <>]|$)")) WHY = "reads a file a skill must never read"
    else WHY = classify(CUR, ex)
  }
  CUR = ""; TAIL = ""
}
function command(text, subst,    sc, sp, st, se, so, sa) {     # a command inside the command; subst: it is a substitution
  sc = CUR; sp = PEND; st = TAIL; se = EX; so = EOFF; sa = AFTER; CUR = ""; PEND = ""; TAIL = ""; EX = ""; EOFF = 0; AFTER = subst
  scan(text); flush(); CUR = sc; PEND = sp; TAIL = st; EX = se; EOFF = so; AFTER = sa
}
# kind: s in single quotes, d in double quotes, x in double quotes that held a substitution, a in $'...'.
# Word for word, a quoted text is %Q only when the shell hands it over as it is written and it cannot be an option:
# not empty, not starting with `-` (measured on 2026-12-06: `grep -r '-v' <install>` took the install for the
# pattern and read the project), no `$` inside double quotes, never $'...' (its escapes can spell a `-`). Any other
# quoted text marks the command (X3), and nothing excuses it.
function quoted(buf, wasc, kind) {
  if (wasc) { command(buf, 0); addn("%Q"); adde("%Q"); return }
  # One plain word in quotes is that word to the shell, glued to what stands beside it: 'grep', gr''ep and "git"
  # name the command (measured on 2026-12-06: `'grep' -r token .` passed and read the project with no prompt).
  # An empty text standing alone is still a word (the pattern of `grep -c "" .env`): NEXTC is what follows the quote.
  if (isname(buf)) addn(bare(buf))
  else if (buf == "" && (TAIL == "" || TAIL ~ / $/) && (NEXTC == "" || index(" ;&|()<>", NEXTC))) addn("%Q")
  else if (kind != "x" && buf ~ /^[A-Za-z0-9_-]*$/) addn(buf)
  else addn("%Q")
  if ((kind == "s" && buf ~ ("^" OWNP "$")) || (kind == "d" && buf ~ ("^" OWNH "?" OWNP "$"))) adde(X2 buf X2)
  else if (buf != "" && substr(buf, 1, 1) != "-" && (kind == "s" || (kind == "d" && index(buf, "$") == 0))) adde("%Q")
  else adde(X3)
}
function swap(s, a, r,    k, out) {                            # every a in s becomes r (a is plain text, not an expression)
  out = ""
  while ((k = index(s, a)) > 0) { out = out substr(s, 1, k - 1) r; s = substr(s, k + length(a)) }
  return out s
}
# One pass over the text: quotes and comments out of the way, each simple command judged as soon as it ends (so the
# time grows with the length of the text, not with its square). What a command substitution inside double quotes or
# `sh -c` holds is a command and is judged too.
function scan(t,    n, i, w, c, j, q, d, x, buf, depth, wasc, kind) {
  n = length(t); i = 1
  while (i <= n && WHY == "") {
    w = substr(t, i, 512)
    if (!match(w, SPECIAL)) { add(w); i += 512; continue }
    if (RSTART > 1) { add(substr(w, 1, RSTART - 1)); i += RSTART - 1 }
    c = substr(t, i, 1)
    if (c == "\\") {                                          # g\rep is grep to the shell, and \-r is -r
      if (substr(t, i + 1, 1) ~ /[A-Za-z0-9_-]/) addn(substr(t, i + 1, 1)); else addn(substr(t, i, 2))
      adde(substr(t, i, 2)); i += 2; continue
    }
    if (index(";&|()`", c)) {                                  # `(`, a backquote and `&>` leave more of this command after the cut
      if (c == "(" || c == "`" || (c == "&" && substr(t, i + 1, 1) == ">")) adde(X3)
      # $( <( >( open a substitution; `)` and a backquote close one (or open one); a `&` beside a `<` or a `>` is
      # the `&` of a redirection (2>&1, >&2, &>file). After each, what comes next belongs to a command this cut hid.
      x = (c == ")" || c == "`" || (c == "(" && TAIL ~ /[$<>]$/) || (c == "&" && (TAIL ~ /[<>]$/ || substr(t, i + 1, 1) == ">")))
      flush(); AFTER = x; i++; continue
    }
    if (c == "#") {
      if (TAIL == "" || TAIL ~ / $/) { j = find(t, i, ";"); i = (j ? j : n + 1) } else { add(c); i++ }
      continue
    }
    if (c == "$") {
      if (substr(t, i + 1, 1) != SQ) { add(c); i++; continue }
      j = i + 2                                               # $'...': a backslash escapes the next character
      while (j <= n) { x = substr(t, j, 1); if (x == "\\") { j += 2; continue }; if (x == SQ) break; j++ }
      NEXTC = substr(t, j + 1, 1); quoted(substr(t, i + 2, j - i - 2), 0, "a"); i = j + 1; continue
    }
    if (c == SQ) {
      j = find(t, i + 1, SQ)
      if (j == 0) { buf = substr(t, i + 1); i = n + 1 } else { buf = substr(t, i + 1, j - i - 1); i = j + 1 }
      NEXTC = substr(t, i, 1); quoted(buf, shc(TAIL), "s"); continue
    }
    wasc = shc(TAIL); buf = ""; kind = "d"; i++                 # a double quote
    while (i <= n) {
      w = substr(t, i, 512)
      if (!match(w, DQSPECIAL)) { buf = buf w; i += 512; continue }
      if (RSTART > 1) { buf = buf substr(w, 1, RSTART - 1); i += RSTART - 1 }
      d = substr(t, i, 1)
      if (d == "\\") { buf = buf substr(t, i, 2); i += 2; continue }
      if (d == "\"") { i++; break }
      if (d == "$" && substr(t, i + 1, 1) == "(") {
        depth = 1; j = i + 2
        while (j <= n) {                                      # to its own closing parenthesis, quoted ones apart
          x = substr(t, j, 1)
          if (x == "\\") { j += 2; continue }
          if (x == SQ) { q = find(t, j + 1, SQ); j = (q ? q : n) + 1; continue }
          if (x == "\"") { q = j + 1; while (q <= n) { x = substr(t, q, 1); if (x == "\\") { q += 2; continue }; if (x == "\"") break; q++ }; j = q + 1; continue }
          if (x == "(") depth++; else if (x == ")") { depth--; if (depth == 0) break }
          j++
        }
        command(substr(t, i + 2, j - i - 2), 1); kind = "x"; i = j + 1; continue
      }
      if (d == "`") { j = find(t, i + 1, "`"); if (j == 0) j = n + 1; command(substr(t, i + 1, j - i - 1), 1); kind = "x"; i = j + 1; continue }
      buf = buf d; i++
    }
    NEXTC = substr(t, i, 1); quoted(buf, wasc, kind)
  }
}
# The one shape of a recursive grep kept to the install (see above): its targets go to OWN, one per line, for
# ds_own_folders to look at. x is the command word for word.
function ownsearch(x,    opt, pat, tgt, n, w, i, list) {
  if (NOOWN || x == "" || index(x, X3)) return 0
  gsub(/ [12]?> ?\/dev\/null/, " ", x)
  if (x ~ /[<>]/ || x ~ ("/[.][.](/| |" X2 "|$)")) return 0
  opt = "(-[rRnlLiIhHcoswxEFGPqvab]+|-[mABC] ?[0-9]+|--recursive|--line-number|--files-with-matches|--files-without-match|--ignore-case|--no-messages|--with-filename|--no-filename|--count|--only-matching|--word-regexp|--extended-regexp|--fixed-strings|--colou?r(=(never|always|auto))?|--(include|exclude|exclude-dir)=([A-Za-z0-9_.*-]|%Q)+)"
  pat = "([A-Za-z0-9_.]|%Q)([A-Za-z0-9_.-]|%Q)*"
  tgt = "((" OWNH "|~)?" OWNP "|" X2 OWNH "?" OWNP X2 ")"
  if (x !~ ("^ *[ef]?grep( +" opt ")* +" pat "( +" opt "| +" tgt ")* *$")) return 0
  n = split(x, w, " "); list = ""
  for (i = 1; i <= n; i++) if (w[i] ~ ("^" tgt "$")) { gsub(X2, "", w[i]); list = list w[i] "\n" }
  if (list == "") return 0
  OWN = OWN list
  return 1
}
# Does this git command carry the two exclusions after `--` (see above)?
function gitsafe(s) {
  if (s ~ /(^| )[^ :-][^ ]*:/) return 0              # <rev>:<path> names an object, and no pathspec limits it
  # `-C <folder>` before the subcommand: the exclusions count from the top of whatever repository that folder is in
  return !GITLIT && s ~ ("^ *git +(--no-pager +)?(-C +" GLIT " +(--no-pager +)?)?(grep|show|diff|log|whatchanged|reflog|diff-tree|diff-index|diff-files|format-patch|stash) ") && s ~ (" -- (.* )?" X2 "E( |$)") && s ~ (" -- (.* )?" X2 "M( |$)")
}
function classify(s, ex,    b, e, name, pn, readers, greps, git, gopt, patch, summary, lines, s2) {
  b = "(^| )(\\\\|[^ ]*/)?"; e = "([ <>]|$)"
  name = "(" ENVN "[^ <>]*|" MCPN "[^ <>]*|\\.[A-Za-z._-]*[*?[][^ <>]*)"
  pn = "([^ ]*/)?" name e
  if (s ~ "< *" pn) return "reads a file a skill must never read"
  gsub(/[0-9]*[<>]+ *[^ ]*/, " ", s)                 # a redirection is not an argument (nor a folder)
  gsub(/^git-/, "git ", s); gsub(/ git-/, " git ", s); gsub(/\/git-/, "/git ", s)   # git-grep is git grep
  readers = "(cat|zcat|bat|head|tail|less|more|sed|awk|strings|xxd|od|base64|nl|tac|cut|sort|uniq|diff|cmp|cp|mv|source|\\.|python3?|node|perl|ruby|open|vim?|nano|tee|wc|jq|yq|xargs|env|export)"
  greps = "([efzug]?grep|rg|ag)"; git = "git (.* )?"
  # Every spelling that makes git print the patch, checked against git 2.54 (a summary flag does not undo any of them).
  # -p and -u also count inside a cluster of short options (-pM, -Wp, -pSmain), unless an option that takes the rest
  # of the word as its value comes first (-Supdate, -Gpattern, -Opath, -Ipattern, -L...).
  patch = " (-[A-FHJKMNP-RT-Za-z]*[pu][^ <>]*|--patch|-U[0-9]*|--unified(=[0-9]*)?|--patch-with-stat|--patch-with-raw|--binary|--cc|--dd|--remerge-diff|--diff-merges(=[^ ]*)?|--full-diff)" e
  summary = " (--stat(=[^ ]*)?|--name-only|--name-status|--numstat|--shortstat|--summary|--compact-summary|--dirstat(=[^ ]*)?|--raw|--quiet|--no-patch|-s|--check)" e
  logs = "(log|whatchanged|reflog|diff-tree|diff-index|diff-files|stash +(show|list))"
  lines = "([efzug]?grep|cat|head|tail|sed|awk|strings|less|more)"
  if (s ~ b "[efzug]?grep (.* )?(-[A-Za-z]*[rR][A-Za-z]*|--recursive|--dereference-recursive|-d *recurse|--directories=recurse)" e && !ownsearch(ex))
    return RGREP
  if (s ~ b "(rg|ag) (.* )?(-[A-Za-z]*[ugtG][A-Za-z]*|--hidden|--no-ignore[a-z-]*|--unrestricted|--i?glob(=[^ ]*)?|--type(=[^ ]*)?|-\\.)" e)
    return "tells the search which files to read, hidden and ignored ones included, so it can read the files a skill must never read"
  # A configuration given on the command line can name the subcommand (`-c alias.g=grep g ...`) or a command git runs
  # (`-c alias.x='!cat .env'`, `-c core.pager='...'`): measured on 2026-12-06, both passed. Refused: an alias, a
  # setting that is not one plain word (a quote, a backslash, a `$`), one that includes another file of settings,
  # --config-env and GIT_CONFIG in the text; a
  # plain `-c core.pager=cat` stays.
  gopt = "((-C|-c|--git-dir|--work-tree|--namespace|--exec-path|--super-prefix) +[^ ]+ +|--?[A-Za-z-]+(=[^ ]*)? +)*"
  if (s ~ b "git +" gopt "(-c +([^ ]*[^A-Za-z0-9._=/ -]|[aA][lL][iI][aA][sS][.]|[iI][nN][cC][lL][uU][dD][eE])|--config-env[ =])" || (GITCFG && s ~ b "git" e))
    return "gives git an alias or a quoted setting on the command line, which hides what it reads"
  if (s ~ b git "grep" e && !gitsafe(s))
    return "is a git grep without the two exclusions, which reads every file under its target, a tracked .mcp.json included"
  # `git show` of files only (every argument that is not an option is <rev>:<path>) prints those files and no other.
  if (s ~ b git "format-patch" e && !gitsafe(s))       # its -s is --signoff, and its --stat comes with the patch
    return "prints what the files of a commit hold without the two exclusions, a tracked .mcp.json included"
  if (s ~ b git "(show|diff)" e && !gitsafe(s) && !(s ~ summary && s !~ patch) && !(s ~ b git "show( +(-[^ ]+|([^ :-][^ :]*)?:(\\./)?[A-Za-z0-9_][^ ]*))+ *$" && s ~ / ([^ :-][^ :]*)?:(\.\/)?[A-Za-z0-9_]/))
    return "prints what the files of a commit hold without the two exclusions, a tracked .mcp.json included (--stat prints none)"
  if (s ~ b git logs e && !gitsafe(s) && (s ~ patch || s ~ b git logs " (.* )?-c" e))
    return "prints what the files of a commit hold without the two exclusions, a tracked .mcp.json included (--stat prints none)"
  if (s ~ b "find .*-exec(dir)? +(\\\\|[^ ]*/)?([efzug]?grep|cat|head|tail|sed|awk|less|more|strings|xxd|od)" e || s ~ b "xargs (.* )?(\\\\|[^ ]*/)?" lines e)
    return "reads every file handed to it by a find or an xargs, the files a skill must never read included"
  if (s ~ b readers " (.* )?" pn || s ~ b git "(show|cat-file|log|diff|blame|annotate|archive) (.*[ :/])?(" ENVN "[^ <>]*|" MCPN ")" e)
    return "reads a file a skill must never read"
  if (s ~ b greps e) {
    if (s ~ " (-f|--file)[ =]+" pn) return "reads a file a skill must never read"      # a file of patterns is a file read
    s2 = s; gsub(/ (-e|-f|--regexp|--file)[ =]+[^ ]+/, " ", s2)
    if (s2 == s && s ~ b greps " +(-[^ ]+ +)*[^ -][^ ]* +(.* )?" pn) return "reads a file a skill must never read"
    if (s2 != s && s2 ~ b greps " +(.* )?" pn) return "reads a file a skill must never read"
  }
  return ""
}
BEGIN {
  X2 = sprintf("%c", 2); X3 = sprintf("%c", 3)       # ds_shell_read refuses a command that holds one of the two, so no command can write them
  # The two names in any case: a file system that folds case (a Mac's) opens `.env` when the command says `.ENV`.
  ENVN = "[.][eE][nN][vV]"; MCPN = "[.][mM][cC][pP][.][jJ][sS][oO][nN]"
  OWNP = "(/[A-Za-z0-9._-]+)+/?"; OWNH = "([$]HOME|[$][{]HOME[}])"
  EXE = ":(top,exclude,glob)**/.env*"; EXM = ":(top,exclude,glob)**/.mcp.json"
  RGREP = "is a recursive grep, which reads every file under its target, the files a skill must never read included"
}
BEGIN { GLIT = "[A-Za-z0-9._/][A-Za-z0-9._/-]*" }     # one folder, read after the quotes are gone: no variable but $PWD, no glob, no substitution, and it cannot be an option
BEGIN { RS = sprintf("%c", 1); SQ = sprintf("%c", 39); SPECIAL = "[\\\\#\"$;&|()`" SQ "]"; DQSPECIAL = "[\\\\\"$`]"; HEREDOC = "(^|[^<])<<-?[ \t]*[A-Za-z_\"\\\\" SQ "][^ \t<;&|)]*" }
# The whole command is one record. It is read span by span: a span ends with the line that opens a heredoc, and the
# body of the heredoc is left out (data), unless a shell is fed with it, in which case it is a span of commands.
function span(s) {
  gsub(/\n/, ";", s); gsub(/\t/, " ", s)
  s = swap(s, SQ EXE SQ, X2 "E"); s = swap(s, "\"" EXE "\"", X2 "E"); s = swap(s, SQ EXM SQ, X2 "M"); s = swap(s, "\"" EXM "\"", X2 "M")
  gsub(/\.env\.example/, "", s); scan(s); flush()
}
{
  t = $0; n = length(t)
  if (n > 100000) { print "is too long to be checked (" n " bytes; the limit is 100000)"; DONE = 1; exit }   # read time grows faster than the size
  if (JOIN) {                                          # the second reading: every backslash and line break taken out, as the shell does
    gsub(/\\\\/, X2, t); gsub(/\\\n/, "", t)              # (a backslash that another backslash escapes starts none: the pairs of backslashes are set aside first)
    JU = ""; while ((JI = index(t, X2)) > 0) { JU = JU substr(t, 1, JI - 1) "\\\\"; t = substr(t, JI + 1) }   # put back by hand: split() of this awk also cuts at a line break
    t = JU t
    n = length(t)
  }
  CUR = ""; PEND = ""; TAIL = ""; EX = ""; EOFF = 0; OWN = ""; WHY = ""; pos = 1; from = 1; until = ""; AFTER = 0
  # What undoes an excuse, looked for with quotes and backslashes out of the way: a name that turns the exclusions into
  # plain names, and whatever changes what `grep`, `~` or `$HOME` mean in this command.
  bare2 = t; gsub(/["\\]/, "", bare2); gsub(SQ, "", bare2)
  GITLIT = (GITENV != "" || bare2 ~ /PATHSPECS|recurse-submodules|full-diff/)   # --full-diff prints the whole patch, whatever the pathspec
  GITCFG = (bare2 ~ /GIT_CONFIG/)                      # GIT_CONFIG_COUNT and its keys give git an alias as `-c` does
  # For the grep kept to the install: any variable but $HOME, any assignment, any brace, and the words that define or
  # load what a command means (measured: `x=; export GREP${x}_OPTIONS=...` and `eval "g${x}rep() {...}"` passed).
  home2 = bare2; gsub(/[$][{]HOME[}]/, "", home2); gsub(/[$]HOME/, "", home2)
  eq2 = home2; gsub(/--(include|exclude|exclude-dir|colou?r)=/, "", eq2)
  NOOWN = (home2 ~ /HOME|[$]|[{}]/ || eq2 ~ /=/ || bare2 ~ /GREP_|IFS|alias|function|eval|source|export|declare|typeset|grep *[(]/)
  while (pos <= n && WHY == "") {
    e = find(t, pos, "\n"); if (!e) e = n + 1
    l = substr(t, pos, e - pos)
    if (until != "") {
      x = l; if (dash) sub(/^\t+/, "", x)
      if (x == until) { if (shell) span(substr(t, from, pos - from)); until = ""; from = e + 1 }
    } else if (match(l, HEREDOC)) {
      p = RSTART + index(substr(l, RSTART), "<<") - 1; pre = substr(l, 1, p - 1); tag = substr(l, p, RSTART + RLENGTH - p); post = substr(l, RSTART + RLENGTH)
      x = pre; d1 = gsub(/"/, "", x); x = pre; d2 = gsub(SQ, "", x)
      if (d1 % 2 == 0 && d2 % 2 == 0) {                  # not a `<<` written inside quotes
        dash = (tag ~ /^<<-/); sub(/^<<-?[ \t]*/, "", tag); gsub(/["\\]/, "", tag); gsub(SQ, "", tag); until = tag
        shell = (pre ~ /(^|[ \t;&|(])(\\|[^ \t]*\/)?(ba|z|da|k)?sh([ \t]+[^ \t;&|]+)*[ \t]*$/ || post ~ /\|[ \t]*(\\|[^ \t]*\/)?(ba|z|da|k)?sh([ \t;&|)]|$)/)
        span(substr(t, from, e - from)); from = e + 1
      }
    }
    pos = e + 1
  }
  if (WHY == "" && from <= n && (until == "" || shell)) span(substr(t, from))
  if (WHY != "") { print WHY; DONE = 1; exit }
}
END { if (!DONE && OWN != "") { if (OWNBAD) print RGREP; else printf "OWN\n%s\n%s", RGREP, OWN } }
AWK

# ds_own_folders TARGETS (one per line, as written): is every one, by its real path, inside one of the product's
# folders (skills, skills-agents, src, docs, bin) of the real folder of this install (the one line of the `install`
# file `setup` writes), with no link and no file a skill must never read anywhere below it? The install itself is
# not a target: a checkout someone develops in holds far more than the product (measured: 16 s to walk 293,000 files). A target that does not exist, a link given as a file, a HOME the shell could split or expand, a
# GREP_OPTIONS in the environment, or a `find` that fails (it prints an error, ends with a status other than 0, or is
# not there): no.
ds_own_folders() {
  local base real p hit
  [ -z "${GREP_OPTIONS:-}" ] || return 1
  case "${HOME:-}" in ""|*[!A-Za-z0-9._/-]*) return 1 ;; esac
  [ -f "$DS_STATE_DIR/install" ] || return 1
  IFS= read -r base < "$DS_STATE_DIR/install" || [ -n "${base:-}" ] || return 1
  base="$(cd "$base" 2>/dev/null && pwd -P)" || return 1
  [ -n "$base" ] && [ "$base" != / ] && [ -f "$base/src/gates/cases.yaml" ] || return 1
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    case "$p" in '~/'*) p="$HOME/${p#\~/}" ;; '$HOME/'*) p="$HOME/${p#\$HOME/}" ;; '${HOME}/'*) p="$HOME/${p#\$\{HOME\}/}" ;; /*) ;; *) return 1 ;; esac
    p="${p%/}"
    if [ -d "$p" ]; then real="$(cd "$p" 2>/dev/null && pwd -P)" || return 1
    elif [ -f "$p" ] && [ ! -L "$p" ]; then real="$(cd "${p%/*}" 2>/dev/null && pwd -P)/${p##*/}" || return 1
    else return 1; fi
    case "$real/" in "$base"/skills/*|"$base"/skills-agents/*|"$base"/src/*|"$base"/docs/*|"$base"/bin/*) ;; *) return 1 ;; esac
    # The whole answer of `find`, and its status: until 2026-12-10 only its first line was read, so a `find` that
    # failed without a word (killed, or an error it did not print) left the folder looking clean.
    hit="$(find "$real" \( -type l -o \( -name '.env*' ! -name '.env.example' \) -o -name '.mcp.json' \) -print 2>&1)" || return 1
    [ -z "$hit" ] || return 1
  # A here-string bash could not create (no room for its temporary file) runs the loop zero times: no target was
  # looked at, so nothing is excused. Until 2026-12-10 that case fell through to the "yes" below.
  done <<< "$1" || return 1
  return 0
}

ds_shell_read() {
  local n="$1" root="$2" bs='\'
  # The program itself. A here-document bash could not create (no room for its temporary file) leaves it unset, and
  # awk runs an empty program with status 0 and no answer, which would read as "reads none of those files".
  case "${_DS_SHELL_READ_AWK:-}" in *'END { if (!DONE && OWN != "")'*) ;; *)
    DS_WHY="could not be checked (the program that reads it did not load)"; return 0 ;; esac
  case "$n" in *$'\001'*|*$'\002'*|*$'\003'*) DS_WHY="holds a control character, so what it reads cannot be checked"; return 0 ;; esac
  n="${n//\"\$PWD\"/.}"; n="${n//\"\$\{PWD\}\"/.}"; n="${n//\$PWD/.}"; n="${n//\$\{PWD\}/.}"
  if [ -n "$root" ]; then n="${n//\"$root\"/.}"; n="${n//"$root"/.}"; fi
  _ds_shell_read_one "$n"
  # A backslash and a line break: the shell drops the pair and the line goes on, so `cat .e\` + line break + `nv` is
  # `cat .env`. The reading above took the line break for the end of a command. A second reading takes the pairs
  # out (JOIN, in the program: bash 3.2 takes seconds to do it in a long command), and the command is refused if
  # either reading is.
  if [ -z "$DS_WHY" ]; then
    case "$n" in *"$bs"$'\n'*) _ds_shell_read_one "$n" 1 ;; esac
  fi
  [ -n "$DS_WHY" ]
}
# One reading of one text; with a second argument, the reading with the line continuations taken out. It sets
# DS_WHY: empty when the text reads none of those files.
_ds_shell_read_one() {
  local n="$1" out
  # A reader that dies read nothing, and a command nobody read is refused (a hook that denies and breaks denies): awk
  # missing, killed, or stopped by an error of its own. Until 2026-12-10 its empty answer was taken for "reads none of
  # those files" and the command went through (measured with an awk that dies at once: `cat .env` was not refused).
  # The program ends with status 0 on every path of its own.
  out="$(printf '%s' "$n" | LC_ALL=C awk -v GITENV="${GIT_LITERAL_PATHSPECS:+1}" -v JOIN="${2:-}" "$_DS_SHELL_READ_AWK")" || {
    DS_WHY="could not be checked (the program that reads it stopped with an error)"; return 0; }
  case "$out" in
    OWN$'\n'*)                                        # a recursive grep that names only folders that may be the install's
      out="${out#OWN$'\n'}"
      if ds_own_folders "${out#*$'\n'}"; then DS_WHY=""; else DS_WHY="${out%%$'\n'*}"; fi ;;
    *) DS_WHY="$out" ;;
  esac
}
