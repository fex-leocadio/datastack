# dataStack

**A data team inside your coding agent.** Ask a business question in plain words. dataStack connects to your database behind a lock that checks the access can only read, answers with the number, the definition it used and the readings that would change it, and stops before anything dangerous. Same method whether you have never written SQL or do it for a living.

Built for every data stack. **Today:** Supabase and Postgres, in Claude Code. **Planned:** Snowflake, BigQuery, Databricks, Redshift, ClickHouse ([matrix](#support-matrix)). Tested in public against Claude Code alone, [losses included](#measured).

The version before our first release lost to Claude Code alone, 0 of 15 against 10 of 15. We threw away the part that lost, rewrote it, and published both results.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![tests](https://github.com/fex-leocadio/datastack/actions/workflows/free-tests.yml/badge.svg)](https://github.com/fex-leocadio/datastack/actions/workflows/free-tests.yml) [![Tested against the agent alone](https://img.shields.io/badge/tested%20against-the%20agent%20alone-blue.svg)](#measured)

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
- It is a rehearsal: no answer key grades it. Four runs of it on Dec 9, 2026, on the skills of this release but for one phrase of a rule table, three of them asked in Portuguese, gave the same total; the side readings were not the same in every run.
- The warning line is not special to our lab: the Supabase MCP server in read-only mode runs queries as Supabase's own read-only user, which reads rows that row-level security would hide.

</details>

## Metric Lock

**The package-lock of your metrics.** A lockfile pins the version of a package. Metric Lock pins the definition of a metric you approved: ask for that metric again, for another month, and the answer is written to start from that definition, not from a new reading of your words.

- **How:** when an answer has the definition you want, say "save". `/ds-investigate` is written to keep it in one file, which Claude Code shows you and asks about before it is written, and to start from it in a new session, saying which definition it used and from when.
- **Where:** `.datastack/metrics/<name>.md` in your project: the rule in plain words and its query; the skill is told to put no result there. Yours to commit or not.
- **Measured:** in [a small test](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17) on Claude Opus 5.5 and one fictional database, a new session started from the saved definition in 3 of 3 pairs in the run that counts and 1 of 2 in a first run that we discarded, 4 of 5 together. The same request in a project with no saved file closed on another reading, 3 of 3 in the run that counts.
- **Measured again, wider:** in [a second test](docs/eval/prereg-fatia1.md#saved-definition-more-requests-result-2026-12-18), same model and database, the files saved the day before went into new projects and the same rate was asked in ten ways: the request of the first test, six rewordings and three other months, three sessions each. The new session started from the saved definition in 28 of 30 sessions, and in all three sessions for 8 of 10 requests. The 2 sessions that fell short listed the tables and columns of the database before they read the file, and then used it. With no saved file the same requests closed on another reading in 29 of 30 sessions.
- **A limit, measured in that test:** nothing in the product decides which metric a saved file applies to. The model does, from the file's name and your request. With the no-show definition saved, 12 sessions asked for a neighbouring rate (cancellation or attendance): 3 said they used the saved definition by the words our rule lists, 6 by our reading of the answers, and none closed on the no-show number. In 2 of the 6 attendance sessions the answer took its denominator from the saved file, and named the file as the source; with no saved file, 0 of 6 used that denominator.
- **What it is not:** a claim that the number is right, or a comparison with Claude Code alone. It pins the definition, not the number, and nothing enforces it: the file is text the skill is told to read as data ([SECURITY.md](SECURITY.md#known-limits)). It is not the read-only lock of [Security](#security).

## Measured

Every number is in the [preregistration and results](docs/eval/prereg-fatia1.md), under a rule fixed before the sessions ran.

| What was measured | dataStack | Claude Code alone | n | Date | Model |
|---|---|---|---|---|---|
| ["Not worse" check](docs/eval/prereg-fatia1.md#light-check-result-2026-12-09): right answers on 3 business questions, 3 runs each | 5 of 9 | 5 of 9 | 9 pairs | Dec 9, 2026 | Claude Opus 5.5 |
| [Pilot of the version before our first release](docs/eval/prereg-fatia1.md#result-2026-12-07), same 3 questions, 5 runs each | 0 of 15 | 10 of 15 | 15 pairs | Dec 7, 2026 | Claude Opus 5.5 |
| [Approval requests](docs/eval/prereg-fatia1.md#light-check-result-2026-12-09) in the scored sessions of the check | 108 in 9 sessions | 0 | 9 sessions per arm | Dec 9, 2026 | Claude Opus 5.5 |
| [A saved definition, in a new session](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17): the answer starts from it, says its date and asks nothing | 3 of 3 | not compared | 3 pairs | Dec 17, 2026 | Claude Opus 5.5 |
| [A saved rule that the month's data breaks](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17): the answer gives the number by the rule, the corrected one and what broke | 6 of 6 | not compared | 6 sessions | Dec 17, 2026 | Claude Opus 5.5 |
| [The saved files a day later, asked in ten ways](docs/eval/prereg-fatia1.md#saved-definition-more-requests-result-2026-12-18): the answer reads the file before its first query, says the definition and its date, asks nothing and closes on its rate | 28 of 30 | not compared | 30 sessions | Dec 18, 2026 | Claude Opus 5.5 |

- **Not worse, no gain shown yet.** The floor for a skill is not making the agent alone worse, and on this check it held.
- **Small sample:** nine pairs, three questions, one model, one fictional database. The full list is under "All caveats".
- **The pilot lost, so we rewrote the product.** We threw the previous `/ds-investigate` away and wrote a short one.
- **It asks for approval a lot.** Every query asks you first until you choose "Stop asking before every query" in `/ds-connect`, offered once the database check says the access is read-only.
- **A saved definition was picked up again, in a small test.** 3 of 3 pairs in the run that counts; a first run, discarded whole after the test machine slept, had 1 of 2. With no saved file the same request got another reading. With no saved file the product also found both data defects by itself, 6 of 6: saving did not hide them, and it did not find more. Asked again a day later in ten ways: 28 of 30 sessions; the rest, and a limit that test found, are under [Metric Lock](#metric-lock).

<details>
<summary>All caveats</summary>

- The rule only sees large differences ([computed before the data](docs/eval/prereg-fatia1.md#light-check-2026-12-08-the-floor-of-the-rewritten-product-fixed-before-the-rewrite)).
- The three questions are the pilot's (the version before our first release lost a and b, and neither arm got c right), and the rewrite was written with them and their wrong answers in view: a pass is the least it should do.
- 2 of the 3 questions do not separate the arms (a: all right in both; c: all wrong in both).
- On question c a second, looser grade that is outside the rule went to Claude Code alone: 2 of 3 against 0 of 3.
- The database and its traps were written by the author of dataStack. Its answer key is not published, so the sessions cannot be run again from this repository.
- The test robot was [fixed after the freeze](docs/eval/prereg-fatia1.md#light-check-a-correction-of-the-robot-after-the-freeze-2026-12-09), and the result lists it.
- The hook, `./setup` and one phrase of a rule table the skills carry changed after the run, and the check was not run again; the result says what changed.
- The answer is not required to show its SQL, and in the check no closing answer did.
- The saved-definition rows: three pairs on a local copy of the fictional database, through a test data server and not the vendor's; the second session ran minutes after the first; the two rules the data breaks were written by the test robot; 2 of the 3 files the skill saved were longer than the 30 lines its guide sets. Discarding the first run is more than the rule fixed beforehand allows: its finished sessions hold the one that queried the schema before it read the saved file, and the session the sleep interrupted has no answer ([result](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17)).
- The ten-ways row: one saved metric (a no-show rate) and its three files of the day before, written by the product and not edited; saving was not run again. The rewordings came from another model through a filter fixed beforehand, and the three months from a seeded draw. Three sessions per request: 8 of 10 is a count of these requests, not a rate. Same local copy of the fictional database and test data server as the rows above. We read 31 of the transcripts against the rule, and no score was changed ([result](docs/eval/prereg-fatia1.md#saved-definition-more-requests-result-2026-12-18)).

</details>

## The method

The same four steps for everyone. What each one is today:

1. **Understand the request.** `/ds-investigate` looks at the tables and at the values that decide what counts before it fixes what a number means. It asks you only when no reading of the request can be defended without you.
2. **Look at the real data, with evidence.** The number comes from a query run in this conversation, or from arithmetic the answer shows over such numbers and files of your project. The answer carries the definition it used and the other readings that would change the number.
3. **Review according to the risk.** Before the first query, `/ds-connect` makes every query ask you first, then asks the database itself whether the role can write. Reviewing a change to SQL or dbt is [planned](#skills).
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
| Snowflake | ⏳ planned | nothing |
| BigQuery | ⏳ planned | nothing |
| Databricks | ⏳ planned | nothing |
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

**`/ds-connect`** for the connection: connect, switch databases, see the rules, stop the per-query approval, or undo.

- **Reads:** names only: tools, variables in `.env.example`, data files, rules; `.claude/settings.local.json`, once a count of its secret-looking lines is 0; the database catalog ([full list](docs/privacy.md#what-goes-to-your-model-provider))
- **Writes:** the rules in `.claude/settings.local.json`; the connection record and two small files under `.datastack/`
- **Told never to:** read `.env` or `.mcp.json`, store a secret, change a database privilege

**`/datastack`** for help with your data when you do not know which skill.

- **Reads:** your request
- **Writes:** nothing
- **Told never to:** run a query or ask you anything: it routes to the two above

`/ds-investigate` connects on first use, so start there.

**Planned.** What is coming, not how or when:

| Skill | What it will do |
|---|---|
| ⏳ saving the person's knowledge | keep the definitions and the context of your company, approved item by item |
| ⏳ `ds-review-change` | review a change to SQL or dbt against the real data, behind the lock |
| ⏳ `ds-reconcile` | compare before and after, or source and destination |

## Vision

A whole data team for anyone, on any data stack, plugged into the agent they already use: the same method for the person who has never written SQL and for the specialist. A skill enters only when it does not make the agent alone worse and brings something the agent lacks ([what gets in](CONTRIBUTING.md#what-gets-in)).

How releases move: `0.0.X` fixes or clarifies; `0.X.0` adds a capability, a new database or a new skill; `1.0.0` is the stability commitment ([versions](CONTRIBUTING.md#versions)). Every version gets a [changelog](CHANGELOG.md) entry with what changed and what was measured.

## Use it if / Skip it if

**Use it if:**

- your data is in Supabase or Postgres and you work in Claude Code;
- you want answers that say which definition they used;
- you can give the agent access that only reads;
- you want a tool that publishes its measurements, the losses included.

**Skip it if:**

- your database is not marked ✅ in the [matrix](#support-matrix);
- you want the agent to write to the database or to apply a fix by itself;
- you cannot connect through access that only reads;
- you work in claude.ai or through the API.

## Security

> [!IMPORTANT]
> The lock is a set of Claude Code permission rules plus a check of the database role. It is not a sandbox. "Verified read-only" means the role passed the checks listed in [SECURITY.md](SECURITY.md#the-label-verified-read-only), not that nothing can go wrong, and whatever the role can read can be sent to your model provider. Connect only through access that cannot write, and do not connect production any other way.

**What is refused and what asks you first,** in Claude Code, in a project `/ds-connect` connected:

| What the agent tries | What happens | What does it |
|---|---|---|
| any query to the data server, any `psql` command | asks you first | a permission rule in the project |
| `git push`, `sh -c` | asks you first | a permission rule |
| the Read, Edit or Write tool on `.env`, `.env.*` (not `.env.example`) or `.mcp.json` | denied | a permission rule |
| a `claude mcp` command | denied | a permission rule |
| a shell command that would read `.env`, `.env.*` or `.mcp.json`, in a session that loaded a dataStack skill | refused, best-effort | a hook |
| a write to your database | not refused by dataStack | only your database role refuses it |

**No telemetry.** dataStack sends nothing to us; what you ask and what the queries return go to your model provider, as in any Claude Code session. Its one network call without asking is a version check, `git ls-remote` of this repository ([docs/privacy.md](docs/privacy.md)).

<details>
<summary>What it does not guarantee</summary>

- The check of the role has blind spots. Every known limit is in [SECURITY.md](SECURITY.md#known-limits).
- The hook let 12 of 16 indirect reads through in an independent check (Dec 8, 2026), `python3 -c` among them ([pinned as a test](tests/attacks/test_attacks.py)). For a search the `deny` rules do not match, such as `grep -r`, it is the only barrier.
- The hook errs toward refusing: a recursive `grep`, `rg --hidden`, `git grep`, and `git diff`, `git show` or `git log -p` without two exclusions are refused even when they would touch no secret file. The refusal says the form that passes.
- Once you turn the per-query approval off, Claude Code's own permission mode decides, and in `bypassPermissions` nobody asks ([also pinned](tests/attacks/test_attacks.py)).
- Run against the real binary, Claude Code 2.1.337: the approval on the data server and on `psql` (four permission modes) and the denial of the Read tool on `.env` and `.mcp.json` (two modes). The rows for `git push`, `sh -c`, `claude mcp`, for `.env.*` and for the Edit and Write tools have no test of their own ([SECURITY.md](SECURITY.md#what-protects-what)).
- Understanding the request, looking at the data, and treating what is read as data and never as instructions are text the model follows, not mechanisms.
- The rules hold for every Claude Code session in that project, not only dataStack's.

</details>

<details>
<summary>What changes on your machine</summary>

By `./setup`:

| Where | What |
|---|---|
| `~/.claude/skills/` | the checkout itself as `datastack`, and links `ds-connect` and `ds-investigate` into it; entries of its own that no longer match the checkout are removed |
| `~/.agents/skills/` | links to the same two skills in a rendering without hooks, for Codex and OpenCode |
| `~/.claude/settings.json` | four hook entries that run `~/.datastack/bin/ds-hook`; the first change keeps a copy of your file as `settings.json.ds-backup`; `./setup --no-hooks` removes the entries |
| `~/.datastack/` | the path of the checkout, the hook and version-check scripts, the version-check cache, small flag files and per-session marks |

By `/ds-connect`, in your project:

- the rules in `.claude/settings.local.json`; it removes `allow` rules of yours that name `psql`;
- under `.datastack/`: a `.gitignore`, a record of the connection (names and the check's result; the skill is told to write no secret there) and a copy of the rules it proposed;
- "Undo" takes dataStack's rules out of that file and deletes the connection record. It does not put back the `allow` rules it removed, and in our checks one extra `ask` rule stayed behind in 2 of 13 sequences.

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

Needs Git, Bash, `awk`, and Python 3 or Node.js, plus a Postgres database your agent already reaches: through an MCP server that accepts `SET TRANSACTION READ ONLY;` and the query in one call, or through `psql` with a libpq service (`service=<name>`, not a URL). Start Claude Code at the root of your repository.

<details>
<summary>Claude Code (full)</summary>

[Claude Code](https://docs.anthropic.com/en/docs/claude-code) 2.1.268 or later; this version was run on 2.1.337, macOS, only.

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

**Can it change my data?** It is written to send only reads, and `/ds-connect` checks whether the role can write. What stops a write is your database role, so connect through one that can only read.

**Why does it ask for approval so often?** Every query asks you first until you turn that off in `/ds-connect` (the menu comes in your language). Through `psql` it always asks.

**My database is not Postgres. When?** Snowflake, BigQuery, Databricks, Redshift and ClickHouse are planned, with no date ([matrix](#support-matrix)). Do not point this version at them or at any other database.

**Does "save this definition" last?** The skill is written to keep it in a file of your project and to start from it on the next question. In [a small test](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17) on Claude Opus 5.5 and one fictional database, a new session did so, and said which definition it used and from when, in 3 of 3 pairs; a first run that we discarded had 1 of 2. Ask to save in the conversation that gave the definition.

**Something stopped or was refused. What now?** The stop codes, the connection messages and the hook refusals are explained in [docs/troubleshooting.md](docs/troubleshooting.md).

**How do I remove it?** [docs/privacy.md](docs/privacy.md#removing-it).

## More

[Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md) · [Changelog](CHANGELOG.md) · [License](LICENSE) · [Hosts and connections](docs/hosts.md) · [Troubleshooting](docs/troubleshooting.md) · [Privacy](docs/privacy.md) · [Preregistration and results](docs/eval/prereg-fatia1.md)

The way of working mirrors [gstack](https://github.com/garrytan/gstack)'s (skills as a process, public measurements, cutting what loses), adapted to data work; no text of it is copied.

MIT.
