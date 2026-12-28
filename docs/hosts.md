# Hosts and connections

What dataStack was run on, and what that run covered.

- **full**: a real session ran the whole flow end to end.
- **experimental**: it installs and passes the tests; no real end-to-end session.
- **not tested**, **not supported**, **not part of this release**: nothing was run; the row says why.
- **planned**: it is on the roadmap. Nothing was run and no route to it is installed; there is no version and no date.

## Hosts

| Host | Seal | Install | Protection |
|---|---|---|---|
| Claude Code 2.1.268 or later (run on 2.1.337, macOS; one session by hand on 2.1.354) | full | `./setup` links the skills into `~/.claude/skills` and registers the hooks in `~/.claude/settings.json` | enforced by the host: the `ask` and `deny` rules `/ds-connect` writes; plus the hooks, best-effort |
| OpenAI Codex CLI | experimental | `./setup` places links to a rendering without hooks in `~/.agents/skills`. No Codex session was run: that the skills load there is unverified. `/datastack` is not installed there | advisory: the skill text says what not to do; nothing blocks |
| OpenCode | experimental | the same links; no OpenCode session was run | advisory: nothing blocks |
| claude.ai, the Claude API | not supported | none | none: no hooks, no project settings |

The rules `/ds-connect` writes are Claude Code settings: Codex and OpenCode do not read them. Use a read-only database role there and treat the skills as instructions only.

Windows (Git Bash, MSYS2): `./setup` copies files instead of linking them and registers no hooks; run it again after every `git pull`. No real session was run on Windows or Linux.

## Connections

| Connection | Seal | What was run |
|---|---|---|
| Supabase (Postgres), through the Supabase MCP server in read-only mode | full | first connection, the read-only check, questions answered, the per-query approval turned off through the menu: real sessions on Claude Code 2.1.337. All typed by our test robot in `auto` mode, on one fictional project. Queries run as Supabase's own read-only user, which bypasses row-level security. A question answered with the approval off: one run. The server has no write tool in read-only mode, so the `ask` by name on write tools was never exercised there |
| Postgres through `psql` | experimental | the read-only check and the refused writes run against Postgres 16 and PgBouncer in the local tests, and independent checks ran the check on 14 to 17; no end-to-end session after the rewrite. Every query asks, and that cannot be turned off. This is the route for a role of your own |
| Neon, RDS, other Postgres hosts and poolers | not tested | nothing |
| Local files through DuckDB | not part of this release | the skill text still describes this route; it was not measured after the rewrite |
| Databricks, through the Databricks SQL MCP server | full | first connection, business questions answered, a definition saved and used in a new session, a change to a query reviewed, and the switch from a Postgres connection: real sessions on Claude Code 2.1.337, typed by our test robot in `auto` mode, on one Databricks Free Edition workspace that holds a copy of our fictional database, one serverless warehouse ([the result](eval/prereg-fatia1.md#databricks-the-first-sessions-result-2026-12-27)). The server's SQL tool writes, so the status line says "writes possible"; every call asks, and that cannot be turned off. The server picks the warehouse. The address that worked is the AI gateway one ([troubleshooting](troubleshooting.md#ds-connect-databricks-cli)) |
| Databricks, through the Databricks CLI | full | the same kinds of session on that workspace, with Databricks CLI v1.33.0, one login and two logins ([the result](eval/prereg-fatia1.md#databricks-the-first-sessions-result-2026-12-27)). Every query goes through `databricks experimental aitools tools query`, a command Databricks marks experimental: it can change or leave the CLI, and then the skill stops and says so. Every command asks, and that cannot be turned off. An ordinary login writes ("writes possible"); the optional login that only reads is in the same result |
| Databricks on a company account, with several warehouses, a warehouse that is not serverless, on Azure or GCP | not tested | nothing |
| Snowflake, BigQuery, Redshift, ClickHouse | planned | nothing |

## Reviewing a change

What `/ds-review-change` was run on. Same seals as above.

| What is reviewed | Seal | What was run |
|---|---|---|
| A change to a plain SQL query file in a git repository, read through an MCP server on Postgres | full | real sessions on Claude Code 2.1.337, typed by our test robot in `auto` mode, on one fictional project, through a test data server over a local PostgreSQL 16 and not the vendor's: four changes to four query files, three sessions each ([the result](eval/prereg-fatia1.md#review-of-a-change-result-2026-12-21)) |
| A dbt model (`ref()`, `source()`) | not tested | nothing: the skill text says how it resolves the two, and no session ran on a dbt project |
| Publishing the verdict on a pull request | full | one session, by hand and not a measurement: the maintainer, on Claude Code 2.1.354, in a private test repository with one open pull request, connected, asked for the review and for the verdict on the pull request, ran the command the skill gave and the verdict was created as an artifact of that pull request ([what it was](eval/prereg-fatia1.md#one-manual-session-that-published-a-verdict-2026-12-22-not-a-measurement)). It needs the GitHub CLI, its extension `gh-pr-artifact` and the pull request artifacts preview turned on for the account. In the sessions of our test robot no publication was made. What else ran: the rules that make Claude Code ask first, against the pinned binary with a fake `gh` ([the tests](../tests/attacks/test_publish_lock.py)), one rehearsal of three real sessions in `auto` mode with a fake `gh` ([Security](../README.md#security), [known limits](../SECURITY.md#known-limits)), and four sessions that went as far as the command, with the real `gh`, the extension and a real pull request ([result](eval/prereg-fatia1.md#the-publish-command-after-three-fixes-result-2026-12-22)) |

## What the read-only label means on each connection

On every Postgres connection the label comes from the same catalog statement ([Security](../README.md#security), [known limits](../SECURITY.md#known-limits)). It was measured on PostgreSQL 14 to 17. Version 13 and earlier, and 18, were not run.

A read-only flag that the client sends to an MCP server is not what dataStack trusts: the label comes from what the database says about the role.

On Databricks no statement says what a login may do, so nothing is checked: the label is "writes possible" on the MCP server and on an ordinary login of the CLI. It is "read only" only for a CLI login made with the scopes `sql:restricted-query,sql:read` that ran `SELECT 1` and refused one `DROP TABLE IF EXISTS` on a name no table has, with the error class `OP_NOT_SUPPORTED_READ_ONLY` ([what that means](../SECURITY.md#the-labels-on-databricks)).
