# Troubleshooting

Indexed by stop code and by the anchor a stop of the connection names.

In this release every stop code comes from the connection: `/ds-connect`, or the connection check that `/ds-investigate` runs before its first query. That check runs the connection when the project is not connected yet, when a data server has no rule, or when the access no longer passes the read-only check. `/ds-investigate` has no stop code of its own: it ends with the answer and says there what it could not check. A command the hook refuses is not a stop; see [Hook refusals](#hook-refusals).

Run `./setup --status` in the install directory first: one line per local check (version, skill links in both directories, the update check, the hooks, the DuckDB CLI against the minimum version, `psql` and the other programs on PATH), each `ok`, `warn` or `fail`, with the fix where there is one. A `warn` on `duckdb` or `docker` is expected when you only use Postgres. It never connects to a database and prints no secret. Several lines show paths under your home directory (the version line, the update check, the hooks, any `fail` or `warn` line): replace them before you paste the output in a public report.

The guides this page names are files in the install directory: `skills/ds-connect/references/stacks/postgres-managed.md` (the Postgres guide) and `skills/ds-connect/references/stacks/files-duckdb.md` (local files, a route that is [not part of this release](hosts.md#connections)).

Words this page uses. The **registry** is the connection record, `.datastack/local/connections.md` in your project. The **fragment** is the fixed list of rules the connection adds to `.claude/settings.local.json` (the rule for your data server, `mcp__<server>__*`, is added beside it); the **batch** is the set of local writes that puts it there. `postgres_verify` is the read-only check of [SECURITY.md](../SECURITY.md#the-label-verified-read-only): one catalog statement that says whether the role can write.

## Stop codes

A run of the connection ends with one of these, or with `DONE`. A `NEEDS_*` or a `BLOCKED` names one of the `ds-connect-*` sections below, or the section of the stop code itself.

### NEEDS_CONTEXT

The connection lacks something only you can give or fix: no route to the data, a program that is missing, a settings file it must not read, a permission mode in which it cannot write its rules. Without a question tool the skill asks in text and stops with this code. What was kept: nothing, unless the section the message names says otherwise. Fix: do what that section says, then run the skill again.

### NEEDS_EVIDENCE

A query the connection needed came back with nothing it can use: no row, an error, or you refused it. The one stop the connection lists with this code is its verification ([ds-connect-smoke-failed](#ds-connect-smoke-failed)). What was kept: the registry, unverified. Fix: that section.

### NEEDS_APPROVAL

Something with an effect waits for your click. On the Postgres routes of this release no stop of the connection carries this code. The skill text keeps it for the file route, which is not part of this release (the download of DuckDB's `excel` extension, [ds-connect-excel-extension](#ds-connect-excel-extension)), and as an instruction: stop with this code rather than send a statement that is not a single read or that is above the cost limit. That is an instruction to the agent; what enforces it is in [SECURITY.md](../SECURITY.md). What was kept: what the section the message names lists. Fix: click the approve option that carries the current id (`Approve (411a)`: 4 hex characters), once, or decline. A timeout, "Chat about this", Esc or an old id never approves; a changed proposal gets a new id and a new question. Without a question tool in an interactive session, reply with exactly the current id; headless runs and subagents stop here without writing.

This is not Claude Code's own permission prompt, which has no stop code. That prompt appears before a query, before the registry is written, before a saved definition is written and, outside `auto` mode, before `.claude/settings.local.json` is written (in `auto` Claude Code's classifier decides that write).

### BLOCKED

The connection cannot go on, and no answer in the session changes that. The one stop the connection lists with this code is a registry written in a format this version does not know ([ds-connect-registry-unknown-schema](#ds-connect-registry-unknown-schema)). What was kept: everything written so far. Fix: that section.

### DONE_WITH_CONCERNS

The connection finished and a concern stands, and the last lines name each one: the role failed the read-only check ([ds-connect-unverified-role](#ds-connect-unverified-role)), or Claude Code is set to skip approval prompts, or its permission settings could not be read ([ds-connect-bypass-detected](#ds-connect-bypass-detected)). Read the status line before you ask anything of the data.

## `connect` messages

A stop of the `connect` section names one of the anchors below, or the section of its stop code above. It installs its local rules without a question of its own: they only restrict the agent, and `/ds-connect` lists and undoes them (Claude Code may still ask before the settings file is written). It writes only what it records in the registry's `added` (written at the end, also when it stops at the verification; a crash, a refused write of the registry, or a stop between the settings edit and the verification loses it, and then the list of what was added is the fragment itself, `.datastack/local/proposed-host/claude-code.json`, plus the `mcp__<server>__*` entry in the `ask` list, which that file does not hold), never anything in the database, and it runs no query before the rules are written and confirmed.

### ds-connect-registry-unknown-schema

`BLOCKED`. `.datastack/local/connections.md` carries a `schema` with a major this version does not know (`datastack.connections/<n>`, n other than 1). Kept: the file, untouched. Fix: upgrade dataStack (`git pull --ff-only && ./setup` in the install directory) or move the file away and run the skill again.

### ds-connect-no-route

`NEEDS_CONTEXT`. Detection found no MCP server, no stack CLI, no variable name in `.env.example` and no data file, and you have not named a route yet; or your data is in a stack this version does not connect to (this release connects to Postgres). Kept: nothing written. Fix: answer the question (which tool, which variable name, which file); the stack guides list what each route needs.

### ds-connect-no-data-yet

`NEEDS_CONTEXT`. You said there is no database or data file yet. Kept: nothing written. Fix: create the connection first (for Postgres, the read-only role in the Postgres guide; the guide estimates 2 to 4 minutes of admin work, not measured), then run the skill again.

### ds-connect-tool-missing

`NEEDS_CONTEXT`. The route you chose needs a program that is not on PATH (`psql`, `duckdb`), or the DuckDB CLI is below the minimum version or is the PyPI wrapper. Kept: nothing written. Fix: the message shows the exact install line for your OS (the stack guide has the alternatives); run it in your terminal, then run the skill again. macOS and `psql`: `brew install libpq`, then `export PATH="$(brew --prefix libpq)/bin:$PATH"` in the same terminal and `echo 'export PATH="$(brew --prefix libpq)/bin:$PATH"' >> ~/.zshrc` for the next ones (not `~/.zprofile` + `exec zsh`, which leaves `psql` out of `PATH`). With `psql` missing and an MCP server present, the `connect` section offers the MCP route instead. The same stop appears when the host blocked `"$(cat ~/.datastack/install)/setup" --status` (or `~/.datastack/install` is missing) and the route is DuckDB or a file: the skill cannot check the DuckDB version or the PyPI wrapper, so it does not retry and does not run `duckdb` itself; run `./setup --status` in your own terminal (in the install directory), fix what it reports, then run the skill again. On a `psql` route the skill goes on with the versions marked `not-verifiable`.

### ds-connect-undo-blocked

`NEEDS_CONTEXT`. You chose `Undo` in `/ds-connect` and the host refused or blocked the Edit that removes the dataStack rules from `.claude/settings.local.json` (in `auto` the classifier decides writes to `.claude/`, and removing a `deny` loosens a protection). Kept: everything; nothing was removed. Fix: the message lists the exact entries; remove them yourself, or run `ds-connect` again in the default permission mode and approve the Edit.

### ds-connect-not-repo-root

`NEEDS_CONTEXT`. The session started in a subdirectory of a git repository. On macOS and Linux the host reads `.claude/settings.local.json` at the repository root, so rules written in the starting directory would not take effect, and the `connect` section would query the database without its `ask` rules. Kept: nothing written. Fix: start Claude Code at the repository root (`cd "$(git rev-parse --show-toplevel)"`) and run the skill again. Not checked on Windows, where the host keeps the file in the starting directory; a repository root you do not own also keeps it there, and then this stop is stricter than needed.

### ds-connect-dontask

`NEEDS_CONTEXT`. The host's `defaultMode` is `dontAsk` in one of the settings files. That mode denies every write to `.claude/` (and the question tool), so the `connect` section could not install its rules. Kept: nothing written. Fix: change `defaultMode` in the settings file that sets `dontAsk` (the check reads that key in the settings files, not the mode of the running session), then run the skill again.

### ds-connect-write-refused

`NEEDS_CONTEXT`. One of the writes was refused by a rule outside the batch, blocked by the host's classifier or failed, or the confirmation that the fragment is in `.claude/settings.local.json` printed 0. Nothing of the verification step ran. Kept: everything written before the refusal, listed in the message. Fix: check the rule or the error, then run the skill again; it is idempotent. When a connected project lacks the rule that makes the host ask before a saved definition is written (someone removed it, or the project was connected by a build that did not write it yet), the write that was refused is the one that adds what is missing to `.claude/settings.local.json`; without it no dataStack skill goes on in that project, except `Undo` in `/ds-connect`, which still works. To unlock: run `/ds-connect` and accept the change to that file; when the host does not let that change through (a rule of yours refuses edits of that file, or the session runs in a mode that never asks), add the line `"Edit(.datastack/metrics/**)"` to the `ask` list of `permissions` in that file yourself, then ask again.

When the refusal came from Claude Code's auto mode ("denied by the Claude Code auto mode classifier"): that verdict varies on the same write, so the skill asks you once, in your language, whether the block is a false positive and, on your click, tries the same edit once more. If you said "Not now", or the second try was refused too, leave auto mode (Shift+Tab until the mode line no longer says auto), run the skill again and approve Claude Code's own prompt for `.claude/settings.local.json`.

### ds-connect-smoke-failed

`NEEDS_EVIDENCE`. The verification query through the registered route returned no row or an error (connection refused, wrong service name, authentication), or you refused the query. Kept: the registry with `mode.label: unverified`, `mode.verified_at` and `smoke.ok` empty (it does not count as registered, so the next skill runs the connection again) and `added` filled, so `/ds-connect` can still undo the rules. Fix: the message shows the error without secrets; fix the service entry or the server, then run the skill again (on a pooler that drops `PGOPTIONS`, the skill switches by itself to the form of the command that works through a pooler).

### ds-connect-unverified-role

`DONE_WITH_CONCERNS`, not a stop. `postgres_verify` did not clear the role: it failed at least one check (the session runs as a role other than the one that logged in; superuser, createrole, createdb or replication on the role or a role it belongs to; a membership; an owned object; a write grant; `CREATE`; a callable `SECURITY DEFINER` function; a user mapping; a remote extension). A failed check can be a false alarm, on purpose ([known limits](../SECURITY.md#known-limits)). The failing checks and the definer names are in the registry, and the status line says "writes possible". `bypass_rls` alone is not a failure: it is a warning that the role reads every row, including rows protected by RLS. Kept: the registry with `mode.label: unverified`. What it means: the database does not hold the agent's writes. The rules that make Claude Code ask before every query stay, and `/ds-connect` does not offer to turn that approval off for this role. Fix: if you want the database itself to refuse writes (the first layer in [SECURITY.md](../SECURITY.md#what-protects-what)), have the admin create the read-only role from the Postgres guide ("Creating a read-only role") and run the skill again. The skill is told never to alter the application's privileges to make a role pass; that is an instruction, not a mechanism.

### ds-connect-no-service

`NEEDS_CONTEXT`. You chose the `psql` route but there is no libpq service to register yet. Kept: nothing written. Fix: write `~/.pg_service.conf` and `~/.pgpass` from the templates in the Postgres guide (`chmod 600 ~/.pgpass`; the password never passes through the agent), then run the skill again with the service name.

### ds-connect-managed-rules-only

`NEEDS_CONTEXT`. Your organization's managed settings set `allowManagedPermissionRulesOnly: true`, so the host ignores every permission rule in `.claude/settings.local.json`: the fragment the `connect` section would write could not take effect and the status line would promise prompts that do not happen. Kept: nothing written. Fix: ask the administrator to lift the flag, then run the skill again. As the skill is written, this stop stays while the flag is set, also when the administrator adds the same rules to the managed settings.

### ds-connect-settings-has-secret

`NEEDS_CONTEXT`. Before reading `.claude/settings.local.json` (the `connect` section, or Undo and "not data" in `ds-connect`), the skill counted lines that look like a secret (a URL with a password, `PGPASSWORD=`, `"password":`, a secret, a token, an API key or any name ending in `_KEY`, a Bearer header, a JWT, an `sk-`/`ghp_`/`sbp_`/`sb_secret_` key) and found at least one; it did not read the file, and nothing was removed. The message shows only the numbers of those lines, never their content. A variable reference (`--password=$VAR`), a command substitution and a search for the word do not count. Not covered by the count: a secret whose value starts with `$` (a literal, a bcrypt hash, an ANSI-C string `$'...'`), a value whose first character is an escaped quote, JSON inside a shell argument (`curl -d '{\"token\":\"abc\"}'`), a value that starts with `*`, `,`, `}` or `)`, a quoted value that starts with a space or with a second quote, a name or sign written as a JSON escape (`PGPASSWORD\u003dx`), a file in UTF-7, a client flag such as `mysql -p<password>`, Basic auth and other vendors' key shapes; check those yourself before letting the agent read the file. The same stop appears when the count prints `non-text` above 0: the file holds a NUL, 0xFE or 0xFF byte, which no UTF-8 text does (a file saved as UTF-16, for example, or one that starts with a UTF-16 byte-order mark, hides its secrets from the count; save it as UTF-8) and when the count printed no `secrets` line although the file exists: the skill could not check the file, so it did not read it (failed closed); look at the file yourself. Kept: nothing written. Fix: remove those lines yourself (an old "don't ask again" rule may carry a connection string), then run the skill again.

### ds-connect-format-ambiguous

`NEEDS_CONTEXT`. On a file route, the `format` probe could not decide a separator or a date order from the data alone. Kept: the rules, the local copy and the registry, unverified (it does not count as registered yet). Fix: answer the exact question in the message; the answer is recorded in the `format` field of the connection registry.

### ds-connect-excel-extension

`NEEDS_APPROVAL`. An `.xlsx` import needs the DuckDB `excel` extension, downloaded once from DuckDB's extension repository by `INSTALL excel` inside the import command; it is the only download of the run and asks for its own approval. Kept: the rules, the copied fragment and the registry, unverified; nothing imported. Fix: click `Approve (<id>)` on the download, or convert the sheet to CSV and run the skill again.

### ds-connect-bypass-detected

Warning, not a stop: the run ends `DONE_WITH_CONCERNS`. The host's `defaultMode` is `bypassPermissions` in the user or managed settings, or the settings files cannot be read (a mode started by a flag of the command line is not seen: a declared limit). The `connect` section records the warning in the registry (`bypass-detected`, or `not-verifiable` when the files cannot be read) and says it in one line. With either warning `/ds-connect` does not offer to turn off the approval before every query. The line says that queries may run without asking; when measured, the `ask` rules on the data server and on `psql` still held in `bypassPermissions` ([SECURITY.md](../SECURITY.md#what-protects-what)), and it is with those rules off that nobody asks in that mode.

## Warnings and other messages

Lines the skills print that are not stops. The words are the English ones; the skill writes them in your language.

- **"reads every row, including rows protected by RLS".** The role, or a role it belongs to, has `BYPASSRLS`. Not a failed check: the access can still be labeled read-only, and it reads rows that row-level security would hide. The read-only user of the Supabase MCP server is one such role ([SECURITY.md](../SECURITY.md#the-label-verified-read-only)).
- **"a new tool on the server, not checked"**, in the status line. The MCP server shows a tool it did not have when you connected, so the access is not called read-only until the connection is redone through `/ds-connect` (switch database, or ask it to reconfigure). A tool dataStack knows as a read brings "read only" back; any other tool is counted as a possible write, and the line says "writes possible".
- **"`<server>` without a lock"**, in the status line. You told `/ds-connect` that this MCP server is not data, so no rule of dataStack asks before its tools run.
- **"This access no longer passes the read-only check it passed when you connected, so I am locking the connection again before any query."** The check runs once in each session and did not pass this time: a tool the registry does not list, an `allow` rule that names the server, a check that failed, another role, an error, or the check query refused (by you or by Claude Code). The skill puts the approval back on every tool, connects and verifies again in the same turn. If you had turned the approval before every query off, it does not come off by itself: ask `/ds-connect` again once the check passes.
- **"… did not let me take off the rule that asks before every query, so I keep asking."** You asked `/ds-connect` to stop asking before every query, the access passed the check, and the edit of `.claude/settings.local.json` was refused, blocked or failed (in `auto` mode Claude Code's classifier decides it; a "no" of yours counts too). Nothing changed. Fix: the message says it: try again with `/ds-connect`.
- **"I kept the approval on every query: your … settings have an allow rule for `<server>` …"** An `allow` rule of yours names the data server; without dataStack's rule it would let every query through with nobody checking. Fix: remove that rule, then ask again with `/ds-connect`.
- **A server that refuses the read-only prefix.** On a Postgres MCP server every query of `/ds-investigate` starts with `SET TRANSACTION READ ONLY;`. A server that refuses two statements in one call gets no query, and the skill says so. The skill names no way around it; the other route this version has is `psql`, experimental ([hosts](hosts.md#connections)), through "switch database" in `/ds-connect`.
- **"Here no automatic check runs on top of what I do: I check the rules of this work myself."** Printed where no hook runs. On Codex and OpenCode what the skill says it will not do is instruction only ([hosts](hosts.md)). On Claude Code it appears when the hooks are off (after `./setup --no-hooks`, on Windows, without `python3` or `node` on PATH, or without an `awk` that runs the hook's reader); the permission rules still hold there.

## Hook refusals

In Claude Code, in a session that loaded a dataStack skill, a hook refuses shell commands that would read `.env`, `.env.*` or `.mcp.json` ([what it covers and what it misses](../SECURITY.md#known-limits)). A refusal is not a stop code: the command is not run and the agent reads the reason. `./setup --no-hooks` turns the hooks off.

- **"dataStack: this command … so it was not run. List the files by name (git ls-files) and open the one you need with the file tool, or search with the two exclusions: git grep -n <pattern> -- . ':(top,exclude,glob)**/.env*' ':(top,exclude,glob)**/.mcp.json'".** The command is one of these: a recursive `grep`; an `rg` or `ag` told which files to read (hidden or ignored ones, a glob, a type); a `find -exec` or an `xargs` with a reader such as `grep` or `cat`; a `git grep` without those two exclusions; git given an alias or a quoted setting on the command line; a command that holds a control character; a command that hands one of the files to something that reads it (`cat .env`, `< .mcp.json`, `grep x .env`); or one that names one of them after a substitution (`$(…)`, backquotes, `<(…)`) or a closing parenthesis, as the first command inside a substitution, or after the `&` of a redirection such as `2>&1`, whatever it does with it (`ls $(pwd)/.env`, `x=$(ls .env)`: write the path without the substitution, and the redirection at the end). The message gives the form that passes. It leans to refusing: a search that would not have touched those files is refused too.
- **"dataStack: this command prints what the files of a commit hold without the two exclusions … so it was not run. Put the two exclusions after -- and it runs: git diff -- ':(top,exclude,glob)**/.env*' ':(top,exclude,glob)**/.mcp.json' …".** A `git show`, a `git diff`, a `git log -p` (or another member of the log family that prints the patch) or a `git format-patch` without the two exclusions, in any repository, one that holds no such file included. The command in the message runs as it is; the same two exclusions work for `git show`, `git log -p` and `git format-patch`, after a `cd` and with `git -C <folder>`, and the message ends with the form for a stash (`git stash show -p` takes no exclusions).
- **"… is too long to be checked".** The command is above the size the hook reads: the time to read a command grows faster than its size, so past a limit it is refused unread. The message names the limit.
- **"could not check in time what this command reads, so it is refused. Send it again."** The hook stopped at its own deadline before it finished reading the command. The message says what to do: send it again.
- **"could not check what this command reads (no JSON reader: python3 or node), so it is refused."** The hook reads its input with `python3` or `node` and found neither: every shell command of that session is refused until one of them is on PATH or the hooks are turned off. Two sibling messages refuse the same way: "(the hook's input is not the JSON the host documents)", when the host sent the hook something it could not read, and "(awk, the program that reads it, is missing or stopped with an error)", when `awk` is not on PATH, died while reading the command, or could not be given its program because the disk has no room for bash's temporary files. `./setup` registers no hook on a machine where `awk` does not run, so this one means `awk` went away after the install (rerun `./setup`) or the disk is full (free some space).
- **"could not check what this command reads (the check stopped before it could answer, status N), so it is refused. Send it again. …"** The hook's own work ended before it answered: killed (a status above 128) or stopped by an error (status 1). Nothing was read, so the shell command is refused; other tools are not. Each time leaves a line in `~/.datastack/hooks/errors`. Once is an accident: send the command again. If every shell command of the session gets it, something the hook needs is broken on the machine, and `./setup --no-hooks` turns the hooks off.
- **"this command names the folder where the checks of dataStack keep their state, so it was not run."** The command names `~/.datastack/hooks`.

## Install

- `/ds-investigate` is unknown right after the first install: run `/reload-skills` once. In the one install measured on Claude Code 2.1.337 the skills were listed in the same session without it ([CHANGELOG](../CHANGELOG.md)). The first connection happens inside `/ds-investigate` when the project is not connected yet; `/ds-connect` connects too, and it is where you see the rules, switch databases or undo.
- `./setup` prints `off   hooks: no JSON reader on PATH (python3 or node)` or `off   hooks: no working awk on PATH`: the hook needs both, so none was registered, and the skills say their checks are instructions on this machine. Put the missing program on PATH and rerun `./setup`.
- `./setup --status` reports `fail` on a skill link: rerun `./setup`; on Windows (Git Bash, MSYS2) the install copies files, registers no hooks, and must be rerun after every `git pull`.
- `./setup --status` reports `fail` on `duckdb` (the PyPI wrapper, which breaks `-safe`): it only matters for the file route, which is not part of this release. To clear it, install the official CLI (`curl https://install.duckdb.org | bash` or `brew install duckdb`).
