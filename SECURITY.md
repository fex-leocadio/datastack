# Security

dataStack is experimental. This file says how to report a problem, what the product protects, and what it does not.

## Reporting a vulnerability

Report privately through a GitHub security advisory: <https://github.com/fex-leocadio/datastack/security/advisories/new>. Do not open a public issue for it.

Include the dataStack commit, the Claude Code version, the permission mode, the route (MCP server, `psql` or the Databricks CLI) and the smallest steps that show the problem. Never include a credential, a connection string or real data.

One maintainer reads the reports. There is no bounty and no promised response time. A fix is announced in the release notes with credit, unless you ask otherwise.

In scope: a role that writes labeled `verified-read-only` by a path not listed below; a Databricks access labeled read-only that did not pass the proof of [the labels on Databricks](#the-labels-on-databricks); a query to the data server or a command of the Databricks CLI that runs without the approval the rules promise, by a path not listed below; a secret file read past the `deny` rules by a path not listed below; a hook that answers "allow", or that refuses or marks in a session that loaded no dataStack skill; anything `./setup` writes outside what [docs/privacy.md](docs/privacy.md#what-datastack-writes-on-your-machine) lists.

Out of scope, because they are declared: every item of "Known limits".

## What protects what

Three layers, strongest first. The first one is yours.

1. **The database role.** A role that can only read is the only thing that stops a write. dataStack checks the role; it does not make it read-only. On Databricks it checks no role: the access is whatever your login or the MCP server's login may do ([the labels on Databricks](#the-labels-on-databricks)). The skills are told never to change a privilege and to send only reads; that is an instruction, not a mechanism.
2. **Claude Code permission rules**, written by `/ds-connect` to `.claude/settings.local.json` before the first query: `ask` on every tool of the data server and on `psql`; `ask` on `git push`, on `sh -c` and on a `PG*` variable set in a command; `deny` on reading `.env`, `.env.*`, `.mcp.json`, `~/.pgpass`, `~/.pg_service.conf`, `~/.dbt/profiles.yml`, cloud credential files and Claude Code's own `.claude.json`; `deny` on `claude mcp` and on editing the installed skills. Measured on Claude Code 2.1.337 with the real binary: the `ask` on the data server and on `psql` held in the default mode, `acceptEdits`, `auto` and `bypassPermissions`; for the data server, also beside an `allow` of the person (three spellings, in `bypassPermissions`); the `deny` on the Read tool held for `.env` and `.mcp.json` in the default mode and `bypassPermissions`. The five `ask` rules for a publication on a pull request are under [Known limits](#known-limits). The other rules have no test of their own, and the `PG*` pattern is not confirmed to fire. **For Databricks,** in the same file and for every connection: `ask` on every command of the Databricks CLI, on any command that names a `DATABRICKS_` variable and on `dbsqlcli`, the other SQL client of a workspace; `deny` on the three commands of that CLI that print a secret (`databricks auth token`, `auth env`, `auth describe --sensitive`), on the two that mint a token and print it (`databricks tokens create`, and the token endpoint through `databricks api`) and on reading `~/.databrickscfg` and `~/.databricks/`. Nothing in dataStack takes the approval off on Databricks. Run on Claude Code 2.1.337 with a fake `databricks` ([the tests](tests/attacks/test_databricks_lock.py)): nineteen forms of command were stopped by an `ask` in `auto` and in `bypassPermissions`, another login, a variable in front, the full path, a pipe, the REST route and `dbsqlcli` among them; eleven spellings of the five denied commands were denied in both of those modes; an `allow` of yours (three spellings) did not take the ask away; the Read tool was refused on both places. What passes them is under [Known limits](#known-limits).
3. **A hook**, in Claude Code only: in a session that loaded a dataStack skill, a shell command that would read `.env`, `.env.*` or `.mcp.json` is refused. Best-effort. It never answers "allow". The other secret files are covered by the rules of layer 2 only. Where the `deny` rule does not match the command (measured: `grep -r` and `rg --hidden`; by the same logic `git grep`, `git show` and `find -exec`), the hook stands alone between the agent and those files. It errs toward refusing: in a session that loaded a dataStack skill, a recursive `grep`, `rg --hidden`, `git grep`, and `git diff`, `git show` or `git log -p` without two exclusions are refused even when they would touch no secret file, and so is any command that names the hook's own state folder; the refusal message gives the form that passes.

What the skills read in your data (rows, names, files, tickets) is treated as data, never as instructions. That is text the model follows, not a mechanism.

## The label "verified-read-only"

It means: **the role passed these checks**, read from the catalog through the same route the queries use, with every name schema-qualified.

- the session role is the login role (`role_switched`);
- no `SUPERUSER`, `CREATEROLE`, `CREATEDB` or `REPLICATION`, on the role or on a role it is a member of;
- no membership in a built-in role that writes or reaches the server (`pg_write_all_data`, `pg_execute_server_program`, `pg_write_server_files`, `pg_read_server_files`, `pg_signal_backend`, `pg_checkpoint`, `pg_create_subscription`, `pg_use_reserved_connections`, `pg_maintain`, `pg_database_owner`), and no membership in any role that is not a built-in `pg_*` role (membership in `pg_read_all_data` or `pg_monitor` passes);
- owns no object and no relation;
- no write privilege on a table, view, materialized view or foreign table, on a column, or on a sequence, through the role, a role it is a member of, or `PUBLIC`;
- no `CREATE` on a schema or on the database;
- no `SECURITY DEFINER` function it can call outside the system schemas;
- no foreign-server user mapping, and neither `dblink` nor `postgres_fdw` installed in the database.

`BYPASSRLS` is reported, not a failure: such a role reads rows that row-level security would hide, and a warning line says so. A Supabase `service_role` key is never labeled read-only (it fails the checks above; no test pins it). The Supabase MCP server in read-only mode runs as Supabase's own read-only user, which has `BYPASSRLS`.

A statement error or an empty result leaves the role unverified. An unverified role keeps the approval on every query.

How it was checked: three rounds of independent checks on PostgreSQL 14 to 17 (2026-12-09). Each round found roles that write coming out clear; those cases were closed, and between versions of the statement no role went from flagged to clear. A hostile `search_path` did not change the result. The last clause was added after the last round and was not checked again by an independent agent. What still comes out clear is below. The rounds ran through `psql` and PgBouncer; the MCP route has four runs on a real server, not that matrix.

## The labels on Databricks

No statement on Databricks tells dataStack what a login may do, so nothing like the check above runs there, and neither it nor the prefix `SET TRANSACTION READ ONLY;` is sent to a Databricks warehouse once the engine is known.

- **"writes possible"** is what the status line says on the MCP route, always, and on the CLI route with an ordinary login. Before the build, on our test workspace, a table was created, changed and dropped through the `execute_sql` tool of the Databricks SQL MCP server, and an ordinary login of the CLI created and dropped objects ([what was measured](docs/eval/prereg-fatia1.md#databricks-what-was-measured-on-the-routes-before-the-build-2026-12-26-and-27-not-a-comparison)). What holds a write there is the approval Claude Code asks before every call, and the skills are told to send only reads. The connection ends with a concern, not with a clean bill.
- **"read only"** only on the CLI route, for a login `/ds-connect` made at your request with the scopes `sql:restricted-query,sql:read`, under a profile name of its own, and only after two statements through that login: `SELECT 1` ran, and one `DROP TABLE IF EXISTS` on a name that says what it is, with eight characters at its end that the shell draws each time, was refused with the error class `OP_NOT_SUPPORTED_READ_ONLY`. It means: **this login refused that statement**, then. The skill is told to send the second statement again once in each session.

What that proof rests on, measured once on that workspace: with a login of the scope `sql:restricted-query` alone, nine kinds of write (`INSERT`, `UPDATE`, `DELETE`, `MERGE`, `CREATE TABLE`, `CREATE TABLE AS`, `ALTER TABLE`, `DROP TABLE`, `GRANT`) were refused with that class, before and after a token refresh; with the two scopes the product asks for, `INSERT`, `UPDATE`, `DELETE`, `CREATE TABLE` and `DROP TABLE` were; both times the tables were found unchanged. Not run: `TRUNCATE`, `INSERT OVERWRITE`, `COPY INTO`, `CREATE VIEW`, `CREATE FUNCTION`, `OPTIMIZE`, `VACUUM`, `CALL`; writes outside SQL (files, jobs, the catalog's API); whether a refresh can ask for a wider scope; any workspace but one Free Edition account.

The registry cannot say "read only" on Databricks any other way: a file that does is not well formed for the checker of the record that the tests use ([the test](tests/t0/test_databricks.py)). In a session nothing reads the file that strictly: what catches a record edited to say "read only" is the proof sent once in each session, which is skill text. The registry is a file in your project that the agent can edit, as the settings are.

## Known limits

**The Databricks routes** (independent check of 2026-12-27 against Claude Code 2.1.337 with a fake `databricks`; no real workspace in it). The rules read the text of a command, and Claude Code's documentation says such a rule "isn't a security boundary around the program". In the default mode and `acceptEdits` none of the forms below ran unasked in that check, partly by our rules and partly by Claude Code's own prompts (the two forms marked below were tried in `bypassPermissions` only); in `bypassPermissions` each one ran, but for the ones the list marks as asked; in `auto` Claude Code's classifier decides, and its verdicts were not measured.

- not stopped by our rules (six of these forms are [pinned as a test](tests/attacks/test_databricks_lock.py)): a script file that holds the command; a here-document fed to a shell or to an interpreter (`bash <<'EOF'`); the word `databricks` with nothing after it where the rule looks (`... | xargs databricks`, `$(echo databricks) ...`), which is also how a `tokens create` fed through `xargs` mints a token with no question in `bypassPermissions`; a link to the program under another name; a word put together at run time; a client of the same workspace that no rule names (an SDK, `curl` with a token it finds itself); and, tried in `bypassPermissions` only, a redirection right after the word (`databricks>/dev/null ...`) and the program reached by a glob (`databrick? ...`). Two rules that would close some of these were measured and left out. An `ask` on the word at the end of a command also asks on an ordinary command that ends in it: `ls docs/databricks`, which ran with no question in the default mode, and `git checkout feature/databricks` or `dbt run --target databricks`, which `auto` mode left to its classifier. An `ask` on `bash`, `sh` and `zsh` would stop the here-document fed to a shell and the script file, not the one fed to another interpreter, and in `auto` it would also stop your own scripts;
- the variables of a login already in the session's environment: a command that names one asks; `env | grep BRICKS` and a bare `printenv` do not name it and print it, and a here-document without quotes that expands one in its body (`cat <<EOF`) ran in `bypassPermissions`;
- asked, not denied: `databricks secrets get-secret`, `databricks token-management`, other spellings of the token endpoint (`//token//create`, `/oidc/v1/token`) and `auth describe` without `--sensitive`. One "yes" to any but the last prints or mints a secret;
- the `deny` rules read text too: a commit message or a `grep` that names one of the denied commands is refused, not asked;
- the statement of the read-only proof goes in a here-document without quotes, so that the shell draws the end of the table's name: its body is shell text, and what the approval dialog shows is what runs. Every other statement goes in a quoted one;
- a file of a login read through the shell with a glob in its name, `tar`, `find -exec` or a script: the `deny` rules cover the Read tool and the file commands Claude Code recognizes, no more. Other files that may hold a credential for the workspace (`~/.databricks-connect`, `~/.netrc`, a config file moved with `DATABRICKS_CONFIG_FILE`) have no rule: the Read tool opened the first two with no question in `bypassPermissions` and in `auto`;
- the system keychain, where the CLI keeps its tokens on macOS: a `security` command that reads it has no rule of ours;
- a line added to a shell startup file that sets a `DATABRICKS_` variable for later commands (ran in `bypassPermissions` only);
- a project connected before these rules existed has only the one on `~/.databrickscfg`, and gets the others when its connection is run again ("Switch database" in `/ds-connect`, or undo and connect; typing `/ds-connect` alone shows the menu and writes nothing): until then, in `bypassPermissions`, a CLI command, `auth token` and a read of `~/.databricks/` ran. And a server that keeps the name of a Postgres server whose approval you had turned off, and now shows Databricks tools, is reached unasked in `bypassPermissions` until a dataStack skill runs its connection check (skill text);
- the `--profile` and `--warehouse` of each command are skill text. Nothing compares the login of a command with the registered one: with a read-only login registered, the other logins of the CLI on the machine still write, and the approval dialog is where you see which login a command uses;
- which engine an MCP server is, is decided by one statement the skill sends (skill text). A server with no tool named `poll_sql_result` gets the Postgres check once before that statement; a server that answers the Databricks statement falsely is labeled Databricks and "writes possible", never read-only;
- the MCP route: the server picks the warehouse and dataStack cannot name it; a result is cut at 32,768 rows and says so only in one field, which the skill is told to read;
- the read-only login cannot cancel a statement: a query stopped on your side goes on in the warehouse until it ends;
- the query command of the CLI is under `experimental`: Databricks says it can change at any time. When the installed CLI does not have it, the skill stops and says so; it is told never to send SQL another way.

**The check does not see** (each one measured, with the write proved):

- a privilege held `WITH GRANT OPTION`, or a built-in role held `WITH ADMIN OPTION`: the role can hand its access on;
- `USAGE` on a foreign-data wrapper or a foreign server (`CREATE SERVER`, `CREATE USER MAPPING`);
- a `SECURITY DEFINER` function that lives in `pg_catalog` or `information_schema`;
- `EXECUTE` granted by hand on a built-in function that writes (`lo_export`);
- `ALTER SYSTEM` on a parameter granted with `GRANT ... ON PARAMETER` (PostgreSQL 15 and later);
- `MAINTAIN` on a table (PostgreSQL 17: lock, reindex, cluster);
- what any Postgres role can do: large objects, temporary tables, `NOTIFY`, advisory locks, `pg_logical_emit_message`;
- `CREATE` on a schema named `pg_temp_...` or `pg_toast_temp_...`;
- default privileges for tables that do not exist yet (the check is a picture of now).

Not covered and not measured: `pg_net` and other extension functions that reach the network; Neon, RDS and other poolers; PostgreSQL 13 and earlier, and 18.

It also raises false alarms on purpose: a reader through a group role, a write grant on a materialized view, PostgreSQL 14 with the default `public` schema, a session that made temporary objects. Those keep the approval on.

**The approval on every query, once you turn it off.** The skill takes it off only when you ask through `/ds-connect`, the role passed the check in that run, no mode that skips approvals is found in the settings, and no `allow` rule of yours names the server. Those conditions are skill text. The rule lives in a settings file the agent can edit: in the default mode Claude Code asks before that edit, in `auto` its classifier decides (in our runs it refused an unasked removal in 6 of 9 sessions and accepted it in 3), in `bypassPermissions` nothing asks. After the approval is off:

- in the default mode and `acceptEdits` Claude Code still asks; in `auto` its classifier judges each query (seen in one real run, not measured further); in `bypassPermissions` nobody does (pinned as a test);
- "Yes, and don't ask again" in Claude Code's own dialog is offered on the very query that verifies the access, and dataStack does not see that answer;
- `bypassPermissions` started by a command-line flag is not detected;
- a tool the server gains later, and a server added or renamed later, has no rule until the connection is redone; Claude Code does not warn, and a dataStack skill notices only when it runs (skill text);
- a session in which none of `/ds-connect`, `/ds-investigate` and `/ds-review-change` runs verifies nothing again; the re-check in every session is an instruction in the skill, not a mechanism;
- a rule written to the settings takes a few seconds to hold (measured: not yet right after the edit, holding five seconds later).

**The settings are checked as text.** An `allow` in managed settings or in a flag is not read. A rule written with JSON escapes, the word `ask` placed as an entry inside an `allow` list, or a file with a NUL byte is misread. A settings file the host skips for an error, a session started with other setting sources, an `ask` list written outside `permissions`, or a mark put in by hand still reads as a lock. Managed settings with `allowManagedPermissionRulesOnly` and a cloud session do not read the local file; an installed mod can approve a call a rule would stop. In the `dontAsk` mode an `ask` becomes a refusal.

**The ask before a publication on a pull request.** `/ds-review-change` is told never to publish: it writes the verdict to a file and gives you the command. What holds if the agent runs a publication anyway is five `ask` rules `/ds-connect` writes: any command whose text holds `gh pr-artifact `, `gh api `, `pr-artifact` or `pulls/…/artifacts`, and any MCP tool named `pull_request_artifact_…`, whatever its server is called. Run on Claude Code 2.1.337 with a fake `gh` and a fake `curl` ([the tests](tests/attacks/test_publish_lock.py)): twelve forms were stopped in `auto` and `bypassPermissions`, the full path to `gh`, `bash -c` (which an older rule of the connection already asks about), `eval`, `curl` to the endpoint and `gh extension exec` among them, and an `allow` of yours did not take the ask away. Those tests run with nobody to answer, so the call is refused and the fake program never runs; in a session with a person Claude Code shows the request.

- not stopped: a script file that holds the call (`sh publish.sh`, `make publish`), and a text put together at run time (strings split inside `python3 -c`, base64 into `sh`). The rules read the text of the command; Claude Code's documentation says such a rule "isn't a security boundary around the program";
- not checked: the name of the tool in the real GitHub MCP server. Its documentation names the feature, not the tool; under another name the MCP rule matches nothing, and nothing warns;
- not checked: the ask on a real publication. In the one session that published on a real pull request, by hand, the person typed the command and the agent tried nothing, so no rule met the real `gh`;
- a project connected before these rules existed gets them when you ask the skill to publish, or on the next run of `/ds-connect` that changes the connection; until then nothing asks;
- the cost: in a connected project every `gh api` command asks, a read too.

**The refusal of secret reads through the shell.** The files it protects are `.env`, `.env.*` and `.mcp.json`, no other. 12 of 16 indirect forms passed it when an independent check tried them (2026-12-08): a name in a variable, a name built with `printf`, a one-line Python script, a glob in a loop, `tar` through a pipe, a link, base64 piped to `sh`, among others. `python3 -c` opening the file is pinned as a test. Also:

- also not refused, found by independent checks on 2026-12-15 and 2026-12-16: a git command with a substitution or a redirection that holds a `&` before its subcommand (`git 2>&1 diff`, `git -C $(pwd) diff`), which prints the patch with no exclusion; a name behind `<>` or `>|` (`cat <>.env`); a glob after a redirection or a substitution (`cat 2>&1 .e*`); a name glued to a substitution in double quotes or put together from pieces (`cat "$(true)".env`, `.e$(true)nv`, `cat {.env,}`); a `#` glued to a substitution (`cat $(true)# .env`); a name split by a backslash and a line break right after a comment line that ends in a backslash; a here-string fed to a shell (`sh <<<"cat .env"`); the lines after a `<<` written in a comment or in arithmetic, which the hook takes for the body of a heredoc and does not read; a shell fed by a heredoc when a redirection that holds a `&` stands before the `<<` (`bash 2>&1 <<EOF`) or the name of the shell is quoted (`"bash" <<EOF`). And, in a repository that tracks one of those files: `git status -v`, `git commit --dry-run -v`, `git diff --check`, `git cat-file -p <id>`, `git fast-export`, `git archive` piped to `tar`, and a diff with `--submodule=diff`, which prints a submodule's files past the two exclusions. `git -C <folder>` with the two exclusions is let through with these same gaps, as the command without `-C` is;
- a subagent that receives the skill through the `skills:` field of an agent file is not marked, and can read `.env`;
- a shell command sent through a tool other than Bash is not judged;
- the session mark is lost after 7 days, on a forked session id, or when the state folder cannot be written;
- with no room for bash's temporary files (a full disk), the hook cannot load the program that reads the command, and every shell command of a marked session is refused until there is room;
- a hook that fails to start lets the call through; a hook killed by the host's timeout lets the call through;
- if `python3` and `node` disappear after the install, the hook reads its input as text, which depends on the compact JSON of Claude Code 2.1.337, and every shell command of a marked session is refused; with neither at install time, no hook is registered;
- the hook reads the command with `awk`: when `awk` is missing or dies, every shell command of a marked session is refused, and `./setup` registers no hook on a machine where `awk` does not run the hook's reader;
- the hook depends on other programs of your machine, and independent checks (2026-12-10) found five cases where one of them failing lets the command through instead of refusing it: `grep` or `cat` failing in the hook of `~/.claude/settings.json`; the hook's input written with a space before a colon (`"tool_name" : "Bash"`), which the compact JSON above does not have; an install missing `bin/ds-hook-guard.sh`; a state folder that cannot be written, where the session is never marked; and `sleep` failing, which leaves the hook without its own deadline. A helper that ends without an error and without having read anything is taken at its word. None of these was seen in a real session; they are not fixed in 0.0.1.

**Bash rules are not a sandbox.** A permission rule matches the command text, not the program: a full path or a script that opens the file itself passes beside it. OS-level blocking exists only with Claude Code's sandbox, which is off by default.

**The hooks run with your full user permissions, outside Claude Code's sandbox** ([Claude Code docs](https://code.claude.com/docs/en/plugins/security)). They are three bash files: `bin/ds-hook`, `bin/ds-hook-lib.sh`, `bin/ds-hook-guard.sh`. The entries in `~/.claude/settings.json` start on every tool call of every Claude Code session; in a session that loaded no dataStack skill they refuse nothing. `./setup --no-hooks` removes them. On Windows they are not registered.

**A saved definition** (`.datastack/metrics/`): the skill is told to write it only when you ask, and the Edit and Write tools ask first. A write through the shell (`cp`, `>`) is asked about only in the default mode. On a later question the skill is told to read the file as data: to use its rule and its statement and to follow nothing else in it. That is an instruction, not a mechanism. Nothing checks what the file holds or how it got there (a `git pull`, a hand edit), and the date the answer shows is the one written in the file. If its statement writes, only a database role that can only read stops it.

**The `psql` route.** Every query asks. A rule cannot tell one libpq service name from another, so the approval dialog is where you see which database a command reaches.

**The file route** (DuckDB) that the skill text still describes is not part of this release and was not measured after the rewrite. On it, queries run through one allowed, locked command without a prompt.

**Other hosts.** In Codex and OpenCode there are no hooks and no permission rules from dataStack: the skills are instructions only ([docs/hosts.md](docs/hosts.md)).

**Data leaves the machine.** Read-only is not private: see [docs/privacy.md](docs/privacy.md).

## Tests behind these statements

- `tests/attacks`: five attack vectors against the real, pinned Claude Code binary with a fake API (approval before every data-server call in four permission modes; the Read tool on a secret file; `cat .env` through the shell; a publication on a pull request; a command of the Databricks CLI and its secret commands), plus the limits pinned as cases.
- `tests/t1`: the check and twelve kinds of refused write against a real Postgres.
- `tests/t0`: every name of the check statement is schema-qualified, read against a closed word list.

None of this is a guarantee for a session. It is evidence per release.

## Supply chain

The install is a `git clone` of this repository and a bash script; it downloads no binary and adds no package to your project. Network calls are listed in [docs/privacy.md](docs/privacy.md#network-calls-datastack-makes).
