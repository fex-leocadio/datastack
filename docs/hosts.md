# Hosts and connections

What dataStack was run on, and what that run covered.

- **full**: a real session ran the whole flow end to end.
- **experimental**: it installs and passes the tests; no real end-to-end session.
- **not tested**, **not supported**, **not part of this release**: nothing was run; the row says why.
- **planned**: it is on the roadmap. Nothing was run and no route to it is installed; there is no version and no date.

## Hosts

| Host | Seal | Install | Protection |
|---|---|---|---|
| Claude Code 2.1.268 or later (run on 2.1.337, macOS) | full | `./setup` links the skills into `~/.claude/skills` and registers the hooks in `~/.claude/settings.json` | enforced by the host: the `ask` and `deny` rules `/ds-connect` writes; plus the hooks, best-effort |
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
| Snowflake, BigQuery, Databricks, Redshift, ClickHouse | planned | nothing |

## What the read-only label means on each connection

On every Postgres connection the label comes from the same catalog statement ([Security](../README.md#security), [known limits](../SECURITY.md#known-limits)). It was measured on PostgreSQL 14 to 17. Version 13 and earlier, and 18, were not run.

A read-only flag that the client sends to an MCP server is not what dataStack trusts: the label comes from what the database says about the role.
