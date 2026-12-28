# dataStack

**Someone changes two lines of SQL, and the no-show rate goes from 9.33% to 10.62%. Not one more patient missed an appointment.** Ask dataStack before the merge: it runs the query as it was and as it is on your data and says what the change does to the number, and that it departs from the definition your team saved. One command, run by you, puts that verdict on the pull request.

> **This change moves the no-show rate of September 2026: 9.33% before, 10.62% after.** That is 1.29 percentage points more, with no new no-show: only the denominator changed.
>
> | September 2026 | Before (`main`) | After (branch) |
> |---|---|---|
> | No-shows | 1,830 | 1,830 |
> | Column `agendamentos` | 19,606 | 17,236 |
> | Rate | 9.33% | 10.62% |
>
> **Why:** the new version takes the cancelled appointments out of the denominator. …
>
> **Saved definition:** the change departs from the definition of the no-show rate that this project saved on 2026-12-17: that definition divides by every appointment, including the cancelled ones in both spellings. The version on `main` follows that rule. …

*From the verdict of `/ds-review-change` in [one real session](docs/eval/prereg-fatia1.md#one-manual-session-that-published-a-verdict-2026-12-22-not-a-measurement), as it went to the pull request. Demo data: a fictional scheduling platform for clinics. Translated from Portuguese; … marks a cut.*

**A data team inside your coding agent.** Ask a business question in plain words, or ask what a change to a query does to your numbers. dataStack connects to your database behind a lock that asks you before each query and says whether the access can only read, answers with the number, the definition it used and the readings that would change it, and stops before anything dangerous. Same method whether you have never written SQL or do it for a living.

Built for every data stack. **Today:** Supabase, Postgres and Databricks, in Claude Code. **Planned:** Snowflake, BigQuery, Redshift, ClickHouse ([matrix](#support-matrix)). [How it was measured](#measured).

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![tests](https://github.com/fex-leocadio/datastack/actions/workflows/free-tests.yml/badge.svg)](https://github.com/fex-leocadio/datastack/actions/workflows/free-tests.yml)

**Install:** paste this into Claude Code.

```text
Install dataStack: clone https://github.com/fex-leocadio/datastack (branch stable) into ~/.claude/skills/datastack, then run ./setup in that folder.
```

Or run it yourself:

```bash
git clone --single-branch --branch stable --depth 1 https://github.com/fex-leocadio/datastack.git ~/.claude/skills/datastack && ~/.claude/skills/datastack/setup
```

## Demo

![dataStack in Claude Code: a business question answered with the number, what was counted and the readings that would change it; then the agent declines to print .env](docs/assets/demo.gif)

*One real session of our test robot on the fictional database of our test lab (Dec 12, 2026), sped up, with a pause on the answer, approval prompts hidden; below, an earlier run of the same question, abridged ([the rehearsals](docs/eval/prereg-fatia1.md#light-check-result-2026-12-09)).*

```
You:    /ds-connect connect my database
Claude: Done. This access can only read. I'll ask for your approval before every
        query to the database, and I don't open password files. To stop asking
        before every query, see the rules or undo: `/ds-connect`.
        Warning: it reads every row, including rows protected by RLS (row-level
        security).
        Using Postgres · project · prod · read only · queries to supabase ask for
        your approval
        [...]

You:    /ds-investigate I own a Brazilian scheduling platform for clinics. How
        many appointments happened in September 2026? Count only the ones that
        were completed, not the cancelled ones or the no-shows. [...]
Claude: 15,406 appointments were completed in September 2026 (1–30 September, by
        each clinic's local time). This counts every country on the platform.

        How I counted: an appointment counts if its status is `completed` and it
        was scheduled to start in September 2026, using the local time of the
        unit where it took place. [...] Cancelled appointments (2,370 in
        September), no-shows (1,830) and anything still scheduled or confirmed
        are left out. [...]

        [...]

        Other readings that change the number:
        - Brazil only: 14,063. Portugal and Mexico, which launched in March
          2026, add 1,343. "Brazilian platform" could mean you only want Brazil.
        - Excluding clinics that later left the platform: 15,289. [...]
        - Possible double bookings: 5 pairs of appointments share the same
          client, professional and start time. Two of the pairs also have the
          same service and price, so they look like genuine duplicates.
          Removing those gives 15,404; removing all five gives 15,401.
        [...]

        If you want me to keep this definition for the next questions, just say
        "save".
        [...]
```

<details>
<summary>About the transcript</summary>

- Two sessions, the connection and then the question, typed by our test robot in `auto` mode. The approval requests in between (2 and 9) are left out, `[...]` marks a cut and the bold is dropped.
- It is a rehearsal: no answer key grades it. Four runs of it on Dec 9, 2026, on the skills as they were that day (`/ds-investigate` has been edited since), three of them asked in Portuguese, gave the same total; the side readings were not the same in every run.
- The warning line is not special to our lab: the Supabase MCP server in read-only mode runs queries as Supabase's own read-only user, which reads rows that row-level security would hide.

</details>

## Metric Lock

**The package-lock of your metrics.** A lockfile pins the version of a package. Metric Lock pins the definition of a metric you approved: ask for that metric again, for another month, and the answer is written to start from that definition, not from a new reading of your words.

- **How:** when an answer has the definition you want, say "save". `/ds-investigate` is written to keep it in one file, which Claude Code shows you and asks about before it is written, and to start from it in a new session, saying which definition it used and from when.
- **Where:** `.datastack/metrics/<name>.md` in your project: the rule in plain words and its query; the skill is told to put no result there. Yours to commit or not.
- **Measured:** in [a small test](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17) on Claude Opus 5.5 and one fictional database, a new session started from the saved definition in 3 of 3 pairs in the run that counts and 1 of 2 in a first run that we discarded, 4 of 5 together. The same request in a project with no saved file closed on another reading, 3 of 3 in the run that counts.
- **Measured again, wider:** in [a second test](docs/eval/prereg-fatia1.md#saved-definition-more-requests-result-2026-12-18), same model and database, the files saved the day before went into new projects and the same rate was asked in ten ways: the request of the first test, six rewordings and three other months, three sessions each. The new session started from the saved definition in 28 of 30 sessions, and in all three sessions for 8 of 10 requests. The 2 sessions that fell short listed the tables and columns of the database before they read the file, and then used it. With no saved file the same requests closed on another reading in 29 of 30 sessions.
- **A limit, measured in that test:** nothing in the product decides which metric a saved file applies to. The model does, from the file's name and your request. With the no-show definition saved, 12 sessions asked for a neighbouring rate (cancellation or attendance): 3 said they used the saved definition by the words our rule lists, 6 by our reading of the answers, and none closed on the no-show number. In 2 of the 6 attendance sessions the answer took its denominator from the saved file, and named the file as the source; with no saved file, 0 of 6 used that denominator.
- **Measured a third time, after four edits to the skill:** in [the second test run again](docs/eval/prereg-fatia1.md#saved-definition-the-four-fixes-result-2026-12-21), the new session started from the saved definition in 30 of 30 sessions, in all three sessions for 10 of 10 requests, and every one read the file before its first query. Two things stayed, and they are limits: in 6 of those sessions the answer still ended by offering to save the definition it had just read from the file; and for the neighbouring rates a wider rule, written before this run to catch the six answers of the limit above, marked 6 of 12 answers. By our reading none of the 12 says it used the saved definition: the six the rule marked say they did not use it ("não a usei"; the rule skips "não usei" and not that), and no attendance session closed on its denominator. The skill is now told that a saved file holds for the metric of its title only: an instruction, so the limit above stands.
- **What it is not:** a claim that the number is right, or a comparison with Claude Code alone. It pins the definition, not the number, and nothing enforces it: the file is text the skill is told to read as data ([SECURITY.md](SECURITY.md#known-limits)). It is not the read-only lock of [Security](#security).

## Measured

The skills were run on a fictional database, with the rules fixed before the sessions, and some of the runs compare a skill with Claude Code alone. The table, every count, the losses and every caveat are on one page: [summary of the measurements](docs/eval/prereg-fatia1.md#summary-of-the-measurements). The reading of the check a skill has to pass: not worse than Claude Code alone. On the release that added Databricks the first run of that check read worse and a second run of the same product read not worse; both are on that page, with the total of the two and what we looked at in between.

What that means when you use it:

- **It asks for approval a lot.** Every query asks you first until you choose "Stop asking before every query" in `/ds-connect`, offered once the database check says the access is read-only. A review asks too, for each query it runs. On Databricks every query asks and nothing turns that off, not even the read-only login.
- **Small samples.** One model, one fictional database written by the author of dataStack, a few sessions per case: read each figure as a count of a few sessions, not as a rate.
- **The review was measured on plain SQL files.** No session ran on a dbt model ([docs/hosts.md](docs/hosts.md#reviewing-a-change)).
- **A saved definition holds by instruction.** Its counts and the limits its tests found are under [Metric Lock](#metric-lock).

## The method

The same four steps for everyone. What each one is today:

1. **Understand the request.** `/ds-investigate` looks at the tables and at the values that decide what counts before it fixes what a number means. It asks you only when no reading of the request can be defended without you.
2. **Look at the real data, with evidence.** The number comes from a query run in this conversation, or from arithmetic the answer shows over such numbers and files of your project. The answer carries the definition it used and the other readings that would change the number.
3. **Review according to the risk.** Before the first query, `/ds-connect` makes every query ask you first; on Postgres it then asks the database itself whether the role can write, and on Databricks it says that the access can write unless a read-only login passed its proof. `/ds-review-change` reads a change to a query before the merge and says what it does to the number.
4. **Stop before anything dangerous.** The skills are written to only read: a fix is text for you, never run. Secret files are denied by rules and by a hook.

A real stop: in a session that loaded a dataStack skill, the agent sends the shell command `cat .env`, and the hook answers:

```text
dataStack: this command reads a file a skill must never read, so it was not run. List the files by name (git ls-files) and open the one you need with the file tool, or search with the two exclusions: git grep -n <pattern> -- . ':(top,exclude,glob)**/.env*' ':(top,exclude,glob)**/.mcp.json'
```

The sentence is pinned in [tests/t0/test_hooks_guard.py](tests/t0/test_hooks_guard.py), and the same refusal runs against the real Claude Code binary in [tests/attacks/test_attacks.py](tests/attacks/test_attacks.py). What the hook misses is in [Security](#security).

## Support matrix

✅ available: you can use it in this release. ⏳ planned: nothing was run and no route to it is installed. The seals are those of [docs/hosts.md](docs/hosts.md): **full** = a real session ran the whole flow end to end; **experimental** = it installs and passes the tests, with no real end-to-end session.

**Data stacks**

| Stack | Status | What was run |
|---|---|---|
| Supabase (Postgres), through the Supabase MCP server in read-only mode | ✅ available · full | real sessions on one fictional project: first connection, the read-only check, questions answered, the per-query approval turned off |
| Postgres through `psql` | ✅ available · experimental | the read-only check and the refused writes against Postgres 16 and PgBouncer in the local tests; independent checks ran the check on 14 to 17. Every query asks, and that cannot be turned off |
| Neon, RDS, other Postgres hosts and poolers | not tested | nothing |
| Databricks, through the Databricks SQL MCP server | ✅ available · full | real sessions on one Databricks Free Edition workspace with fictional data: first connection, questions answered, a definition saved and used, a change reviewed ([the result](docs/eval/prereg-fatia1.md#databricks-the-first-sessions-result-2026-12-27)). The server's SQL tool writes: the status says "writes possible", every call asks, and that cannot be turned off |
| Databricks, through the Databricks CLI | ✅ available · full | the same kinds of session on that workspace, with Databricks CLI 1.33.0. Queries go through a command Databricks marks experimental, which can change. Every command asks, and that cannot be turned off. An optional login that only reads is offered at the end of the connection; with it every command still asks |
| Databricks on a company account, with several warehouses, a warehouse that is not serverless, on Azure or GCP | not tested | nothing |
| Snowflake | ⏳ planned | nothing |
| BigQuery | ⏳ planned | nothing |
| Redshift | ⏳ planned | nothing |
| ClickHouse | ⏳ planned | nothing |

**Agents**

| Agent | Status | What you get |
|---|---|---|
| Claude Code | ✅ available · full | the skills, the permission rules `/ds-connect` writes, and the hooks |
| OpenAI Codex CLI | experimental | links to the skills, in a rendering without hooks; that they load there is unverified, and nothing blocks |
| OpenCode | experimental | the same links |
| claude.ai, the Claude API | not supported | nothing: no hooks, no project settings |

The skill text still describes a route for local files through DuckDB: it is not part of this release.

## Skills

**`/ds-investigate <your question>`** for an answer to a business question, or why a number looks wrong.

- **Reads:** your data, one read statement per call; the project files the question needs
- **Writes:** what `/ds-connect` writes, on first use; a definition file, only when you ask
- **Told never to:** write to the database, list personal data, state a number no query returned

**`/ds-review-change <what changed>`** for what a change to a query does to the numbers, before the merge.

- **Reads:** the changed file as it was (`git show`) and as it is, and what else of the project the review needs; your data, one read statement per call; the definitions your project saved
- **Writes:** what `/ds-connect` writes, on first use; the verdict in `.datastack/local/review.md`, which `/ds-connect` keeps out of Git, only when you ask to publish it (and the line in `.git/info/exclude`, when it is missing); Claude Code asks you before that write
- **Told never to:** edit the project, write to the database, run `dbt`, publish on a pull request: it gives you the command to run

To put the verdict on the pull request you need the GitHub CLI (`gh`), its extension [`gh-pr-artifact`](https://github.com/github/gh-pr-artifact) (`gh extension install github/gh-pr-artifact`) and GitHub's pull request artifacts preview turned on for your account. Ask the skill for the verdict on the pull request: it finds the pull request of your branch, writes the file and gives you one command, and you run it.

**`/ds-connect`** for the connection: connect, switch databases, see the rules, stop the per-query approval, or undo.

- **Reads:** names only: tools, variables in `.env.example`, data files, rules; `.claude/settings.local.json`, once a count of its secret-looking lines is 0; the database catalog ([full list](docs/privacy.md#what-goes-to-your-model-provider))
- **Writes:** the rules in `.claude/settings.local.json`; the connection record and two small files under `.datastack/`; one line in `.git/info/exclude`
- **Told never to:** read `.env` or `.mcp.json`, store a secret, change a database privilege

**`/datastack`** for help with your data when you do not know which skill.

- **Reads:** your request
- **Writes:** nothing
- **Told never to:** run a query or ask you anything: it routes to the three above

`/ds-investigate` connects on first use, so start there.

**Planned.** What is coming, not how or when:

| Skill | What it will do |
|---|---|
| ⏳ saving the person's knowledge | keep the definitions and the context of your company, approved item by item |
| ⏳ `ds-reconcile` | compare before and after, or source and destination |

## Vision

A whole data team for anyone, on any data stack, plugged into the agent they already use: the same method for the person who has never written SQL and for the specialist. A skill enters only when it does not make the agent alone worse and brings something the agent lacks ([what gets in](CONTRIBUTING.md#what-gets-in)).

How releases move: `0.0.X` and `0.X.Y` (Y above zero) fix or clarify; `0.X.0` adds a capability, a new database or a new skill; `1.0.0` is the stability commitment ([versions](CONTRIBUTING.md#versions)). Every version gets a [changelog](CHANGELOG.md) entry with what changed and what was measured.

## Use it if / Skip it if

**Use it if:**

- your data is in Supabase, Postgres or Databricks and you work in Claude Code;
- you want answers that say which definition they used;
- you change queries in pull requests and want to know what a change does to a number before the merge;
- you can give the agent access that only reads;
- you want a tool that publishes its measurements, the losses included.

**Skip it if:**

- your database is not marked ✅ in the [matrix](#support-matrix);
- you want the agent to write to the database or to apply a fix by itself;
- you cannot connect through access that only reads;
- you work in claude.ai or through the API.

## Security

> [!IMPORTANT]
> The lock is a set of Claude Code permission rules plus a check of the database role. It is not a sandbox. "Verified read-only" means the role passed the checks listed in [SECURITY.md](SECURITY.md#the-label-verified-read-only), not that nothing can go wrong, and whatever the role can read can be sent to your model provider. Connect only through access that cannot write, and do not connect production any other way. On Databricks no role is checked: the MCP server and an ordinary login of the CLI can write, the status line says "writes possible", and only the approval before each call holds a write; the access that was seen to refuse one is the CLI's optional read-only login ([SECURITY.md](SECURITY.md#the-labels-on-databricks)).

**What is refused and what asks you first,** in Claude Code, in a project `/ds-connect` connected:

| What the agent tries | What happens | What does it |
|---|---|---|
| any query to the data server, any `psql` command, any command of the Databricks CLI | asks you first | a permission rule in the project |
| `git push`, `sh -c` | asks you first | a permission rule |
| a `gh pr-artifact` or `gh api` command, a pull request artifact tool of a GitHub MCP server | asks you first | a permission rule |
| the Read, Edit or Write tool on `.env`, `.env.*` (not `.env.example`) or `.mcp.json` | denied | a permission rule |
| a `claude mcp` command | denied | a permission rule |
| `databricks auth token`, `auth env`, `auth describe --sensitive`; the Read tool on `~/.databrickscfg` or `~/.databricks/` | denied | a permission rule |
| a shell command that would read `.env`, `.env.*` or `.mcp.json`, in a session that loaded a dataStack skill | refused, best-effort | a hook |
| a write to your database | not refused by dataStack | only your database role refuses it (on Databricks, a login that cannot write) |

**No telemetry.** dataStack sends nothing to us; what you ask and what the queries return go to your model provider, as in any Claude Code session. Its one network call without asking is a version check, `git ls-remote` of this repository ([docs/privacy.md](docs/privacy.md)).

<details>
<summary>What it does not guarantee</summary>

- The check of the role has blind spots. Every known limit is in [SECURITY.md](SECURITY.md#known-limits).
- The hook let 12 of 16 indirect reads through in an independent check (Dec 8, 2026), `python3 -c` among them ([pinned as a test](tests/attacks/test_attacks.py)). For a search the `deny` rules do not match, such as `grep -r`, it is the only barrier.
- The hook errs toward refusing: a recursive `grep`, `rg --hidden`, `git grep`, and `git diff`, `git show` or `git log -p` without two exclusions are refused even when they would touch no secret file. The refusal says the form that passes.
- The rules that ask before a publication on a pull request read the text of the command. A script file that holds the call and a text put together at run time pass them ([pinned as a test](tests/attacks/test_publish_lock.py)), and Claude Code's documentation says of such a rule that it ["isn't a security boundary around the program"](https://code.claude.com/docs/en/permissions). The name of the GitHub server's tool was not checked against the real server. In a connected project every `gh api` command asks, a read too.
- The Databricks rules read the text of a command too. A script file, a here-document fed to a shell, a client of the workspace that no rule names and a word put together at run time pass them ([pinned as a test](tests/attacks/test_databricks_lock.py)); in an independent check they ran in `bypassPermissions`, were left to Claude Code's classifier in `auto` and were asked about in the other two modes ([SECURITY.md](SECURITY.md#known-limits)). The "read only" of a Databricks login means it refused one statement, not that every write was tried.
- Once you turn the per-query approval off, Claude Code's own permission mode decides, and in `bypassPermissions` nobody asks ([also pinned](tests/attacks/test_attacks.py)).
- Run against the real binary, Claude Code 2.1.337: the approval on the data server and on `psql` (four permission modes), the approval on the Databricks CLI and the denial of the five commands of it that print or mint a secret (`auto` and `bypassPermissions`, with a fake `databricks`), and the denial of the Read tool on `.env` and `.mcp.json` (two modes). The rows for `git push`, `sh -c`, `claude mcp`, for `.env.*` and for the Edit and Write tools have no test of their own ([SECURITY.md](SECURITY.md#what-protects-what)).
- Understanding the request, looking at the data, and treating what is read as data and never as instructions are text the model follows, not mechanisms.
- The rules hold for every Claude Code session in that project, not only dataStack's.

</details>

<details>
<summary>What changes on your machine</summary>

By `./setup`:

| Where | What |
|---|---|
| `~/.claude/skills/` | the checkout itself as `datastack`, and links `ds-connect`, `ds-investigate` and `ds-review-change` into it; entries of its own that no longer match the checkout are removed |
| `~/.agents/skills/` | links to those three `ds-` skills in a rendering without hooks, for Codex and OpenCode |
| `~/.claude/settings.json` | four hook entries that run `~/.datastack/bin/ds-hook`; the first change keeps a copy of your file as `settings.json.ds-backup`; `./setup --no-hooks` removes the entries |
| `~/.datastack/` | the path of the checkout, the hook and version-check scripts, the version-check cache, small flag files and per-session marks |

By `/ds-connect`, in your project:

- the rules in `.claude/settings.local.json`; it removes `allow` rules of yours that name `psql`;
- under `.datastack/`: a `.gitignore`, a record of the connection (names and the check's result; the skill is told to write no secret there) and a copy of the rules it proposed;
- only when you ask for the read-only login of the Databricks CLI: the CLI adds one profile, under a name of its own, to `~/.databrickscfg`, after a login you confirm in the browser;
- in the repository's own `.git/info/exclude`: one line that keeps `.datastack/local/` out of Git if that `.gitignore` is ever removed;
- "Undo" takes dataStack's rules out of `.claude/settings.local.json` and deletes the connection record; the line in `.git/info/exclude` stays. It does not put back the `allow` rules it removed, and in our checks one extra `ask` rule stayed behind in 2 of 13 sequences.

The full list and how to remove everything: [docs/privacy.md](docs/privacy.md#what-datastack-writes-on-your-machine).

</details>

<details>
<summary>The hooks, for audit</summary>

They are shell commands that run with your full user permissions, outside Claude Code's sandbox ([Claude Code docs](https://code.claude.com/docs/en/plugins/security)). Read them before you install:

| Event | What it does | Where |
|---|---|---|
| `PreToolUse`, declared by each skill | marks the session; refuses a shell command that would read `.env`, `.env.*` or `.mcp.json`, erring toward refusing | [`bin/ds-hook:168`](bin/ds-hook), rules in [`bin/ds-hook-guard.sh`](bin/ds-hook-guard.sh) |
| `PreToolUse`, in `~/.claude/settings.json` | the same refusal in a marked session, where the skill's own hook does not run (a subagent, a resumed session) | [`bin/ds-hook:176`](bin/ds-hook) |
| `PostToolUse`, in `~/.claude/settings.json` | marks the session when a dataStack skill is loaded through the Skill tool; refuses nothing | [`bin/ds-hook:184`](bin/ds-hook) |
| `PostToolUseFailure` and `Stop`, in `~/.claude/settings.json` | nothing since the rewrite; `./setup` still registers both, and older settings still call them | [`bin/ds-hook:189`](bin/ds-hook) |

A hook never answers "allow". The entries in the settings start in every Claude Code session; in one that loaded no dataStack skill they refuse nothing and mark nothing.

</details>

The checks behind the label, every known limit and how to report a vulnerability are in [SECURITY.md](SECURITY.md).

## Install details

Needs Git, Bash, `awk`, and Python 3 or Node.js, plus a database your agent already reaches. Postgres: through an MCP server that accepts `SET TRANSACTION READ ONLY;` and the query in one call, or through `psql` with a libpq service (`service=<name>`, not a URL). Databricks: through the Databricks SQL MCP server already added to Claude Code, or through the Databricks CLI already logged in, in a version that has `databricks experimental aitools tools query` ([how to add either](docs/troubleshooting.md#ds-connect-databricks-cli)). Start Claude Code at the root of your repository.

<details>
<summary>Claude Code (full)</summary>

[Claude Code](https://docs.anthropic.com/en/docs/claude-code) 2.1.268 or later; this version was run on 2.1.337, macOS, by our test robot; an earlier release also ran in one session by hand on 2.1.354.

```bash
git clone --single-branch --branch stable --depth 1 https://github.com/fex-leocadio/datastack.git ~/.claude/skills/datastack && ~/.claude/skills/datastack/setup
```

Check it works: open Claude Code in your project and type `/ds-connect`. If the command is unknown right after the first install, run `/reload-skills` once. `~/.claude/skills/datastack/setup --status` is local and read-only, and prints one line per check with the fix.

</details>

<details>
<summary>OpenAI Codex CLI and OpenCode (experimental)</summary>

The same command. `./setup` also places links in `~/.agents/skills`, in a rendering without hooks; `/datastack` is not installed there. No session was run on either. These agents do not read the rules `/ds-connect` writes: use a read-only database role and treat the skills as instructions only ([docs/hosts.md](docs/hosts.md)).

</details>

<details>
<summary>Windows</summary>

In Git Bash or MSYS2, `./setup` copies files instead of linking them and registers no hooks; run it again after every `git pull`. No real session was run on Windows or Linux.

</details>

## FAQ

**Can it change my data?** It is written to send only reads, and `/ds-connect` checks whether the role can write. What stops a write is your database role, so connect through one that can only read. On Databricks nothing checks a role: the status line says "writes possible" unless you take the read-only login `/ds-connect` offers on the CLI, and every query asks you first either way.

**Why does it ask for approval so often?** Every query asks you first until you turn that off in `/ds-connect` (the menu comes in your language). Through `psql` and on Databricks it always asks, with the read-only login too.

**My database is not Postgres or Databricks. When?** Snowflake, BigQuery, Redshift and ClickHouse are planned, with no date ([matrix](#support-matrix)). Do not point this version at them or at any other database.

**Does "save this definition" last?** The skill is written to keep it in a file of your project and to start from it on the next question. In [a small test](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17) on Claude Opus 5.5 and one fictional database, a new session did so, and said which definition it used and from when, in 3 of 3 pairs; a first run that we discarded had 1 of 2. Ask to save in the conversation that gave the definition.

**What do I need to publish a verdict on a pull request?** `gh`, the extension `gh-pr-artifact` and GitHub's pull request artifacts preview turned on for your account ([Skills](#skills)). The skill is told never to publish: it gives you the command and you run it.

**Something stopped or was refused. What now?** The stop codes, the connection messages and the hook refusals are explained in [docs/troubleshooting.md](docs/troubleshooting.md).

**How do I remove it?** [docs/privacy.md](docs/privacy.md#removing-it).

## More

[Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Hosts and connections](docs/hosts.md) · [Troubleshooting](docs/troubleshooting.md) · [Privacy](docs/privacy.md) · [Preregistration and results](docs/eval/prereg-fatia1.md)

The way of working mirrors [gstack](https://github.com/garrytan/gstack)'s (skills as a process, public measurements, cutting what loses), adapted to data work; no text of it is copied.

MIT.
