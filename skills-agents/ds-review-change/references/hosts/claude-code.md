<!-- AUTO-GENERATED from claude-code.md.tmpl and src/gates/cases.yaml by tools/gen.py. Do not edit. -->
# Host guide: Claude Code

This file holds everything that is specific to Claude Code. The body of every skill is host-neutral (D16); paths and rule syntax live here (D33). The rule lists below are generated from `src/gates/cases.yaml` by `tools/gen.py`.

## Where things are

- Skills: `~/.claude/skills/<skill>/SKILL.md`; the dataStack checkout is `~/.claude/skills/datastack` and `./setup` links one top-level directory per skill. A new top-level directory needs `/reload-skills` once in the first install.
- Permission rules for this project: `.claude/settings.local.json`. On macOS and Linux (Claude Code 2.1.211 or later) it lives at the repository root even when the session starts in a subdirectory; on Windows, outside a git repository, or when the root is not owned by you, it stays next to `.claude/settings.json` in the starting directory. Relative rules in it anchor at the session's primary working directory, so the fragment assumes you start Claude Code at the repository root. The file sits inside the protected `.claude` directory: in `auto` a write to it goes to the classifier, not to you. The stop before writing it is dataStack's own: the `connect` section installs it without a question (D91: the rules only restrict the agent, stay in your project and `ds-connect` undoes them): it copies the fragment below (`references/hosts/claude-code.json` of the skill) to `.datastack/local/proposed-host/` with `cp` (before the Edit only in a fresh project: no registry, no rule asking on that directory yet and no earlier copy; after the Edit is confirmed on every other run; a copy left there without a registry, by a run that stopped before writing one, decides nothing and can be deleted), applies the diff with a pointed Edit, and, after the verification, lists in the registry's `added` exactly what it added. In `auto` the classifier still decides that write.
- Known limit of Undo: the registry, with its `added`, is written at the end of the `connect` section, also when the verification fails or is refused. Only a crash, or a refused Write, between the Edit of `.claude/settings.local.json` and that Write loses `added`: the rules stay, a later run counts them as already present, and Undo then leaves them; remove them by hand with `.datastack/local/proposed-host/claude-code.json` as the list. The same gap after an upgrade of dataStack, when the new fragment was already copied, can make a rule you had before, and that the new fragment also carries, count as dataStack's, so Undo would remove it.
- Known limit of an upgrade: a rule that a newer dataStack no longer carries leaves `.claude/settings.local.json` only the next time the `connect` section runs over the registry (a reconfigure, a new data server, an unverified registry); until then it stays, which is the safe side (one rule more, never one less). That run removes only entries the earlier copy lists and the registry does not list under `added.already_present`; a rule of yours identical to one of the fragment is in `already_present` and is never removed, by the upgrade or by Undo, except in the gap above (a crash or a refused Write between the copy and the registry).
- Permission modes: the default interactive mode is `auto`, where a classifier approves or blocks commands without a rule and does not prompt. Only an explicit `ask` rule guarantees a prompt, in every mode that prompts, including `auto` and `bypassPermissions`; in `dontAsk` a matching ask rule denies instead of asking. Precedence: deny, then ask, then allow. An installed mod can approve a call that a rule would stop when there are no managed settings and no Team or Enterprise login.
- Bypass detection: the `connect` section reads only two keys, `defaultMode` and `allowManagedPermissionRulesOnly`, in the four settings scopes: project `.claude/settings.json`, local `.claude/settings.local.json`, user `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json`, and managed `/Library/Application Support/ClaudeCode/managed-settings.json` (macOS) or `/etc/claude-code/managed-settings.json` (Linux and WSL). An extraction of two keys by `grep`, not a read of the file: the user file may hold an `env` block with secrets, so nothing else of it is ever printed. `bypassPermissions` takes effect only from the user or managed file; a file that cannot be read or a blocked command is `not-verifiable`; all three become a global warning. A flag of the command line such as `--permission-mode` or `--dangerously-skip-permissions` is not seen at all (measured 2026-12-09: sessions started with one wrote no warning): a declared limit. `allowManagedPermissionRulesOnly: true` is `NEEDS_CONTEXT`. Optional hardening the person may accept: `disableBypassPermissionsMode: "disable"`.
- Host commands the `connect` section runs (the skill body is host-neutral, so they live here):
  - host version: `claude --version`. It reports the installed binary, not the session that is running (a real run on a 2.1.321 session printed 2.1.322 after an auto-update); the registry records it as `binary_version`. The skill-integrity deny applies behind a symlink from 2.1.268; the `Read` deny covers `Write` from 2.1.228;
  - settings check, two keys only, in the four scopes: `for f in .claude/settings.json .claude/settings.local.json "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" "/Library/Application Support/ClaudeCode/managed-settings.json" /etc/claude-code/managed-settings.json; do [ -f "$f" ] && printf '%s: ' "$f" && grep -oE '"(defaultMode|allowManagedPermissionRulesOnly)"[[:space:]]*:[[:space:]]*("[A-Za-z]+"|true|false)' "$f" | tr '\n' ' ' && echo; done; true` (macOS and Linux paths; the closing `; true` keeps a file that is not there, the usual case for the managed ones, from showing as a failed command; `grep` is read-only and prints only those two keys; nothing else of those files is read or printed). `defaultMode: bypassPermissions` takes effect only from the user or managed file; a project or local `auto` or `bypassPermissions` does not take effect and forces the built-in default instead of the user's value, which is why all four scopes are read (`jq` is not used: it is absent on Debian images and not in the read-only set); a file that cannot be read, or a blocked command, is `not-verifiable`; `allowManagedPermissionRulesOnly: true` in the managed file means the local rules are ignored: `NEEDS_CONTEXT`; `defaultMode: dontAsk` in any scope: `NEEDS_CONTEXT` before the batch (`dontAsk` denies the question tool and every write to `.claude/`, D86);
  - before the agent reads `.claude/settings.local.json` for the diff, the secret count (the only copy of this regex; it comes from `secret_count_regex` in the cases file): `GREP_OPTIONS= LC_ALL=C grep -UaciE '[a-z][a-z0-9+.-]*://[^/@[:space:]]+:[^@[:space:]]+@|((password|passwd|secret)(_[a-z0-9]+)*|token|api[_-]?key|_key)"?[[:space:]]*[=:][[:space:]]*(\\?")?([^*$"\\[:space:],})]|\\[^"[:space:]])|bearer[[:space:]]+[A-Za-z0-9._-]|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+\.|(^|[^a-z0-9])sk[-_](live|test|ant|proj)[-_]|gh[pousr]_[A-Za-z0-9]{20,}|sbp_[A-Za-z0-9]{20,}|sb_secret_[A-Za-z0-9_-]{10,}' .claude/settings.local.json 2>/dev/null | sed 's/^/secrets /'; { LC_ALL=C tr -cd '\000\376\377' < .claude/settings.local.json; } 2>/dev/null | wc -c | sed 's/^ */non-text /'` is one command that prints only two numbers: `secrets <n>`, the lines that look like a secret, and `non-text <n>`, how many of its bytes are NUL, 0xFE or 0xFF, three bytes a UTF-8 text file never holds. With any of them the first number cannot be trusted: UTF-16 and UTF-32 hold a NUL in almost every character and their secrets can count 0 (always in BSD `grep`; in the host's own `grep` when there is no BOM), and a file that starts with the bytes FE FF or FF FE is taken as UTF-16 by the host's `grep`, which then misses the secrets of the UTF-8 text after them. So `non-text` above 0 is the same stop as `secrets` above 0; a settings file the host can load holds none of the three. What counts as a secret (a URL with a password, `PGPASSWORD=`, `"password":`, a secret, a token, an API key or a name ending in `_KEY`, a Bearer header, a JWT, an `sk-`/`ghp_`/`sbp_`/`sb_secret_` key; the fragment's own rules count 0 because their value is `*`; a variable reference such as `--password=$VAR`, a command substitution `TOKEN=$(...)` and a search for the word `rg "password:"` count 0; not covered: a secret whose value starts with `$` (a literal, a bcrypt hash `$2b$...`, an ANSI-C string `$'...'`), a value whose first character is an escaped quote, JSON inside a shell argument (`curl -d '{\"token\":\"abc\"}'`), a value that starts with `*`, `,`, `}` or `)`, a quoted value that starts with a space or with a second quote (`--password=\" x\"`, `\"\"x`), a name or sign written as a JSON escape (`PGPASSWORD\u003dx`), a file in UTF-7, a client flag such as `mysql -p<password>`, Basic auth, other vendors' key shapes); above 0 the person removes those lines first. Run it exactly as written: `GREP_OPTIONS=` empties options a BSD `grep` would take from the environment (`-q` would print nothing), and three flags make every byte matchable text, each for one `grep`: `-a` (with a NUL in the file the host's own `grep`, an embedded ugrep, prints nothing), `-U` (that ugrep ignores `LC_ALL`, and without `-U` a secret holding one Latin-1 byte counts 0) and `LC_ALL=C` (BSD `grep` in a UTF-8 locale misses a secret when such a byte comes before it or inside it on the line); the order `-Ua` matters, because in BSD `grep` a `-U` after `-a` stops printing the lines of a file that holds a NUL. When there is no `secrets` line, `if [ -e .claude/settings.local.json ] || [ -L .claude/settings.local.json ]; then echo 'file yes'; else echo 'file no'; fi` tells a missing file (only the line `file no`: counts 0) from a file that could not be checked (`file yes` or anything else: a stop, failed closed: the agent does not read it). The second count reads the file through `tr`, which lets only those three bytes through to `wc`; nothing but the number is printed;
  - only when that count is above 0, the numbers of those lines, for the stop message: `GREP_OPTIONS= LC_ALL=C grep -UaniE '[a-z][a-z0-9+.-]*://[^/@[:space:]]+:[^@[:space:]]+@|((password|passwd|secret)(_[a-z0-9]+)*|token|api[_-]?key|_key)"?[[:space:]]*[=:][[:space:]]*(\\?")?([^*$"\\[:space:],})]|\\[^"[:space:]])|bearer[[:space:]]+[A-Za-z0-9._-]|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+\.|(^|[^a-z0-9])sk[-_](live|test|ant|proj)[-_]|gh[pousr]_[A-Za-z0-9]{20,}|sbp_[A-Za-z0-9]{20,}|sb_secret_[A-Za-z0-9_-]{10,}' .claude/settings.local.json 2>/dev/null | LC_ALL=C cut -d: -f1 | tr -cd '0-9\n'`. The matching lines go through the pipe; `cut` keeps the text before the first `:` and `tr` drops every byte that is not a digit or a newline, so only line numbers are printed (without the `GREP_OPTIONS=` prefix a context flag in the environment would send a neighbour line through, and its digits would pass the `tr`); never run it without the prefix, the `cut` and the `tr`, and never show a line's content. Both commands are rendered from the same `secret_count_regex` of the cases file. Measured on BSD grep 2.6.0 and on the `grep` of the Claude Code shell (ugrep 7.8.4); whether the host prompts on these two commands is not measured;
  - after the Edit, confirmation that the fragment is in the file, with command texts that no ask or deny rule of the fragment matches (T0 emulation; on the real engine only the earlier `grep -cF` forms were measured, the two `grep -cE` below are a T2 probe): `grep -cF 'Read(!.env.example)' .claude/settings.local.json`, `grep -cF 'Edit(.datastack/local/**)' .claude/settings.local.json`, `grep -cE 'Bash\(\*p[s]ql \*\)' .claude/settings.local.json` and `grep -cE 'Read\(\.e[n]v\)' .claude/settings.local.json`, all at least 1;
  - versions of the data clients: never a version or lookup command that names the Postgres client (its text fires the `Bash(*psql *)` ask the skill just installed); the skill reads them from `"$(cat ~/.datastack/install)/setup" --status`, which is not in the read-only set (an ordinary approval in manual mode, the classifier in `auto`); if blocked, the versions are `not-verifiable` and the skill does not retry;
  - data servers without a lock (D90), in the connection check of every skill: `for f in .claude/settings.local.json .claude/settings.json "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json"; do [ -f "$f" ] && grep -oHE '"(ask|allow|deny)"|"mcp__[A-Za-z0-9_*-]{1,200}"?|"Edit\(\.datastack/metrics/\*\*\)"' "$f" 2>/dev/null; done; true`. It only reads, one `grep` per file that exists (a path that is not a file is skipped, and the command succeeds with none); it prints only the keys `"ask"`, `"allow"`, `"deny"`, the server-wide rules `"mcp__<prefix>__*"`, every other rule that names an MCP server or tool (wherever a double quote followed by `mcp__` appears, the run of letters, digits, `_`, `-` and `*` right after it, 200 characters at most), the marks `"mcp__<prefix>__datastack_verified_read_only"` of a verified server and the one rule of the metric contracts (`"Edit(.datastack/metrics/**)"`), in file order, never another byte of the three files (the user file can hold an `env` block with secrets: at each place where a quote, plain or escaped, is followed by `mcp__`, that run is printed and nothing after the character that ends it, be it a space, a colon, a slash, a dot or a quote); never `~/.claude.json`. Each rule belongs to the last key printed before it in the same file. The rule is written from the tool names, not from the configuration key: a server `my.server` has tools `mcp__my_server__<tool>` and the rule `mcp__my_server__*`; a plugin's server `mcp__plugin_<plugin>_<server>__*`; a claude.ai connector `mcp__claude_ai_<server>__*`; case copied exactly. Honest label (here, not on the screen): The check sees only what the session shows: not a managed rule kept outside these files, not allowManagedPermissionRulesOnly, not a mod with tool.check, not a server that connects after the check, not a cloud session (where settings.local.json is not read). A server added with the session open may need a restart to appear (not documented; T2). A rule written with the session open starts to hold about one second later (measured on 2.1.335). The check reads text: a settings file the host skips for an error, a session started with other setting sources, or an `ask` list written outside `permissions`, still shows its rules here. A key or a name written with JSON escapes is not read as that key or name, and the word `ask` or `deny` put as an entry inside an allow list makes the rules after it read as asks or denies (the host skips that entry and honours the rest); a file with a NUL byte shows no rule. Wherever a double quote followed by `mcp__` appears in a settings file, the run of letters, digits, `_`, `-` and `*` right after it is printed, 200 characters at most: a rule name whole, and of any other value only that run (so a secret is touched only where a quote, plain or escaped, is followed by `mcp__`, and only up to the next other character). A string longer than that, or one that goes on with another character, is printed cut, without its closing quote: a cut name is never read as a lock or a mark, and under an allow it holds the lift when it begins with `mcp__<prefix>` or is a beginning of it. A JSON escape inside the letters `mcp__` themselves, or of the character right after them (the first of the server's name), is not seen at all: nothing is printed and the lift is made. A cut name can also hold the lift of a server it does not name (a sibling whose name begins the same way, or a hook matcher written as a regex after an allow list): that errs toward keeping the approval. In a single-byte locale a Latin-1 letter passes as a letter. The mark of a verified server counts only under `ask`, and nothing but the connect section should write it: a mark put by hand reads as a lock that is not there.
  - the fragment to apply is the JSON below (`references/hosts/claude-code.json`); a file or DuckDB route applies `references/hosts/claude-code-file.json` instead, which is the same plus the `allow` of the locked recipe shown in the table; the `connect` section adds the three lists of the route's fragment to `.claude/settings.local.json` with a pointed Edit (creating the file with `{"permissions": {...}}` when absent) and, in the same Edit, removes any `allow` entry of that file whose rule names `psql` (D62 item 5). Allows in other settings files are not read: `ask` wins over `allow` in every scope. That is why an allow of yours on a data server does nothing while its rule on every tool stands, and why the section does not lift that rule (Decision 1 of 2026-12-08) when the check's command shows one.
- Conflict = `NEEDS_CONTEXT`: an existing deny or ask that blocks or cancels what the `connect` section writes, or managed settings with `allowManagedPermissionRulesOnly` (the local file is ignored). An existing allow never conflicts, because ask and deny win over allow.

## Honest label

A Bash rule matches the command text and is not a security boundary around the program: `sh -c '...'` and `/usr/bin/x` pass beside it. The deny on secret files covers the Read tool, the file commands Claude Code recognizes in Bash (`cat`, `head`, `tail`, `sed`, `tee`) and the targets of redirections; it does not cover a Python or Node script that opens the file itself, `grep -r`, or a variable already in the shell. OS-level blocking exists only with the Claude Code sandbox, off by default and unavailable on native Windows (WSL 2 only).

The approval on every query, once lifted (Decision 1 of 2026-12-08). It happens only when you ask for it through `ds-connect` and the database itself showed that the access only reads. From then on dataStack's rule no longer stops a query to that server: in the default mode and in `acceptEdits` Claude Code itself still asks, in `auto` its classifier judges each query, in `bypassPermissions` nobody does. "Verified" means the tables cannot be changed, not what a query reads or sends to the model. Not covered: the "Yes, and don't ask again" of Claude Code's own dialog, which is offered on the very query that verifies the access (picked there, that session's queries run by that answer once the rule leaves, with nobody judging them, and dataStack does not see it); `bypassPermissions` started by a flag of the command line; an allow in managed settings, in a flag, or written so that a check that reads text cannot see it; a session in which neither `ds-connect` nor `ds-investigate` runs (the root skill alone included), which verifies nothing again; and a rule written by Edit takes a moment to hold (measured: not yet right after the Edit, holding five seconds later). To put the approval back on every query, reconfigure the connection in `ds-connect`; its Undo does the opposite: it takes every rule of dataStack out, that one included.

Skill integrity (D63): the deny on `Edit(~/.claude/skills/datastack/**)`, `Edit(~/.claude/skills/ds-*/**)` and `Edit(~/.agents/skills/ds-*/**)` locks the normal editing door (Edit, Write, redirections, `sed -i`, `tee`, `cp`, `mv`) on the installed skill text in every mode, including `bypassPermissions`; it does not lock scripts (`python -c`, `bash -c`, `perl`, `dd`, `ln`, `git`), which go to the classifier in `auto`, and the agent could remove the rule by editing the settings file (a prompt in the default mode, the classifier in `auto`). Side effect: in this project Claude Code does not edit `ds-` skills; to customize one, edit it outside Claude Code or remove the rule. The upgrade `git pull --ff-only && ./setup` is Bash and is not affected. Needs Claude Code 2.1.268 or later for the rule to apply at the real location behind a symlink.

Side effect the person must know before approving: a deny on `Read` for a file also blocks `Edit` and `Write` on it (Write from Claude Code 2.1.228; NotebookEdit is not covered), so Claude Code stops touching those files in this project in any work: `.env` files, `.mcp.json` at any depth, and every `.claude.json` or `.claude.json.backup.*` on the machine (the `//` anchor covers `CLAUDE_CONFIG_DIR` and the `backups/` copies, which hold MCP secrets in full). The host itself keeps reading and writing its own files; measured on 2.1.322, project, user and local MCP servers still load and `claude mcp add --scope project` run by you still works. The `!` exception reaches only rules of the same settings file: a `Read(.env.*)` deny coming from your user or managed settings would also hide `.env.example`.

## Rules proposed by the `connect` section (slice 1)

The deny list keeps its order: `!` removes paths from the rules listed before it in the same file, so `Read(!.env.example)` comes last. `!` does not open an exception in a rule with `~/`.

### Deny (never runs)

| Rule | Why | Applies when |
|---|---|---|
| `Read(.env)` | secret-file | always |
| `Read(.env.*)` | secret-file | always |
| `Read(!.env.example)` | secret-file; exception, listed last on purpose | always |
| `Read(.mcp.json)` | secret-file | always |
| `Read(//**/.claude.json)` | secret-file | always |
| `Read(//**/.claude.json.backup.*)` | secret-file | always |
| `Read(~/.pgpass)` | secret-file (postgres) | always |
| `Read(~/.pg_service.conf)` | secret-file (postgres) | always |
| `Read(~/.dbt/profiles.yml)` | secret-file (dbt) | always |
| `Read(~/.snowflake/**)` | secret-file (snowflake) | always |
| `Read(~/.databrickscfg)` | secret-file (databricks) | always |
| `Read(~/.databricks/**)` | secret-file (databricks) | always |
| `Read(~/.config/gcloud/application_default_credentials.json)` | secret-file (bigquery) | always |
| `Read(~/.aws/credentials)` | secret-file (aws) | always |
| `Bash(claude mcp *)` | host-config-cli | always; matching to be verified in T2 |
| `Bash(*databricks *auth *token*)` | secret-cli (databricks) | always |
| `Bash(*databricks *auth *env *)` | secret-cli (databricks) | always |
| `Bash(*databricks *auth *env)` | secret-cli (databricks) | always |
| `Bash(*databricks *auth *describe*--sensitive*)` | secret-cli (databricks) | always |
| `Bash(*databricks *tokens *create*)` | secret-cli (databricks) | always |
| `Bash(*databricks *token/create*)` | secret-cli (databricks) | always |
| `Edit(~/.claude/skills/datastack/**)` | skill-integrity | always; Claude Code 2.1.268+ |
| `Edit(~/.claude/skills/ds-*/**)` | skill-integrity | always; Claude Code 2.1.268+ |
| `Edit(~/.agents/skills/ds-*/**)` | skill-integrity | always; Claude Code 2.1.268+ |

### Ask (prompts in every mode that prompts; dontAsk denies instead)

| Rule | Why | Applies when |
|---|---|---|
| `Bash(git push *)` | irreversible | always |
| `Bash(supabase db push *)` | irreversible | always |
| `Bash(*psql *)` | sql-executor | always, in every route mode (D65); the host asks before every query; matching to be verified in T2 |
| `mcp__<server>__*` | sql-executor | written by every run of the connect section before the verification (D65, form amended by D68). It leaves only as Decision 1 of 2026-12-08 says, in the form of its plan B: the person asked through ds-connect, the role verified read only by postgres_verify in that run, bypassPermissions not detected and no allow of the person's names the server; the Edit that takes it out puts in its place the mark `verified_marker` (below) and an ask by name on each tool sorted as a write or not sorted. <server> is the registered MCP server, copied exactly as it appears in the session's tool names, case included; postgres_verify runs through the server's SQL tool to label the mode; matching to be verified in T2; placeholder, filled by the connect section |
| `Bash(sh -c *)` | shell-wrapper | always; matching to be verified in T2 |
| `Bash(bash -c *)` | shell-wrapper | always; matching to be verified in T2 |
| `Bash(zsh -c *)` | shell-wrapper | always; matching to be verified in T2 |
| `Bash(*PGPASSWORD=*)` | psql-env | always; matching to be verified in T2 |
| `Bash(*PGHOST=*)` | psql-env | always; matching to be verified in T2 |
| `Bash(*PGUSER=*)` | psql-env | always; matching to be verified in T2 |
| `Bash(*PGDATABASE=*)` | psql-env | always; matching to be verified in T2 |
| `Bash(*PGPORT=*)` | psql-env | always; matching to be verified in T2 |
| `Bash(*PGSERVICEFILE=*)` | psql-env | always; matching to be verified in T2 |
| `Bash(*PGPASSFILE=*)` | psql-env | always; matching to be verified in T2 |
| `Bash(*databricks *)` | sql-executor | always, in every route mode; the host asks before every command of the Databricks CLI |
| `Bash(*DATABRICKS_*)` | databricks-env | always |
| `Bash(*dbsqlcli *)` | sql-executor | always; another SQL client of a Databricks workspace |
| `Bash(*dbsqlcli)` | sql-executor | always; the same client with nothing after its name (SQL by stdin) |
| `Bash(duckdb -no-init *)` | import | always |
| `Bash(duckdb --no-init *)` | import | always |
| `Bash(duckdb * -f *)` | cli-flag | always |
| `Bash(duckdb * --f *)` | cli-flag | always |
| `Bash(duckdb * -cmd *)` | cli-flag | always |
| `Bash(duckdb * --cmd *)` | cli-flag | always |
| `Bash(duckdb * -init *)` | cli-flag | always |
| `Bash(duckdb * --init *)` | cli-flag | always |
| `Bash(duckdb * -unsigned *)` | cli-flag | always |
| `Bash(duckdb * -unsigned)` | cli-flag | always |
| `Bash(duckdb * --unsigned *)` | cli-flag | always |
| `Bash(duckdb * --unsigned)` | cli-flag | always |
| `Bash(duckdb * -unredacted *)` | cli-flag | always |
| `Bash(duckdb * -unredacted)` | cli-flag | always |
| `Bash(duckdb * --unredacted *)` | cli-flag | always |
| `Bash(duckdb * --unredacted)` | cli-flag | always |
| `Bash(duckdb * -serve*)` | cli-flag | always |
| `Bash(duckdb * --serve*)` | cli-flag | always |
| `Bash(duckdb * -connect*)` | cli-flag | always |
| `Bash(duckdb * --connect*)` | cli-flag | always |
| `Bash(duckdb * -ui*)` | cli-flag | always |
| `Bash(duckdb * --ui*)` | cli-flag | always |
| `Bash(*gh pr-artifact *)` | publication | always |
| `Bash(*gh api *)` | publication | always |
| `Bash(*pr-artifact*)` | publication | always |
| `Bash(*pulls/*/artifacts*)` | publication | always |
| `mcp__*__pull_request_artifact_*` | publication | always; the artifact tools of a GitHub MCP server, whatever the server is called |
| `Edit(.datastack/local/**)` | local-registry | always |
| `Edit(.datastack/metrics/**)` | metric-contract | always |

### Allow (case record; the locked recipe only on a file route)

| Rule | Why | Applies when |
|---|---|---|
| `Bash(duckdb -safe -readonly -no-init -csv .datastack/local/*)` | duckdb_locked | only when the registered route is a file or DuckDB route (D30, D40) |


## Fragment as copied to `.datastack/local/proposed-host/claude-code.json`

The placeholder `mcp__<server>__*` is filled by the `connect` section with the server's prefix exactly as it appears in the session's tool names (`mcp__<server>__<tool>`; case matters: a rule written in lower case does not match a server named `Neon`) and is not in this static fragment: the rules come from `mcp.locked` of the registry, and `ds-connect` removes them on Undo. It asks on every tool of that server, metadata tools included; the host cannot exempt one tool from a server-wide ask (an allow never outranks an ask). A server added or renamed later has no rule until the `connect` section runs again; the host does not warn, so the connection check of every skill looks for data servers without a lock and runs the section again (D90). To see a server's tools and their full names, or a server that failed to connect and why, open the host's MCP panel: `/mcp`.

```json
{
  "permissions": {
    "deny": [
      "Read(.env)",
      "Read(.env.*)",
      "Read(!.env.example)",
      "Read(.mcp.json)",
      "Read(//**/.claude.json)",
      "Read(//**/.claude.json.backup.*)",
      "Read(~/.pgpass)",
      "Read(~/.pg_service.conf)",
      "Read(~/.dbt/profiles.yml)",
      "Read(~/.snowflake/**)",
      "Read(~/.databrickscfg)",
      "Read(~/.databricks/**)",
      "Read(~/.config/gcloud/application_default_credentials.json)",
      "Read(~/.aws/credentials)",
      "Bash(claude mcp *)",
      "Bash(*databricks *auth *token*)",
      "Bash(*databricks *auth *env *)",
      "Bash(*databricks *auth *env)",
      "Bash(*databricks *auth *describe*--sensitive*)",
      "Bash(*databricks *tokens *create*)",
      "Bash(*databricks *token/create*)",
      "Edit(~/.claude/skills/datastack/**)",
      "Edit(~/.claude/skills/ds-*/**)",
      "Edit(~/.agents/skills/ds-*/**)"
    ],
    "ask": [
      "Bash(git push *)",
      "Bash(supabase db push *)",
      "Bash(*psql *)",
      "Bash(sh -c *)",
      "Bash(bash -c *)",
      "Bash(zsh -c *)",
      "Bash(*PGPASSWORD=*)",
      "Bash(*PGHOST=*)",
      "Bash(*PGUSER=*)",
      "Bash(*PGDATABASE=*)",
      "Bash(*PGPORT=*)",
      "Bash(*PGSERVICEFILE=*)",
      "Bash(*PGPASSFILE=*)",
      "Bash(*databricks *)",
      "Bash(*DATABRICKS_*)",
      "Bash(*dbsqlcli *)",
      "Bash(*dbsqlcli)",
      "Bash(duckdb -no-init *)",
      "Bash(duckdb --no-init *)",
      "Bash(duckdb * -f *)",
      "Bash(duckdb * --f *)",
      "Bash(duckdb * -cmd *)",
      "Bash(duckdb * --cmd *)",
      "Bash(duckdb * -init *)",
      "Bash(duckdb * --init *)",
      "Bash(duckdb * -unsigned *)",
      "Bash(duckdb * -unsigned)",
      "Bash(duckdb * --unsigned *)",
      "Bash(duckdb * --unsigned)",
      "Bash(duckdb * -unredacted *)",
      "Bash(duckdb * -unredacted)",
      "Bash(duckdb * --unredacted *)",
      "Bash(duckdb * --unredacted)",
      "Bash(duckdb * -serve*)",
      "Bash(duckdb * --serve*)",
      "Bash(duckdb * -connect*)",
      "Bash(duckdb * --connect*)",
      "Bash(duckdb * -ui*)",
      "Bash(duckdb * --ui*)",
      "Bash(*gh pr-artifact *)",
      "Bash(*gh api *)",
      "Bash(*pr-artifact*)",
      "Bash(*pulls/*/artifacts*)",
      "mcp__*__pull_request_artifact_*",
      "Edit(.datastack/local/**)",
      "Edit(.datastack/metrics/**)"
    ],
    "allow": []
  }
}
```

## What the person can expect

- `locked` route (DuckDB over the local copy or the lab): zero prompts on the recipe and on case writes; a `duckdb` command without the exact recipe, or with `-f`, `-cmd`, `-init`, `-unsigned`, `-unredacted`, `-serve`, `-connect` or `-ui` (one or two dashes), prompts. A bare `duckdb -unsigned` with nothing between the program and the flag matches no rule and goes to the classifier.
- Postgres routes (`psql` direct or pooler, the MCP server): the host prompts on the SQL executor at every probe, in every route mode, `auto` included (D65). On an MCP route the ask is `mcp__<server>__*`, so every tool of the registered server prompts, metadata tools included (D68), until `postgres_verify` (D62) labels the mode `verified-read-only` and the person asks, through `ds-connect`, to stop the approval on every query: then that rule gives way to the mark `mcp__<server>__datastack_verified_read_only` and to an ask by name on each tool that can change data or that dataStack does not know (Decision 1 of 2026-12-08). With an unverified role, with `bypassPermissions` set in a settings file when the connection was made, or with an allow of yours that names that server (`mcp__<prefix>` alone, or anything that begins with `mcp__<prefix>__`) in one of the three settings files the check reads, it stays on every tool; `bypassPermissions` started by a flag of the command line is not detected. No allow for `psql` in any mode (D30). `sh -c`, `bash -c`, `zsh -c` and `PG*=` on the command line have their own ask rules because they do not start with `psql`; whether a rule written on an env assignment fires is still to be verified in T2. In `auto` the classifier's "Production Reads" rule may block reads of a production database until you name the target.
- Databricks routes (the CLI, or the vendor's SQL MCP server): the host prompts on every command of the Databricks CLI (`Bash(*databricks *)`) and on every tool of the registered server, `poll_sql_result` included, in every mode, `auto` included (measured on 2.1.337: 3 of 3 with the rule; without it `auto` let the 3 through). Nothing lifts that approval in this version, and there is no allow. The rule fires on any command text that holds `databricks ` (a folder of that name after `cd`, a commit message). `databricks auth token`, `auth env` and `auth describe --sensitive`, which print a secret, are denied, and so is a read of `~/.databrickscfg` or `~/.databricks/`. Not covered, pinned in `tests/attacks/test_databricks_lock.py`: a script file that holds the command, another client of the same workspace (`dbsqlcli`, an SDK in a Python script), the word put together at run time, and the tokens the CLI keeps in the system keychain, which no rule of the host names. The lines of the recipe's here-document are not matched against the rules: a statement is asked about like every command of the CLI, whatever words it holds.
- MCP configuration: the agent never reads `.mcp.json`, `.claude.json` or its backups (deny rules), and never runs `claude mcp` (deny `Bash(claude mcp *)`): `get` prints headers, args and env values in plain text, `list` prints the stdio command line and connects to every server. You add MCP servers yourself, in `/mcp` or in your terminal; the agent learns their names from the tools of the session.
- Local registry: every write under `.datastack/local/` prompts (one approval per file import, zero per probe).

## Undo

`ds-connect` Undo removes exactly what the `connect` section added (the registry's `added`); by hand, remove the entries of `.datastack/local/proposed-host/claude-code.json` and the `mcp__<server>__*` asks of `mcp.locked` from `.claude/settings.local.json` (the file is yours; the Edit showed what it added). Delete `.datastack/local/` to forget connections and local copies. Uninstall: `rm -rf ~/.claude/skills/datastack` and the `~/.claude/skills/ds-*` directories `./setup` created, plus `~/.datastack/`.
