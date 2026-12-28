# Privacy

## Telemetry

None. dataStack has no analytics, no usage ping and no server of its own. Nothing is sent to the maintainer.

The maintainer does look at what GitHub shows every repository owner in aggregate (clones, views, stars, forks, open issues) and keeps those totals in notes outside this repository. They identify nobody.

## What goes to your model provider

dataStack runs inside your coding agent, so what the agent reads goes to the model provider you already use, under your own account and its terms. With dataStack that includes:

- your question and the conversation;
- the names of schemas, tables and columns;
- the row the read-only check returns (role name, flags, counts);
- on Databricks: the names of the logins of the Databricks CLI on your machine and the address of each one's workspace (`databricks auth profiles --skip-validate`; no token), the name and id of the SQL warehouse, the version of the warehouse and its time zone, and the error text of a refused statement, which can carry the storage path of a table;
- every query and its result: aggregates, and row values when a query returns rows;
- with `/ds-review-change`: the changed file as it was at the base commit and as it is now, the diff between them, the definitions saved in `.datastack/metrics/` and what else of the project the review needs;
- the list of projects, when the data server offers one;
- the names of the tools and MCP servers of the session, and the versions of the host and of the clients it finds;
- the variable names in `.env.example`, and the names of data files in the project;
- the rule names in Claude Code's settings files, and the content of `.claude/settings.local.json` only after a count of lines that look like a secret comes back 0;
- the first 15 lines of your project's `README.md` (or `CLAUDE.md` when there is no README), used only to pick the language of the answer.

A read-only role limits what can be changed, not what can be read. If a table should not reach the model provider, do not grant the role access to it.

## What dataStack is built not to read

`.env`, `.env.*`, `.mcp.json`, `~/.pgpass`, `~/.pg_service.conf`, `~/.dbt/profiles.yml`, `~/.databrickscfg`, `~/.databricks/`, cloud credential files and Claude Code's `.claude.json`: `/ds-connect` writes `deny` rules for them, and for the three commands of the Databricks CLI that print a secret (`databricks auth token`, `auth env`, `auth describe --sensitive`). A Databricks login is known to the skills by the name of its profile, never by a token. For `.env`, `.env.*` and `.mcp.json` a hook also refuses shell commands that would read them. Neither is absolute ([SECURITY.md](../SECURITY.md#known-limits)). The skills find the connection from the names of the tools the session already has, not from a credential.

## Network calls dataStack makes

Without asking, one: the version check. At the start of `/ds-connect`, `/ds-investigate` and `/ds-review-change`, `~/.datastack/bin/ds-update-check` runs `git ls-remote` against this repository's public URL to compare the release branch with your checkout. It sends nothing about you or your project beyond what any anonymous git request carries (your IP address, to GitHub). The answer is cached (60 minutes when up to date). If it is blocked, you only lose the upgrade notice.

On a Databricks route every query is a network call to your workspace, made by the Databricks CLI or by the MCP server of your session, each one after your approval; a stopped SQL warehouse starts by itself when a query reaches it, and that is billed by Databricks as any use of the warehouse.

With your yes: `git pull` when you accept an upgrade, one more `git ls-remote` when you snooze an upgrade notice, and `git fetch` when you run `./setup --channel`.

`./setup --status` makes no network call.

## What dataStack writes on your machine

By `./setup` and by the two scripts it installs (the hook and the version check):

| Where | What |
|---|---|
| `~/.claude/skills/datastack`, `~/.claude/skills/ds-*`, `~/.agents/skills/ds-*` | the checkout and links to it. Entries of its own that no longer match the checkout are removed, a copy that carries another dataStack checkout's marker included |
| `~/.claude/settings.json` | four hook entries |
| `~/.claude/settings.json.ds-backup` | a copy of your settings file as it was before the first change. It can hold whatever your settings hold, tokens included; it keeps the file's permissions |
| `~/.datastack/` | `install` (the checkout's path); `bin/` (links to the hook and version-check scripts); `update-check.cache` and `update-check.snooze`; the flag files `first-step-shown` and `hooks-off`; `hooks/` (a mark per session that loaded a skill, removed after 7 days, and a short error log) |

By `/ds-connect`, in the project:

| Where | What | In Git? |
|---|---|---|
| `.claude/settings.local.json` | the `ask` and `deny` rules. It also removes `allow` rules of yours that name `psql`, and Undo does not put those back | a personal settings file: check that your Git ignores it; dataStack adds no ignore rule for it |
| `.datastack/.gitignore` | keeps `.datastack/local/` out of Git | yes |
| `.git/info/exclude` (the repository's own ignore file, never committed; in a linked worktree, the one of the main repository) | one line, `**/.datastack/local/`, added when it is not there: it keeps `.datastack/local/` out of Git also when `.datastack/.gitignore` is removed. Written with the copy of the rules below, and again by `/ds-review-change` when you ask for its verdict on a pull request. Nothing is written outside a Git repository. Undo in `/ds-connect` leaves the line: it only hides dataStack's own local folder from Git | no: Git never tracks that file |
| `.datastack/local/connections.md` | the connection record: route, server name, role name, the check's result; on the Databricks CLI, the name of the login's profile and the id of the warehouse. The skill is told to write no password, no token and no connection string there | no |
| `.datastack/local/proposed-host/claude-code.json` | a copy of the rules it proposed | no |
| `.datastack/metrics/<name>.md` | only when you ask to save a definition: the rule of one number and its query, in text; the skill is told to put no result there | yours to commit or not |
| `.datastack/local/review.md` | written by `/ds-review-change`, only when you ask for its verdict on a pull request: the verdict, numbers included. A second review replaces it; Undo in `/ds-connect` leaves it | no: `.datastack/.gitignore` and the line in `.git/info/exclude` each keep it out, and the line is checked again before each write of this file |

Outside the project, only when you ask `/ds-connect` for the read-only login of the Databricks CLI: the skill runs `databricks auth login` (Claude Code asks you first, and a browser window opens), and the CLI itself adds one profile with a name of its own to `~/.databrickscfg` and keeps that login's token where it keeps the others (on macOS, the system keychain). dataStack reads neither. The skill stops when a profile of that name already exists, so that no login of yours is replaced. Undo in `/ds-connect` does not remove the profile. By the CLI's own help (1.33.0), `databricks auth logout --profile <name>` clears that login's token and leaves the entry in `~/.databrickscfg` unless you add `--delete`; we did not run it.

The skills are told to store no query result in your project, with one exception, the verdict below. A scratch file for a calculation may go to the system's temporary folder. When you ask `/ds-review-change` for its verdict on a pull request, it writes the verdict, numbers included, to `.datastack/local/review.md` (Claude Code asks you before that write) and gives you the command that publishes it; it is told not to run that command, and a rule makes Claude Code ask you if the agent tries ([limits](../SECURITY.md#known-limits)). What you publish is on GitHub, for whoever can see the pull request. Your agent keeps its own session transcripts, as it does without dataStack.

## Removing it

1. In each project: `/ds-connect`, then "Undo". It takes dataStack's rules out of `.claude/settings.local.json` and deletes the connection record. It keeps `.datastack/metrics/`, and stops without removing anything when the settings file holds a line that looks like a secret or the host refuses the edit. In our checks one extra `ask` rule stayed behind in 2 of 13 sequences: look at the file afterwards. The file itself and the `.datastack/` folder stay; delete them if nothing else of yours is there. The line `**/.datastack/local/` in `.git/info/exclude` stays too; delete it there by hand.
2. `~/.claude/skills/datastack/setup --no-hooks` removes the hook entries from `~/.claude/settings.json`.
3. Delete `~/.claude/skills/datastack`, the `ds-*` entries in `~/.claude/skills` and `~/.agents/skills`, `~/.datastack` and `~/.claude/settings.json.ds-backup`.
