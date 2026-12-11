# Changelog

One entry per version: what changed and what was measured. The version rule is in [CONTRIBUTING.md](CONTRIBUTING.md#versions).

## 0.0.1 (2026-12-11)

First version. Experimental.

**What changed**

- `/ds-connect`: finds the route to a Postgres database (an MCP server or `psql`), writes the `ask` and `deny` rules to the project's Claude Code settings before any query, checks in the database whether the role can write, and labels the access "verified-read-only = passed these checks". Turns the per-query approval off only on request, when the check passed. Undo takes its rules out of the settings and deletes the connection record; what it does not put back is in [docs/privacy.md](docs/privacy.md#removing-it).
- `/ds-investigate`: answers a business question with the number, the definition used and the readings that would change it. Saves a definition only on request.
- `/datastack`: the index of the two.
- One hook, in Claude Code only: refuses shell commands that would read `.env`, `.env.*` or `.mcp.json` in a session that loaded a skill. Best-effort.
- `./setup`, `./setup --status`, `./setup --no-hooks`.
- README, [SECURITY.md](SECURITY.md), [docs/hosts.md](docs/hosts.md), [docs/privacy.md](docs/privacy.md), [docs/troubleshooting.md](docs/troubleshooting.md).

**What was measured**

- The "not worse" check (2026-12-09): on the 3 questions of the pilot, 3 runs per arm, dataStack right in 5 of 9 and Claude Opus 5.5 alone in 5 of 9. Not worse, no gain shown; 2 of the 3 questions do not separate the arms; the test robot was fixed after the freeze. [Result](docs/eval/prereg-fatia1.md#light-check-result-2026-12-09).
- Approval requests in that check: 108 in 9 dataStack sessions, none for Claude alone.
- The version before this one, never released, was right in 0 of 15 against 10 of 15 for Claude alone (2026-12-07) and was rewritten. [Pilot](docs/eval/prereg-fatia1.md#utility-pilot-2026-12-07-claude-with-datastack-against-claude-alone-fixed-before-any-session).
- The read-only check: three rounds of independent checks on PostgreSQL 14 to 17; what it still does not see is in [SECURITY.md](SECURITY.md#known-limits).
- The shell refusal: 12 of 16 indirect reads passed it in an independent check (2026-12-08).
- The hook changed after the "not worse" check, on 2026-12-10 and 2026-12-11: its deadline timer no longer leaves a process behind; a shell command above 100 KB is refused unread (the limit was 300 KB, which took 6.7 s to read on an idle machine); and when `awk`, which reads the command, is missing or dies, when the hook's own work dies before it answers, when the `find` it uses fails silently, or when bash cannot create a temporary file it needs (for the list of folders it checks, or for the program that reads the command), the command is refused, where before it went through. `./setup` registers no hook on a machine where `awk` does not run the hook's reader. The check was not run again; the longest shell command in its 18 sessions was 3,202 bytes. [What changed since the run](docs/eval/prereg-fatia1.md#light-check-result-2026-12-09).
- One phrase of the host guide the skills carry changed after the check, on 2026-12-11: its rule table said the matching of 13 rules was "confirmed in T2", a test tier that never ran, and now says "to be verified in T2". No `SKILL.md` changed.
- Free tests, run in the tree of this release: 613 static, 109 against a real Postgres, 21 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.
