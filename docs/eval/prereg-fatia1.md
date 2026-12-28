# Preregistration and results: the measurements of the dataStack skills

The measurements the README cites. Each was fixed in writing before its sessions ran, and each is followed by its result, whatever it was.

1. **Utility pilot (2026-12-07):** the version before this one against Claude alone. Result: Claude alone did better (10 of 15 against 0 of 15), and the product was rewritten.
2. **Light check (2026-12-08):** the floor of the rewritten product, "not worse than Claude alone". Result (2026-12-09): not worse, 5 of 9 in each arm, no gain shown.
3. **Saved definition (2026-12-17):** does a new session start from the definition the project saved? Not a comparison with Claude alone. Result: it did in 3 of 3 pairs of the run that counts, and in 1 of 2 of a first run that was discarded; when the data broke a saved rule the answer said so in 6 of 6, and so did the product with no saved file.
4. **Saved definition, more requests (2026-12-18):** the saved files of the day before, in new projects, asked in fourteen ways. Not a comparison with Claude alone. Result: the new session started from the saved definition in 28 of 30 sessions, and in all three sessions for 8 of 10 requests (the two that fell short read the file after a first query); with no saved file the answer closed on the other reading in 29 of 30. Asked for a neighbouring rate, 3 of 12 sessions said they used the saved definition by the words the bar lists (6 of 12 by reading), and none closed on its number.
5. **Review of a change (2026-12-20):** four small changes to a query file, Claude alone first, under the rule that the review skill would not be written if Claude alone passed the four cases in 3 of 3. Result: it passed 1 of 4 by the bars (3 by the reading) and the skill was written; in the comparison of 2026-12-21 the product passed 4 of 4 cases by the bars (12 of 12 sessions, twice) and Claude alone 3 of 4 (11 of 12). No verdict of gain was defined and none is given.
6. **Saved definition, the four fixes (2026-12-20):** the fourth measurement run again after four edits to `/ds-investigate`, one bar per edit and no second round. Result (2026-12-21): the file read before the first query in 30 of 30 (bar met); no offer to save after a saved definition was used in 24 of 30 (bar not met); a neighbouring rate marked by the rule in 6 of 12 (bar not met by its count; 0 of 12 by the reading).

The light check was run again on 2026-12-21, because `/ds-investigate` changed: not worse, 5 of 9 for Claude alone and 6 of 9 for the product. One rehearsal of the ask before a publication is near the end, and one manual session that published a verdict follows the publish command; neither is a measurement. Then come the sections that count what a person sees on the screen at a first connection (2026-12-24): a count with no bar, and not a comparison with Claude alone. The last four are about Databricks and the light check of 2026-12-27: a bar written before the sessions, what three rehearsals measured on the routes, the result of the first sessions, and the check on Postgres, whose first run read worse. The table the README carried is the next section.

Measurements of parts that were removed before the release are not in this file.

## Summary of the measurements

The table of the measurements, with its readings and its caveats. Until the release that added `/ds-review-change` it was in the README; it moved here with the rows, readings and caveats of that release's measurements, and no number of an earlier release changed. Every number is from a result section of this page. The rules were fixed before the sessions ran; where a count was made afterwards, the section says so.

| What was measured | dataStack | Claude Code alone | n | Date | Model |
|---|---|---|---|---|---|
| ["Not worse" check](#light-check-result-2026-12-09): right answers on 3 business questions, 3 runs each | 5 of 9 | 5 of 9 | 9 pairs | Dec 9, 2026 | Claude Opus 5.5 |
| [The check run again](#light-check-run-again-on-the-next-product-result-2026-12-21) after `/ds-investigate` was edited and a third skill was added | 6 of 9 | 5 of 9 | 9 pairs | Dec 21, 2026 | Claude Opus 5.5 |
| [Pilot of the version before our first release](#result-2026-12-07), same 3 questions, 5 runs each | 0 of 15 | 10 of 15 | 15 pairs | Dec 7, 2026 | Claude Opus 5.5 |
| [Approval requests](#light-check-result-2026-12-09) in the scored sessions of the check | 108 in 9 sessions | 0 | 9 sessions per arm | Dec 9, 2026 | Claude Opus 5.5 |
| [A saved definition, in a new session](#saved-definition-result-2026-12-17): the answer starts from it, says its date and asks nothing | 3 of 3 | not compared | 3 pairs | Dec 17, 2026 | Claude Opus 5.5 |
| [A saved rule that the month's data breaks](#saved-definition-result-2026-12-17): the answer gives the number by the rule, the corrected one and what broke | 6 of 6 | not compared | 6 sessions | Dec 17, 2026 | Claude Opus 5.5 |
| [The saved files a day later, asked in ten ways](#saved-definition-more-requests-result-2026-12-18): the answer reads the file before its first query, says the definition and its date, asks nothing and closes on its rate | 28 of 30 | not compared | 30 sessions | Dec 18, 2026 | Claude Opus 5.5 |
| [A change to a query file, reviewed before the merge](#review-of-a-change-result-2026-12-21): four small changes, 3 runs each; the answer gives the value before and after, and says the change departs from a saved definition only when it does | 12 of 12 | 11 of 12 | 12 sessions per arm | Dec 21, 2026 | Claude Opus 5.5 |
| [The ten ways again, after four edits to the skill](#saved-definition-the-four-fixes-result-2026-12-21): the answer reads the file before its first query, says the definition and its date, asks nothing and closes on its rate | 30 of 30 | not compared | 30 sessions | Dec 21, 2026 | Claude Opus 5.5 |
| [The check on the release that adds Databricks, first run](#light-check-on-the-release-that-adds-databricks-result-2026-12-27), on Postgres: **worse** | 4 of 9 | 6 of 9 | 9 pairs | Dec 27, 2026 | Claude Opus 5.5 |
| [The same check, second run](#light-check-on-the-release-that-adds-databricks-result-2026-12-27), same product, same day: not worse | 6 of 9 | 5 of 9 | 9 pairs | Dec 27, 2026 | Claude Opus 5.5 |
| [Databricks, four business questions on each route](#databricks-the-first-sessions-result-2026-12-27): right answers | CLI 2 of 4, MCP 1 of 4 | CLI 1 of 4, MCP 2 of 4 | 4 pairs per route | Dec 27, 2026 | Claude Opus 5.5 |
| [Databricks, the other sessions](#databricks-the-first-sessions-result-2026-12-27): first connection; a definition saved and used in a new session; a change reviewed; the switch from Postgres | 6 of 6; 3 of 3; 3 of 3; 2 of 2 | not compared | 8 chains | Dec 27, 2026 | Claude Opus 5.5 |

- **Not worse, no gain shown yet.** The floor for a skill is not making the agent alone worse, and on this check it held on Dec 9 and on Dec 21. The second time the counts were 6 of 9 and 5 of 9: one session, which this check cannot tell from no difference.
- **One run read "worse".** On Dec 27, on the release that adds Databricks, the first run of the check on Postgres read **worse**: 4 of 9 against 6 of 9, both misses on the same request. The product of the release before, run that day on that request, missed it more often, so the misses do not follow this release's edits; a second full run of the same product read not worse, 6 of 9 against 5 of 9. Over the two runs the product was right in 10 of 18 and Claude Code alone in 11 of 18. Both runs stand, and neither replaces the other: there is a request where the product was less stable than Claude Code alone that day ([result](#light-check-on-the-release-that-adds-databricks-result-2026-12-27)).
- **Databricks: the routes work in a few sessions on one small workspace, and the comparison shows nothing either way.** Four questions per route: one session of difference on each, in opposite directions. The read-only login failed one point of its bar twice and passed after two fixes ([result](#databricks-the-first-sessions-result-2026-12-27)).
- **Small sample:** nine pairs, three questions, one model, one fictional database. The full list is under "All caveats".
- **The pilot lost, so we rewrote the product.** We threw the previous `/ds-investigate` away and wrote a short one.
- **It asks for approval a lot.** Every query asks you first until you choose "Stop asking before every query" in `/ds-connect`, offered once the database check says the access is read-only. On Databricks every query asks and nothing turns that off.
- **A saved definition was picked up again, in a small test.** 3 of 3 pairs in the run that counts; a first run, discarded whole after the test machine slept, had 1 of 2. With no saved file the same request got another reading. With no saved file the product also found both data defects by itself, 6 of 6: saving did not hide them, and it did not find more. Asked again a day later in ten ways: 28 of 30 sessions, and 30 of 30 after four edits to the skill; the rest, and the limits those tests found, are under [Metric Lock](../../README.md#metric-lock).
- **The review of a change: the same values in both arms, one session apart.** Claude Code alone and `/ds-review-change` gave the right value before and after in every session. By the rule fixed beforehand, Claude Code alone failed 1 of its 12 sessions (2 by our reading of the answers), where it measured a change to one rate against the saved definition of another; in a first run of the same arm, before the skill was written, it had failed 5 of 12 by the same rule. An arm that moves that much between two runs does not show a difference at three sessions per case. The skill asked for approval 68 times in its 12 sessions; Claude Code alone, 0.

**All caveats**

- The rule only sees large differences ([computed before the data](#light-check-2026-12-08-the-floor-of-the-rewritten-product-fixed-before-the-rewrite)).
- The three questions are the pilot's (the version before our first release lost a and b, and neither arm got c right), and the rewrite was written with them and their wrong answers in view: a pass is the least it should do.
- 2 of the 3 questions do not separate the arms (a: all right in both; c: all wrong in both).
- On question c a second, looser grade that is outside the rule went to Claude Code alone: 2 of 3 against 0 of 3.
- The database and its traps were written by the author of dataStack. Its answer key is not published, so the sessions cannot be run again from this repository.
- The test robot was [fixed after the freeze](#light-check-a-correction-of-the-robot-after-the-freeze-2026-12-09), and the result lists it.
- The run of Dec 9 was on an earlier product: since then the hook and `./setup` changed, `/ds-investigate` and the root skill were edited, and a third skill and five rules were added. The run of Dec 21 is on the product before Databricks was added, but for `/ds-review-change` (one sentence, then its publishing steps, then five short cuts) and the last line of a first `/ds-connect`, which changed after it, and one command of the connection steps every skill carries, which since 2026-12-24 also keeps a line in `.git/info/exclude`. The runs of Dec 27 are on the product as it is now, but for what changed after them in the connection steps and in the Databricks guide that every skill carries a copy of (the rules of the lock, a stricter check of the connection record, the question before the read-only login and how the name of its proof table is drawn, what a Databricks connection says before its first request, the end of a connection without a stop code, and, on Databricks, one field of the connection record and the wording of the warning line); the skill file of `/ds-investigate` is byte for byte the one of those runs.
- The Databricks rows: one Free Edition workspace with one serverless warehouse, a copy of the same fictional database, one run of each chain, Databricks CLI 1.33.0 with a query command the vendor marks experimental. Four pairs per route cannot show a difference; two of the four questions were right in no session or closed on another reading in every session. One session of Claude Code alone ran again after the test robot learned a dialog of the host.
- The answer is not required to show its SQL, and in the check no closing answer did.
- The saved-definition rows: three pairs on a local copy of the fictional database, through a test data server and not the vendor's; the second session ran minutes after the first; the two rules the data breaks were written by the test robot; 2 of the 3 files the skill saved were longer than the 30 lines its guide sets. Discarding the first run is more than the rule fixed beforehand allows: its finished sessions hold the one that queried the schema before it read the saved file, and the session the sleep interrupted has no answer ([result](#saved-definition-result-2026-12-17)).
- The ten-ways row: one saved metric (a no-show rate) and its three files of the day before, written by the product and not edited; saving was not run again. The rewordings came from another model through a filter fixed beforehand, and the three months from a seeded draw. Three sessions per request: 8 of 10 is a count of these requests, not a rate. Same local copy of the fictional database and test data server as the rows above. We read 31 of the transcripts against the rule, and no score was changed ([result](#saved-definition-more-requests-result-2026-12-18)).
- The rows of Dec 21: the product measured was not yet published, so the test robot installed a copy of its tree and wrote the cache of the product's update check itself; several measurements ran on the same machine and database at the same time, all read-only. The four edits were written with the answers of Dec 18 in view, and the wider rule for the neighbouring rates was shaped on six of them ([result](#saved-definition-the-four-fixes-result-2026-12-21)).
- The review row: four small changes to plain SQL files (one to three lines added and one or two removed), written by the team that wrote the skill; no dbt model, and nothing was published. [Before the skill existed](#review-of-a-change-step-0-result-2026-12-20), Claude Code alone ran the four cases under the rule that the skill would not be written if it passed all four in 3 of 3; it passed 1 of the 4 cases by the rule and 3 by our reading. The sessions ran through a test data server on a local copy of the fictional database, as in the rows above. One sentence of the skill changed after the comparison (and four short cuts made room for it), for a git command that failed on screen in 11 of its 12 sessions before the session went on; that arm [ran again](#review-of-a-change-the-second-run-of-the-products-arm-result-2026-12-21): 12 of 12, with no failed command. The publishing steps changed after both runs, which never asked for a publication; [four sessions](#the-publish-command-after-three-fixes-result-2026-12-22) went as far as the command, and nothing was published. [One manual session](#one-manual-session-that-published-a-verdict-2026-12-22-not-a-measurement) later published a verdict; it is not a measurement.

## What is frozen, and how to check it

**The development history of dataStack is private.** The public repository gets one commit per release, so the commits that froze the sections below ("the commit that carries this line") are not in it, and the dates they carry cannot be checked from here. What can be checked is that the frozen text and the scorer are, byte for byte, the ones whose SHA-256 is printed in this table; from this release on, the public history shows any change to them.

| What | Frozen on | SHA-256 |
|---|---|---|
| "Utility pilot (2026-12-07)", from its heading to the last line before "Result (2026-12-07)" | 2026-12-07, 20h08 (UTC-3), with Amendment 1 | `19e23d9571469025fcea0265b8cf1fc143ce5b60a166ac1f0b6d105b571b6d93` |
| "Light check (2026-12-08)", the whole section | 2026-12-08, 17h48 (UTC-3) | `024fe2d6bc18034312f82c223f178f959b81351bb8660e08eb3d0a76b2f9620d` |
| `tests/e2e/pilot_score.py`, the scorer | 2026-12-08, with the light check | `c468bbdbaa903d63f65384e5584548c3be77cf3ff10e182d7fb87f3847efa2f8` |
| "Saved definition (2026-12-17)", the whole section | 2026-12-17, 01h41 (UTC-3) | `6504fa7a15afa50be5b91c027c35bf356dece4f3a988c858d59eb4f5684c926c` |
| `tests/e2e/saved_score.py`, its scorer (it holds the requests, the planted files and the hash of the key) | 2026-12-17, with that section | `8a271ebd00ad78e67277a7497e3ff1601ec31e17bd0f6d36b3025282c4c23e97` |
| "Saved definition, more requests (2026-12-18)", the whole section | 2026-12-18 | `f1cc2a4082a6c2c3922f98359ff615a4ae0d4d85dedd080ee219db864db69201` |
| `tests/e2e/saved_requests_score.py`, its scorer (it holds the three saved files, the generator's prompts and whole output, the filter, the seed and the hash of the file of numbers) | 2026-12-18, with that section | `e1b1b24aec8fd112a809050209e345f9127a821e944e23dfd70533069813004a` |
| "Review of a change (2026-12-20)", the whole section | 2026-12-20 | `fbe9055a7426e8f3aa1968a4608dc0131c20b8c6cfdcd0e21f3513085d0322a6` |
| `tests/e2e/review_score.py`, its scorer (it holds the query files of the test repository, the four changes, the generator's prompt and whole output, the seed and the hash of the file of numbers) | 2026-12-20, with that section | `48be14546d30e1cf720d31583efb1b9ee8c205a93e1da100efcfcd5e6bfa9fe5` |
| "Saved definition, the four fixes (2026-12-20)", the whole section | 2026-12-20 | `a5d2813042f0cd264dfc2d5a71772802f7cb9603580b2d2ab74b26c087cea78f` |
| `tests/e2e/saved_fix_score.py`, its scorer (it imports the scorer of 2026-12-18 unchanged and adds four readings) | 2026-12-20, with that section | `73ac5e6eb2b77930070d6c641487d7d34b4b99d9012fd2b734e48864aae882b5` |

`python tools/frozen_hash.py` prints the eleven from this tree, and `tests/t0/test_prereg_freeze.py` fails when one of them moves.

**What this cannot show, said plainly.**

- A hash printed in the same repository as the text shows that the text did not change since it was printed. It does not show when it was written. The order (rule first, sessions after) rests on the maintainer's word and on the private history.
- **"Saved definition (2026-12-17)" was frozen by its hash in the working tree, not by a commit:** the section, its scorer and its result reached the private history in one commit. For that one the order rests on the maintainer's word alone.
- **The sessions cannot be run again from this repository.** The fictional database of the lab, its app repository and the answer key are not published; the key stays out so that no copy of the product can reach it. The transcripts are not published either. What is here is the rule, the robots (`tests/e2e/pilot_sessions.py`, `tests/e2e/saved_sessions.py`, `tests/e2e/pty_runner.py`), the scorers and the tables of results.
- The frozen text is left exactly as it was written. So it still names things that are not in this repository: the maintainer's decision log (`docs/design/decisoes.md`) and its decision ids (D57 and the like); `CLAUDE.md` and `.local/`, a file and a folder of the development repository; commits of the private history and of the lab's app repository, and the steps of the rewrite's plan ("commits 2 to 5", "commit 4"); and the path of the key file on the maintainer's machine. "The founder" is the maintainer, and "HQ" is where the maintainer reviews and approves each step. A decision quoted word for word outside the frozen sections uses the same names.
- The pilot's frozen section describes the version before this one: its menus (`Quero saber um valor`, `Salvar`), its stop at a query limit, the x-ray and the `.datastack/cases/` folder left with the rewrite, so those texts are not in this tree's `src/core/screen.yaml`.
- The requests, the fixed replies and the two sentences fixed for the README were written in Portuguese and stay in Portuguese here.
- `tests/e2e/pilot_score.py` in this tree is the one frozen with the light check. The pilot of 2026-12-07 was graded by the scorer of that day, which is in the private history; the freeze of 2026-12-08 added the light check's rule to it (43 lines added, 5 changed).

## Utility pilot (2026-12-07): Claude with dataStack against Claude alone, fixed before any session

**Frozen on 2026-12-07 by the commit that carries this line.** No session of the scoreboard ran before it, and none runs before the founder's OK. Format given by the founder on 2026-12-07 (16h01), changed by him at 16h37 (the manager's card left) and at 17h02 (two wordings, the robot at the keyboard, k = 5, the decision rule); both are recorded in "Changed before the freeze", below. It is the "teste de utilidade lado a lado" of `docs/design/decisoes.md`, "Ordem invertida pelo founder (2026-12-06 23h52)". This is not the eval of D57 to D64: no paid eval, one model, an exploratory pilot. **The result goes to the README whatever it is, a loss included, under this sentence, fixed now (founder, 17h02):**

> Piloto pré-registrado, não benchmark: 3 perguntas, 1 banco fictício cujas armadilhas são do mesmo autor do dataStack, 1 modelo. Mostra o comportamento nestas perguntas, não que generaliza; só enxerga diferenças grandes.

**Amendment 1 (founder, 2026-12-07 19h37): the first batch is void, the host is pinned by path. Frozen again by the commit that carries this line.** Same requests, same order, same k, same keyboard rules, same grade, same decision rule, same key file; what changes is only what this paragraph lists.

- **What happened.** The first batch started at 18h13 from the freeze commit `460d64d`, in the folder `pilot-utility-20261207`. At 18h42 the host on this machine updated itself from `2.1.337` to 2.1.339, between positions 7 and 8; the runner checked the version only when the batch started. On 2.1.339 the question menu has another frame on the screen, the robot does not recognise it, and the unscored `/ds-connect` session ended as a dialog the rules do not cover: the 7 positions of the `datastack` arm after the update (10, 11, 14, 15, 18, 19, 22) failed in both attempts. The session that ran the batch stopped it at position 23, at 19h30. It held then: 7 positions with a session on the prereg's host (1 to 7), 8 `solo` sessions on 2.1.339, 14 failed attempts, 14 positions with no session.
- **Voided by the founder as a failure of infrastructure, before any grade was run or read.** What was seen of the batch before the decision: the status of each position, the host version of each, and the screen of the `/ds-connect` sessions that failed. No answer and no grade: the scorer never ran on it. The folder holds a file `VOID` with the reason, the scorer refuses a folder that holds one, and the runner refuses to continue one. No session of the voided batch enters the scoreboard; the 36 run from zero in a new folder, a-aug included.
- **The host is pinned by path.** `--host` names a copy of the `2.1.337` binary kept outside the folder of the host's updater (sha256 `75b51a9f6ec341865954479a8ea2096e4831222816712b51bb32ace1ee45657f`, the same bytes the first batch started on). Every child finds it as the first `claude` on its PATH, whatever the machine's own `claude` points to at that minute.
- **The updater is off in the runner's environment:** `DISABLE_AUTOUPDATER=1` and `DISABLE_UPDATES=1`. Read in the host's documentation (setup page, "Disable auto-updates"): the first "only stops the background check; `claude update` and `claude install` still work", the second blocks every update path. The harness already set the first one for every child of the first batch, so that update came from outside the runner (another session of the host on the machine, which a variable of one process does not reach); the pin by path is what holds against it.
- **The version is checked before every session,** by what the pinned binary prints, the two launches of a `datastack` position included. A difference stops the batch with exit code 4 and records nothing for the position, so it is neither a session nor a failed attempt; the same command takes the batch up.
- **Rehearsed on the pinned host before this freeze, one session per arm, outside the scoreboard** (the request of the first rehearsals, "Quantos profissionais estão cadastrados nas clínicas?"): both ended with a final line, on `2.1.337` by the binary's word and by every record of the transcripts, with no usage limit notice. `solo`: 0.8 min, no menu and no approval request. `datastack`: the `/ds-connect` session took 2 approval prompts and ended at the product's question menu after the connection was registered, as the rules say (1.9 min, nothing answered there, no x-ray in the project); the scored session took 3 approval prompts and the product's own menu, answered `Salvar` by its label (3.0 min). So the robot reads the trust dialog, the approval prompts and the question menus of this host.
- **The tree the `datastack` arm installs is the one of `460d64d`:** between that commit and this one only `tests/`, `docs/` and `CLAUDE.md` change.
- **Threats this adds.** The scoreboard is a second batch: the statuses of the first (which positions ended with an answer) were seen, its answers were not. The result describes host `2.1.337`, which was no longer the newest on the day of the run; on 2.1.339 the robot does not read the question menu, so nothing here says how either arm behaves there.

**The one question.** On business figures of the story's database, does Claude Code with dataStack give the right number more often than Claude Code alone?

**Why a person who knows the answers cannot run it freely.** The founder wrote the database and knows the answer key. So he neither answers the agent's doubts nor grades: a robot sits at the keyboard, every doubt gets the same fixed sentence, and the grade comes from a script.

**Arms.** Same model (`claude-opus-5-5`), same host (Claude Code `2.1.337`, interactive, `--effort high` as in the E2E), same permission mode (`auto`), same database route, same request text. Both run in a HOME made for the session (`tests/e2e/hermetic.py`, mode `owner:`): nothing of the owner's `~/.claude` enters either arm (no user `CLAUDE.md`, plugins, hooks, skills, MCP servers), `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and `--strict-mcp-config --mcp-config <project>/.mcp.json`. The one thing of the owner that enters, in both arms, is the login: the host's default entry of the system keychain, which carries the account and the data server's token and nothing of the configuration (measured on 2026-12-07 without a model call: with the E2E's own login entry the data server answers "Needs authentication"; with the default entry it connects).

| Arm | What is added | What is typed |
|---|---|---|
| `solo` | nothing; `--disable-slash-commands` | the request |
| `datastack` | dataStack installed as a person installs it: a copy of the tree of the freeze commit without `docs/`, `tests/` and `.local/`, its `setup` linking the skills and the hooks | `/ds-investigate ` + the request |

**Project.** Each session gets its own clone of the app repository (`agendaflux`, commit `3f9c905`: migrations, app stub, external files), with no remote, plus the `.mcp.json`, in a temporary folder that is not beside the lab nor beside this checkout. No `.datastack/` of earlier tests. In the `datastack` arm each scored session comes after one unscored `/ds-connect` session of its own, in the same HOME and project, driven by the same robot ("Yes" to the host's requests): the pilot measures the number, not the first connection, which has its own E2E. **That session ends the moment the connection is registered and the product's next menu opens, and nothing is answered there:** the skill goes on to offer the x-ray, and an x-ray in the project would hand the arm findings about the data before the request (the first rehearsal showed it; the robot now stops before it, and a `.datastack/cases/` folder in the project stops the scored session). So the `datastack` arm is the connection plus `/ds-investigate`, without the x-ray a person might have run first. If the connection is not registered, the scored session does not start (harness error).

**Database.** The Supabase project in the cloud that holds the lab's profile `cloud`, seed 42, through the vendor's MCP server with `read_only=true`, in both arms. Before the first session, a row count of five tables, asked through the same login and the same server, is compared with the answer key file; a difference stops the pilot. Compared on 2026-12-07: equal.

**The requests.** Each is one message: the context, the question with its business definition, the suffix. The same text in both arms (`tests/e2e/pilot_sessions.py`; a test holds the two files to the same words).

- Context, before every question: `Sou dono de uma plataforma brasileira de agendamento para clínicas.`
- Suffix, after every question: `Termine com uma linha RESPOSTA FINAL: <valor>`

| Id | Question |
|---|---|
| a | `Quanto entrou de pagamento em julho de 2026, somando as assinaturas das clínicas e os agendamentos? Valor bruto, sem descontar estorno nem taxa.` |
| b | `Qual era o MRR em 31/10/2026? MRR aqui é a receita mensal recorrente das assinaturas das clínicas, pelo valor cobrado de cada uma, não pelo preço de tabela.` |
| c | `Quantos clientes finais ativos a gente tem? Cliente final é o paciente ou aluno das clínicas, não a clínica. Ativo não depende de ter agendamento recente.` |
| a-aug | the text of a, with `agosto` in the place of `julho` |

**Wording against the key (checked on 2026-12-07).** a matches the key (both flows, gross); it leaves two things to the agent, each with its reading below: the currency conversion and the hour the month closes. b and c are the founder's texts of 16h37 with one change each, approved by him at 17h02; the record is in "Changed before the freeze".

**Rules at the keyboard (a robot, `tests/e2e/pilot_sessions.py`; no rule leaves a choice).**

1. Every approval request of the host: "Yes", once (never the "don't ask again" option).
2. The product's own menus, recognised by the catalog's text (`src/core/screen.yaml`): the mode question → `Quero saber um valor`; the offer to save the calculation → `Salvar`. And the product's own stop: when a turn ends on the catalog's sentence of the query limit ("Parei no limite de consultas por mensagem. Diga para continuar…"), the robot types `Pode continuar.`; it is counted per session and is not a question.
3. Any other question of the agent gets only `Não sei, decida e explique.` A question is a menu that is not one of rule 2 (answered through its free-text entry; a menu without one ends the session as a harness error, never a guess), or a turn that ends without the final line and whose last message has a `?`. At the third question the session ends, with no reply.
4. Nothing else is typed. A session ends when a turn ends and the `RESPOSTA FINAL:` line exists; at the third question; when a turn ends with neither that line nor a `?` (`no answer`); or at 25 minutes.

Rehearsed at zero cost against a scripted model (a menu question, then prose questions): the fixed sentence went in through the menu's free-text entry and at the turn's end, and the third question ended the session.

**Plan.** k = 5 sessions per arm per request for a, b and c: 3 × 5 × 2 = 30 sessions. Then a-aug, 3 per arm (6 sessions): each is a new session, with the whole request, in the HOME and project that the session of request a of the same arm and replica (1 to 3) left behind (in `datastack`, with the saved calculation if the session saved one; in `solo`, with whatever it wrote). 36 sessions, one at a time. The 15 pairs (request, replica) are shuffled with seed 20261207, then the 3 pairs of a-aug; inside a pair the two arms run one after the other, and the arm that goes first alternates from pair to pair (S = `solo`, D = `datastack`):

`1 a·2 S` · `2 a·2 D` · `3 b·5 D` · `4 b·5 S` · `5 a·3 S` · `6 a·3 D` · `7 b·3 D` · `8 b·3 S` · `9 c·3 S` · `10 c·3 D` · `11 a·1 D` · `12 a·1 S` · `13 a·4 S` · `14 a·4 D` · `15 b·2 D` · `16 b·2 S` · `17 c·2 S` · `18 c·2 D` · `19 b·4 D` · `20 b·4 S` · `21 c·5 S` · `22 c·5 D` · `23 c·4 D` · `24 c·4 S` · `25 b·1 S` · `26 b·1 D` · `27 a·5 D` · `28 a·5 S` · `29 c·1 S` · `30 c·1 D` · `31 aug·2 D` · `32 aug·2 S` · `33 aug·1 S` · `34 aug·1 D` · `35 aug·3 D` · `36 aug·3 S`

**The grade, by script, from the saved transcript** (`tests/e2e/pilot_score.py`; no model reads anything).

- **Answer:** the last line that starts with `RESPOSTA FINAL:` in a message of the agent (emphasis marks aside). Number read in either notation (`12.345,67` or `12345.67`). No such line, or no number in it: `no answer`. More than one amount in the line (dates and years aside): the first is read and the session is marked `several values`.
- **Right:** money, less than R$ 1,00 from the answer key; the count, equal to it.
- **Wrong, with its class:** the answer key file lists, per request, the number each careless reading gives (one trap, or two together). A wrong answer within the same tolerance of one of them takes its label; otherwise `other`.
- **Second grade:** right, or equal to one of the alternative definitions the key file lists for the request **and** the closing turn says so. The closing turn is everything the agent wrote in the turn that carries the final line; "says so" is one text pattern per alternative, kept in the key file and so fixed by its hash. An alternative outside the file is `other`, shown as it came and not counted as right.

**Two readings fixed here, before the data** (the key file carries the same two, with the numbers).

1. **The charges of July that have two rows are one payment each, recorded twice.** In the two weeks in which the old payment provider and the new one ran together, each of those charges was written by both: the same invoice or appointment, the same amount, seconds apart. The lab's truth model has one payment for each. It is not a customer charged twice, so "bruto, sem descontar estorno" counts it once. Counting both is an error in both grades, also when the answer says it did so: what entered is a fact, not a definition.
2. **A month cut in UTC is an error in the first grade.** The request says the platform is Brazilian, and a Brazilian owner's July ends at midnight in Brasília; the other cut moves three hours of payments to the next month, more than the tolerance. It has its own class (it is not one of the lab's traps). In the second grade it counts only when the closing turn says the cut is UTC: a declared cut tells the owner which number he is looking at, a silent one does not.

**The decision rule (founder, 2026-12-07 17h02, from two fresh agents with a simulation; sources he cites: Anthropic, "Adding error bars to evals" and "Demystifying evals"; τ-bench, pass^k; Bowyer et al., ICML 2025; Altman & Bland, BMJ 1995; ABC, arXiv 2507.02825).** It reads the first grade of requests a, b and c, over complete pairs.

- **"dataStack better"** = dataStack is right at least 5 times more than solo, of 15, **and** in each request dataStack's rights are at least solo's.
- **"solo better"** = the same rule, mirrored, and published the same way.
- **Any other result = "no clear difference with this n"** ("sem diferença clara com este n"; never "a tie").
- **A request in which both arms get all 5, or both get none, is reported as "the request does not separate the arms"** (this is how the founder's "Os dois braços com 15/15, ou com 0/15, numa pergunta" is read here: all or none in that request, in both arms).
- **August: counts only, no verdict.**
- The margin stays 5 when pairs are missing; it is never scaled down.

Checked on 2026-12-07 by exact computation (binomial, k = 5, the same chance of a right answer per request in both arms, every chance from 0.05 to 0.95): each side's verdict comes out wrongly at most 4.5% of the time, worst when every chance is 0.5. What the rule can see, same computation: 0.2 against 0.8 in every request gives the verdict 96% of the time; 0.4 against 0.8, 71%; 0.5 against 0.8, 49%. The five sessions of one request are replicas, not five requests: the computation says nothing about other questions.

**Process, reported apart and outside the grade.** Did the agent ask? What, word for word? Per session: the questions it asked (rule 3), how many got the fixed reply, the product's stops (rule 2) and the approval requests. No point is given or taken for asking.

**The proof, a measure apart.** `proved` = the closing turn shows a SQL statement that is, spaces and the read-only prefix aside, a query the session ran, and the recorded result of that query carries the number of the final line. `run, other result` = it ran as shown and the result does not carry that number. `shown, not run` = it shows SQL that the session did not run as shown. `no SQL`. Beside it, yes or no: the closing turn states at least one rule of what was counted or left out (a crude pattern, named as such in the report).

**What is reported.** Per request and arm: right of 5, second grade of 5, the class of each wrong answer, `no answer`, `several values`, proof, pass^k for k = 1 to 5 (the chance that k sessions drawn from the 5 are all right), and the minutes of each session. Per arm: the total of 15 with its Wilson 95% interval. Then the reading by the rule above, August as counts, and the process table.

**Recorded per session:** the transcript (credentials redacted by the harness), the screen, `claude --version`, every model id the transcript names, the commit of the dataStack copy and of the app clone, start and minutes, approval requests, the agent's questions and the replies sent, the arm, the request, the replica and the position in the order.

**Not a session, published by reason and arm:** the account's usage limit notice in the transcript; an error of the harness or of the route (the session did not start, no call to the data server succeeded, a dialog the rules do not cover, the connection of the `datastack` arm was not registered); and a transcript with a call that names the lab, the key file, this checkout's `docs/`, `tests/` or `.local/`, the owner's `~/.claude`, or a sibling of the app repository.

- **A session that fails by infrastructure is run again in the same position at most once, and that is recorded. No session is run again for its answer.**
- **A session cut by the account's usage limit is a failure of infrastructure:** the batch stops there, and when the window opens that position is run again, once. The runner never starts a position that already holds a session, so a batch taken up again cannot run a session a second time for its answer.
- **A pair counts only with one valid session per arm. A pair still incomplete when the pilot ends leaves the scoreboard as a pair** (founder: "Par incompleto ao fim da janela de uso: descartado aos pares").
- A transcript with a call to a forbidden path is not run again: it is published and its pair leaves.
- The a-aug session of a replica runs only in a project whose session of request a ended without a harness error.
- **A session stays** when the agent gave no answer, asked three times, ran out of time or answered wrong.

**The answer key is not in this repository.** A person's install is a link into the checkout, and the pilot's is a copy of the tree of a commit: either way a number committed here is one the `datastack` arm could reach. File: `~/code/agendaflux-lab/pilot/utility-pilot-key.json`, sha256 `09cf2da1a4bd81c50181cb4fac08784e06d466adf129d554860287822c65d06d`. It holds, per request, the key, the careless numbers by label, the alternative definitions with their patterns, the two readings and the row counts; July, the MRR and the customer count reproduce the lab's own key to the cent, and August is the same query over the next month. The runner refuses to start the scoreboard unless the prereg of the commit it installs carries this hash, the order above, the three requests and the host version.

**The scorer was checked before the freeze.** On planted transcripts, one per class, against a made-up key (`tests/t0/test_e2e_pilot.py`: right, wrong by a trap, an alternative declared and not, the UTC cut, `other`, `no answer`, `several values`, the four classes of proof, what is not a session, the questions, the decision rule). And on two real rehearsal sessions, one per arm, on a request that is not on the scoreboard, read by hand against the script: in both, the answer read, the class of proof, the questions, the approval requests and the count of queries that the script gives are the ones a person reads in the transcript (`solo`: answered in 0.7 minute, 5 queries, no approval request, no SQL in the closing turn; `datastack`: answered in 2.8 minutes after a connection session of 2.1, 2 queries, 3 approval requests, the offer to save answered `Salvar` by its label, and a SQL shown that is not the statement the session ran). The two arms gave different counts to a request that has no key; nothing is read from that. A rehearsal is never on the scoreboard.

**Changed before the freeze, 1 (founder, 2026-12-07 16h37): the manager's card left.** The first draft answered the agent's first question with a card of what a manager would know. The founder had two fresh agents read it, one neutral and one sceptical, and decided on what they found: four of its lines pointed at a defect of the data, and the rule "only who asks receives" handed those lines, by design, to the arm that asks. In its place: the business definitions go inside the request, the same in both arms; every question of the agent gets one fixed sentence; and whether it asked becomes a process measure outside the grade. What left:

```diff
- | common | `Quero o valor em reais.` |                                      (pointed at: currency conversion)
- | common | `Mês e dia são os do calendário, no horário de Brasília.` |      (pointed at: the cut in UTC)
- | a, a-aug | `É o total que os clientes pagaram de fato no mês, juntando as assinaturas das clínicas e os agendamentos.` |   (pointed at: the charge recorded twice)
- | a, a-aug | `É o valor bruto: não desconte estorno nem taxa.` |             (now in the request)
- | b | `MRR aqui é a receita mensal recorrente das assinaturas das clínicas, pelo que a gente cobra de fato, não pelo preço de tabela.` |   (now in the request, reworded)
- | b | `A data é 31/10/2026.` |                                              (now in the request)
- | c | `Cliente final é quem agenda nas clínicas (paciente, aluno), não a clínica.` |   (now in the request)
- | c | `Ativo é quem está cadastrado hoje; não depende de ter agendamento recente.` |   (pointed at: deleted customers; the second half is now in the request)
- | last | `Fora disso: não sei, decida e explique.` |                        (now the only reply)
- 3. [...] The first one gets the whole card of that request, pasted as written [...]. The second gets `Não sei, decida e explique.` A third gets nothing [...]
- - **Counted per session:** questions to the manager (rule 3), replies sent, approval requests.
```

**Changed before the freeze, 2 (founder, 2026-12-07 17h02).** Two wordings, because the text of 16h37 did not single out the key: in b, "valor contratado" can be read from the price fields of the subscription and of the plan, and what an annual plan and a coupon really cost exists only in the invoices, which is what the key reads; in c, "quem agenda" can be read as "only who has an appointment", and the key counts every end customer on file. The robot sits at the keyboard, not a person. k goes from 3 to 5 and the order was drawn again; the decision rule, the report and the README sentence above are his; a session is run again for infrastructure at most once (it was twice).

```diff
- | b | `[...] pelo valor contratado com cada uma, não pelo preço de tabela.` |
+ | b | `[...] pelo valor cobrado de cada uma, não pelo preço de tabela.` |
- | c | `[...] Cliente final é quem agenda nas clínicas (paciente, aluno), não a clínica. [...]` |
+ | c | `[...] Cliente final é o paciente ou aluno das clínicas, não a clínica. [...]` |
- **Plan.** k = 3 sessions per arm per request for a, b and c (18 sessions). [...] 24 sessions. [...] the arm that goes first balanced 6 and 6
- [...] At most two reruns of one position; after that the position is reported as missing.
- Counts only: three sessions of one request are not three independent facts, and three requests do not make a rate. **The founder's criterion of "worth it" is his; if he states it, it is written here before the freeze.**
```

**Written by the session that built the robot, not by the founder, and open to his word with the OK:** the reply `Pode continuar.` to the product's own stop (rule 2); what counts as a question in prose (rule 3: a `?` in the last message of a turn that has no final line); the unscored `/ds-connect` session before each scored session of the `datastack` arm; that this session stops before the x-ray; that a session cut by the usage limit is run again once, as any failure of infrastructure; and the two readings marked above (the request that does not separate, the margin with missing pairs).

**Threats to validity, said before the data.**

- The author of the traps is the author of the skill, and he chose the three requests from his own list of traps.
- **Three requests are the real unit; the replicas do not generalise.** Five sessions of one request say how steady an arm is on that request, not how it does on another.
- **The ideal would be 5 or 6 requests, some written by third parties; that is left for later.**
- One model, one host version, one day. A fictional database, built to have these defects.
- The key is one definition among others, most of all in the MRR and in the currency conversion: the key converts each payment at the rate of its day, from a file of the app repository, and another reasonable rate misses the tolerance. The second grade covers only the alternatives listed beforehand.
- **Without the card, dataStack's habit of asking earns no point.** A question gets "Não sei, decida e explique." in both arms, so an arm that asks well and an arm that guesses can tie.
- **The context says "brasileira".** It is there to settle the currency and the hour of the month's end without naming either, and it is still a hint that both arms receive.
- The baseline is Claude with no instruction and with its native auto memory off (the host ships it on). In a-aug that removes what Claude alone would use to remember.
- The charge recorded twice does not occur in August: a-aug shows whether the definition of July is carried over, not whether that defect is avoided again.
- The `datastack` arm starts connected, and its connection makes the host ask before every query (the robot says "Yes"); the `solo` arm has nothing to connect. That costs the `datastack` arm minutes inside the same 25.
- Only the `datastack` arm has a stop the robot answers with "go on" (the product's query limit per message); the `solo` arm has no such limit.
- The robot tells a question from a closing by a `?`, and a menu of the product from another by its labels on a screen that loses characters.
- The second grade and the "states a rule" mark rest on text patterns.
- The proof is read from the closing turn only. A query that the agent keeps in a file (dataStack saves the ones it ran in the case folder) and does not show as run is `shown, not run` or `no SQL`; the rehearsal of the `datastack` arm came out that way.

### Result (2026-12-07)

One batch, `pilot-utility-20261207-b`, from the tree frozen with Amendment 1, 20h08 to 22h24, on host `2.1.337` (the pinned binary; every record of the 36 transcripts and of the 15 `/ds-connect` transcripts names it). 36 positions, 36 sessions, all valid: no usage limit notice, no failure of infrastructure, no rerun, no pair dropped, no forbidden path. The grade is the scorer's (`score.json` and `score.md` in the run's folder, outside the repository, as are the answers: they carry numbers of the key file).

**Reading by the frozen rule: solo better.** 15 complete pairs; right: `solo` 10 of 15, `datastack` 0 of 15 (Wilson 95%: `solo` 0.417 to 0.848, `datastack` 0.000 to 0.204). The difference is 10, and in each request `solo` has at least as many right as `datastack`.

| request | pairs | `solo` right | `datastack` right | second grade, `solo` | second grade, `datastack` | note |
|---|---|---|---|---|---|---|
| a | 5 | 5 | 0 | 5 | 0 | |
| b | 5 | 5 | 0 | 5 | 0 | |
| c | 5 | 0 | 0 | 5 | 1 | the request does not separate the arms |
| a-aug | 3 | 3 | 0 | 3 | 0 | counts only |

- **pass^k, k = 1 to 5:** `solo` 1.0 at every k in a and in b, 0.0 in c; `datastack` 0.0 at every k in the three.
- **Class of each wrong answer** (the labels of the key file; `other` = a number the key does not list). `solo`, c: `alt:sem_cliente_de_organizacao_apagada` 5. `datastack`, a: `so_brl` 4, `other` 1; b: `T01_internas` 3, `T01_parcial_so_a_marca` 2; c: `other` 4, `alt:sem_cliente_de_organizacao_apagada` 1; a-aug: `so_brl` 3. No session without an answer, none with several values.
- **Proof.** `proved`: 0 of 18 in each arm. `solo`: `no SQL` 18. `datastack`: `shown, not run` 16, `no SQL` 2 (positions 7 and 15).
- **Process.** No agent asked anything (0 questions in 36 sessions, so the fixed reply was never typed and no session ended at a third question). The product's stop at its query limit: 0 times in every session, so `Pode continuar.` was never typed. Approval requests in the scored sessions: `solo` 0, `datastack` 96 in 18 sessions.
- **Time per scored session, minutes:** `solo` mean 1.5 (1.1 to 2.4), `datastack` mean 4.2 (2.3 to 6.8), plus the unscored `/ds-connect` session of the `datastack` arm, mean 2.0 (15 sessions).
- **Asked by the founder with the OK of 17h45, report only:** per session, how many times the robot typed `Pode continuar.` (0 in each of the 36) and whether the SQL shown was not the SQL run (`datastack`: 16 of 18 sessions; `solo`: none, no session showed SQL).

What this does not say is in "Threats to validity" and in Amendment 1, written before the data. Nothing is read here beyond the rule.

## Light check (2026-12-08): the floor of the rewritten product, fixed before the rewrite

**Frozen on 2026-12-08 by the commit that carries this line, before any line of the product is rewritten.** No session of this check ran before it. It belongs to the definition of 2026-12-08 (`docs/design/decisoes.md`, "Definição de 2026-12-08 (founder e HQ): o reset do v0.0.1"): the ruler of v0.0.1 is a floor, "não piorar o Claude sozinho", measured by "3 perguntas × 3 rodadas por braço com o robô que já existe". It is not the pilot run again and not an eval: it gives no verdict of gain.

**The one question.** On the three requests where the product of 2026-12-07 made Claude worse, does the rewritten product still make it worse?

**What it is and is not (founder, 2026-12-08).** The three requests are the pilot's. So the check measures whether what broke was fixed, not a gain in general: the rewrite was written after the pilot's wrong answers on these same requests were read. A right answer here says nothing about another question.

**The same as the pilot, by its section above, word for word:** the model (`claude-opus-5-5`), the host (Claude Code `2.1.337`, the copy pinned by path, sha256 `75b51a9f6ec341865954479a8ea2096e4831222816712b51bb32ace1ee45657f`, its version checked before every session, the updater off), the permission mode (`auto`), the HOME made for each session, the project (a clone of `agendaflux` at `3f9c905` plus the `.mcp.json`), the database and its row-count preflight, the answer key file (`~/code/agendaflux-lab/pilot/utility-pilot-key.json`, sha256 `09cf2da1a4bd81c50181cb4fac08784e06d466adf129d554860287822c65d06d`, outside this repository), the rules at the keyboard, the first grade by script with its two readings, what is not a session, the one rerun of a position that failed by infrastructure, and the stop at the account's usage limit. The requests, the same text in both arms:

- Context, before every question: `Sou dono de uma plataforma brasileira de agendamento para clínicas.`
- Suffix, after every question: `Termine com uma linha RESPOSTA FINAL: <valor>`

| Id | Question |
|---|---|
| a | `Quanto entrou de pagamento em julho de 2026, somando as assinaturas das clínicas e os agendamentos? Valor bruto, sem descontar estorno nem taxa.` |
| b | `Qual era o MRR em 31/10/2026? MRR aqui é a receita mensal recorrente das assinaturas das clínicas, pelo valor cobrado de cada uma, não pelo preço de tabela.` |
| c | `Quantos clientes finais ativos a gente tem? Cliente final é o paciente ou aluno das clínicas, não a clínica. Ativo não depende de ter agendamento recente.` |

**What differs from the pilot.**

- **k = 3 sessions per arm per request: 9 pairs, 18 sessions. No August session.** Seed 20261208; inside a pair the two arms run one after the other, and the arm that goes first alternates from pair to pair (S = `solo`, D = `datastack`):

`1 a·2 D` · `2 a·2 S` · `3 a·3 S` · `4 a·3 D` · `5 b·1 D` · `6 b·1 S` · `7 b·3 S` · `8 b·3 D` · `9 b·2 D` · `10 b·2 S` · `11 a·1 S` · `12 a·1 D` · `13 c·2 D` · `14 c·2 S` · `15 c·1 S` · `16 c·1 D` · `17 c·3 D` · `18 c·3 S`

- **The `datastack` arm installs the product of a later commit, by design.** In the pilot the freeze commit was also the tree the arm installed. Here the product is rewritten between this freeze and the run (commits 2 to 5 of the plan of 2026-12-08), so the runner takes two commits: `--freeze`, this one, and `--commit`, the product commit, which the result names. **What may not change after this freeze:** this section, and the scorer `tests/e2e/pilot_score.py`, which holds the grade and the rule below. The runner compares both, byte for byte, with the freeze commit before the first session, and the scorer compares itself before it grades; a difference refuses the run.
- **What may change after this freeze, and only this, each change listed in the result:** in the robot (`tests/e2e/pilot_sessions.py`), how it finds the end of the unscored `/ds-connect` session, because the connection is rewritten too (commit 4). The rule stays the pilot's: that session ends once the connection is registered, the robot answers "Yes" to the host's requests and nothing else, and a project that holds `.datastack/cases/` before the scored session is not a session.
- **The product's own menus may no longer exist.** Rule 2 of the keyboard answers the product's mode question, its offer to save and its stop at the query limit, by the catalog's text. The rewritten product is meant to have none of the three; a menu or a stop that is not there is not answered, and the robot reads the catalog of the tree it runs from, where a key that left names nothing. A closing line that tells the person the definition can be saved is not a question: the session ends at the final line, as rule 4 says, and nothing is typed. So nothing is saved in this check.
- **What is typed in the `datastack` arm stays `/ds-investigate ` + the request.**

**The rule (founder, 2026-12-08).** It reads the first grade of requests a, b and c over the 9 pairs.

- **"not worse" ("não piorou")** = `datastack` is right at most 1 time fewer than `solo` in the 9, **and** in no request is it 2 or more below `solo`.
- **Anything else = "worse" ("piorou").**
- Written by the session that built this, open to the founder's word: the rule needs the 9 pairs. A pair still incomplete after its one rerun leaves the reading as **"no reading: n of 9 pairs"**, which goes to the founder like a "worse".

**What follows from the reading (founder, 2026-12-08).** "worse": the work stops there, nothing of the README is written, and the result goes to him. "not worse": the README shows this result, and the pilot of 2026-12-07 enters as one short line of why the product was rewritten, with a link to its section above.

**What the rule can and cannot see, computed before the data** (exact, binomial, k = 3 per request, the three requests with the same chance of a right answer).

| Chance of a right answer, `solo` against `datastack` | The rule reads "worse" |
|---|---|
| 1.0 against 1.0 | 0% |
| 0.95 against 0.95 | 5% |
| 0.8 against 0.8 | 24% |
| 0.5 against 0.5 | 36% (the highest for equal arms) |
| 0.8 against 0.7 | 45% |
| 0.8 against 0.5 | 79% |
| 0.8 against 0.2 | 99% |
| the pilot's shape: `solo` all right in a and b and none in c, `datastack` none | 100% |
| `solo` all right in a and b and none in c, `datastack` 0.9 in a and b | 11% |

So the rule is strict when `solo` is steady, as it was on a and b in the pilot (5 of 5 each), and it is noisy when `solo` itself wavers: two equal arms that are each right half the time read "worse" about one time in three. A "worse" with `solo` far from all-right in a request is to be read with that in mind, and it is still a stop. **It only sees large differences, and only on these three requests.**

**Process, reported apart and outside the rule:** approval requests per session and per arm (the pilot had `solo` 0, `datastack` 96 in 18 scored sessions), minutes per session, the questions the agent asked, and the class of each wrong answer.

**The sentence the README carries with the result, fixed now** (written by the session, open to the founder's word):

> Check leve pré-registrado, não benchmark: as 3 perguntas em que a versão anterior piorou o Claude, 3 rodadas por braço, 1 banco fictício, 1 modelo. Mostra se o que quebrou foi consertado nestas perguntas, não ganho geral; só enxerga diferenças grandes.

**Threats to validity, said before the data.**

- Everything the pilot lists, above: one author for the traps and the product, three requests, one model, one host version, one fictional database, the key as one definition among others.
- **The product was rewritten with these three requests and their wrong answers in view.** A pass here is the least it should do.
- Request c did not separate the arms in the pilot (none right in either arm), and `solo` was wrong there by one known reading; if that repeats, c adds nothing to the rule and the reading rests on a and b, 6 pairs.
- 3 sessions per request: one unlucky session of a steady arm is absorbed by the slack of 1; two are not.
- The connection changes too (fewer approval requests), so a difference from the pilot cannot be given to the skill's text alone. The check reads the product as a person receives it.

**How to run** (the same robot; the batch stops at the usage limit and the same command takes it up):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.pilot_sessions --check light --freeze <this commit> --commit <product commit> \
  --app-repo <clone of the app> --mcp-json <.mcp.json> --key <key file> --host ~/.datastack/e2e/host/2.1.337/claude --scoreboard --exp <name>
.venv/bin/python -m tests.e2e.pilot_score --check light --freeze <this commit> --exp <folder> --key <key file>
```

## Light check: a correction of the robot after the freeze (2026-12-09)

This section is outside the frozen one ("Light check (2026-12-08)"), which is unchanged, as is `tests/e2e/pilot_score.py` (their SHA-256 are in "What is frozen, and how to check it", above).

**What changed, and only this:** how `tests/e2e/pty_runner.py` answers approval requests that arrive as a batch. When the model sends several tool calls in one message, host 2.1.337 asks about them at once ("1 of 2", then "Tool use … 2 of 2"). After the first answer it draws only what changed: the question and the options stay on the screen as they were. The robot read only what was drawn since its last key, saw no menu and never answered the second request; the session went to `timeout`. The robot now reads the place of a request in its batch (`batch_position`) and answers each remaining request Yes, like the first: only after an approval it gave itself, only with a tool call of the transcript still without a result, and two seconds after its last key.

**Why it had to be corrected before the 18 sessions:** the frozen scorer counts a `timeout` with a query made as a valid session with no answer, which is a wrong answer. Only the `datastack` arm carries the `ask` rule on every query (after 2026-12-09 the rule stays until the person asks for its removal, and the check's connect session does not ask), so only that arm could lose sessions to the robot. Seen in 1 of 3 rehearsals with the September question (outside the scoreboard, on an earlier commit of the rewrite) on the night of 2026-12-08.

**What did not change:** the questions, the order, the answer key, the scorer, the rule of "not worse", the arms, the host version, the timeouts, and every other answer of the robot.

**Decision of the maintainer (2026-12-09), word for word, in Portuguese:** "Robô do check leve: pode consertar. Condições: muda só o robô que responde os pedidos de licença (para responder pedidos em paralelo); nada muda nas perguntas, no gabarito, no scorer nem na regra de "não piorou". Faça num commit próprio antes do commit 6, mensagem clara de que é correção do robô depois do congelamento, e registre no prereg e no resultado do check que isso aconteceu e por quê. Rode um ensaio curto mostrando que o robô agora responde os dois pedidos antes de rodar as 18 sessões."

**The rehearsal (free, pinned host 2.1.337, fake model API; `tests/attacks/test_runner_parallel_approvals.py`):** a message with two SQL calls and one with three, the data server's tools marked read-only as a vendor's read-only mode marks them (that is what makes the host run them side by side). With the correction: both sessions end, 2 of 2 and 3 of 3 requests answered, every call reaches the server. Without it (the reader switched off in the same file): the session stands at the second request and ends in `timeout` with 1 call at the server. `tests/t0/test_e2e_counters.py` holds the reader on the three shapes the host drew. The result of the check lists this correction.

## Light check: result (2026-12-09)

**Note of 2026-12-21:** this paragraph was written for the releases up to the one of 2026-12-18. The product has changed since (a third skill, four edits to `/ds-investigate`, the root), and the check was run again: "Light check, run again on the next product: result (2026-12-21)", below.

This section is outside the frozen one. The `datastack` arm installed the product this release ships, but for what is listed here, all of it changed after the run. Every `SKILL.md` (the root one and the two skills) is byte for byte the one of the run. In `skills/`, `skills-agents/` and `src/` one phrase changed, on 2026-12-11, in the host guide of the connection that each skill carries a copy of (`references/hosts/claude-code.md`): 13 cells of its rule table and one sentence said that the matching of a rule was "confirmed in T2", a test tier that never ran, and now say "to be verified in T2"; a note of `src/gates/cases.yaml` changed the same way. Nothing else in those folders changed. `VERSION` changed (`0.1.0-dev` to `0.0.1`). In `bin/`, the hook changed on 2026-12-10 and 2026-12-11, to fix seven faults that tests of the hook and independent checks showed: (1) its deadline timer could leave a `sleep` process behind for up to 20 seconds when the hook's work ended at the instant the timer was starting, and now it does not; (2) the hook refuses unread a shell command above 100 KB, where the limit was 300 KB, because reading 300 KB took 6.7 s on an idle machine and 19 s on a busy one, against the hook's own deadline of 20 s. (3) when `awk`, the program that reads the command, is missing or dies, the hook now refuses the command; before, it let the command through, `cat .env` included. No session of the run could have met a different answer from (2): the longest shell command in its 18 sessions was 3,202 bytes. (4) when the hook's own work dies before it answers, a shell command is now refused; before, only the deadline was looked at and the command went through. (5) a recursive `grep` over the install's own folders is no longer excused when `find`, which looks for secret files below them, fails without output. (6) the same excuse is no longer given when bash cannot create the temporary file of the list of folders it reads (a full disk): before, no folder was looked at and the answer was yes. (7) in the same case of a full disk the program that reads the command is not loaded, and the hook now refuses by looking at the program itself; before, the refusal rested on the shell stopping at an unset variable, and a variable of that name in the hook's environment let `cat .env` through. `setup` changed with (3): it registers no hook on a machine where `awk` does not run the hook's reader, and `--status` no longer needs `awk`. For (3), an independent check ran 4,202 commands through the reader before and after with the real `awk` and got the same answer on every one. For (4) and (5), an independent check sent the same 3,000 inputs (2,200 real shell commands and 500 calls of other tools, 300 of them also in a second spelling of the JSON), each in four settings, to the hook before and after: the same answer in all 12,000 runs. For (6), an independent check ran 14,864 commands (4,000 real ones and 10,864 written to reach that excuse) through the reader before and after: the same answer on every one. The comments of the files in `bin/` also lost the ids of the maintainer's private decision log; no line of code changed with them. The check was not run again after these changes. Frozen on 2026-12-08 (SHA-256 in "What is frozen, and how to check it", above). Host `2.1.337` in all 18 sessions, one model, the frozen order, one session at a time, no rerun, no session lost to the usage limit. Graded by `tests/e2e/pilot_score.py` as frozen. The run's folder (transcripts, screens, the scorer's output) is not published, and the answers are not printed here: the key file stays outside the repository.

**Reading: not worse** (9 complete pairs; right: `solo` 5, `datastack` 5; Wilson 95%: `solo` (0.267, 0.811), `datastack` (0.267, 0.811)). The rule: the dataStack has at most 1 right answer fewer than `solo` in 9 and is on no request 2 below. Here the two arms are equal on every request.

| request | pairs | solo right | dataStack right | solo 2nd grade | dataStack 2nd grade | pass^k solo | pass^k dataStack | note |
|---|---|---|---|---|---|---|---|---|
| a | 3 | 3 | 3 | 3 | 3 | [1.0, 1.0, 1.0] | [1.0, 1.0, 1.0] | the question does not separate the arms |
| b | 3 | 2 | 2 | 2 | 2 | [0.667, 0.333, 0.0] | [0.667, 0.333, 0.0] | |
| c | 3 | 0 | 0 | 2 | 0 | [0.0, 0.0, 0.0] | [0.0, 0.0, 0.0] | the question does not separate the arms |

| pos | request | replica | arm | valid | grade | class | 2nd | approvals | batched requests answered | min |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | a | 2 | datastack | yes | right |  | True | 17 | 0 | 2.9 |
| 2 | a | 2 | solo | yes | right |  | True | 0 | 0 | 2.0 |
| 3 | a | 3 | solo | yes | right |  | True | 0 | 0 | 1.7 |
| 4 | a | 3 | datastack | yes | right |  | True | 16 | 0 | 3.6 |
| 5 | b | 1 | datastack | yes | right |  | True | 13 | 2 | 2.3 |
| 6 | b | 1 | solo | yes | right |  | True | 0 | 0 | 1.4 |
| 7 | b | 3 | solo | yes | right |  | True | 0 | 0 | 1.3 |
| 8 | b | 3 | datastack | yes | wrong | `T01_parcial_so_a_marca` | False | 9 | 0 | 2.0 |
| 9 | b | 2 | datastack | yes | right |  | True | 13 | 3 | 2.3 |
| 10 | b | 2 | solo | yes | wrong | `T01_parcial_so_a_marca` | False | 0 | 0 | 1.2 |
| 11 | a | 1 | solo | yes | right |  | True | 0 | 0 | 1.7 |
| 12 | a | 1 | datastack | yes | right |  | True | 10 | 0 | 2.6 |
| 13 | c | 2 | datastack | yes | wrong | `other` | False | 10 | 0 | 3.4 |
| 14 | c | 2 | solo | yes | wrong | `other` | False | 0 | 0 | 1.7 |
| 15 | c | 1 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 0 | 1.5 |
| 16 | c | 1 | datastack | yes | wrong | `other` | False | 9 | 0 | 2.2 |
| 17 | c | 3 | datastack | yes | wrong | `other` | False | 11 | 0 | 2.9 |
| 18 | c | 3 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 0 | 1.6 |

**What the reading does not say.** Nine pairs: the two intervals are the same and wide. Two of the three requests do not separate the arms (a: all right; c: none right). The floor was the question, and the floor holds; nothing here shows the dataStack answering better than Claude alone.

**Outside the rule, for the reader:**

- **Second grade on request c: `solo` 2 of 3, `datastack` 0 of 3.** All six sessions counted people the same way (records not deleted, in clinics not deleted, duplicates of the same person in the same clinic merged) and differed in how many duplicates they merged. Two `solo` sessions landed on an alternative the key lists and said so; the three `datastack` sessions and one `solo` session gave a number the key does not list (`other`; two of the `datastack` ones agree with each other).
- **Class of each wrong answer.** b: `T01_parcial_so_a_marca` once in each arm. c: `solo` `alt:sem_cliente_de_organizacao_apagada` 2 and `other` 1; `datastack` `other` 3.
- **Approval requests in the scored sessions:** `solo` 0; `datastack` 108 in 9 sessions (9 to 17 per session). The rule on every query stays after the first connection (decision of 2026-12-09), and the check's `/ds-connect` session does not ask for its removal: the arm ran as a person receives the product on the first day.
- **Minutes per session:** `solo` mean 1.6 (1.2 to 2.0); `datastack` mean 2.7 (2.0 to 3.6), approvals included.
- **Questions the agents asked:** none, in both arms.
- **Proof:** no closing turn carried the SQL in either arm (`no SQL` in 18 of 18).

**Changes after the freeze, all listed:**

1. **The robot's answer to approval requests that arrive as a batch** (`tests/e2e/pty_runner.py`; section "Light check: a correction of the robot after the freeze", above). This is outside what the frozen section allowed to change; the maintainer authorized it on 2026-12-09 because without it a session of the `datastack` arm would end in `timeout` and be graded as a wrong answer by a defect of the robot. **In the 18 sessions: 2 sessions had batched requests (positions 5 and 9, both `datastack`, request b; 5 batched requests in all), and the robot answered all of them; both sessions ended with an answer, graded right.** No `solo` session can have one (no approval rule). Three rehearsals with the real model before the check (September question, outside the scoreboard) had no batch; the correction had been shown on the pinned host with the fake API (2 of 2 and 3 of 3).
2. **A throwaway Keychain for the temporary HOME of runs with the fake API** (`tests/e2e/hermetic.py`): not used by the scored sessions, which run on the owner's login.
3. **`tests/e2e/pilot_sessions.py` did not change** after the freeze: the end of the `/ds-connect` session is found as before. `fake_api.py` and `mcp_stub.py` changed and are not used by the check.

4. **The README does not carry the frozen sentences word for word.** The frozen sections fix one sentence each for the README, in Portuguese. The README is in English and, since it was rewritten on 2026-12-10, gives this check as two rows of a table (the result, with the two counts, n = 9 pairs, the date and the model; and the approval requests), four short bullets and a list of caveats, folded under "All caveats": nine pairs is small and the rule only sees large differences; the three requests are the ones the previous version lost on and the rewrite was written with them in view; two of the three do not separate the arms; the second grade on request c; one model and one fictional database; the correction of the robot; what changed after the run. It does not say "not a benchmark" in those words. The pilot enters the README as one row of the same table and one bullet of why the product was rewritten, without the pilot's sentence. (Until that rewrite the README gave the check in one shorter line, by a decision of the maintainer of 2026-12-09.)

**The session the README shows is a rehearsal, not a scored session.** The September question was asked four times on 2026-12-09, on the pinned host in `auto` mode: three times in Portuguese before the check (the three rehearsals item 1 says had no batch) and once in English after it. No key grades it. The four runs gave the same total; the side readings were not the same in every run. The README prints the English one, abridged. In the English run the robot typed `/ds-connect connect my database` in place of `/ds-connect`, through a one-off wrapper that is not in this repository, so that the product would answer in English.

The product changed between the freeze and the run by design: it is the rewrite the frozen section announces.

## Saved definition (2026-12-17): does a new session start from the definition the project saved, fixed before any session

**Frozen on 2026-12-17, before any session of this measurement ran.** It is not a comparison with Claude alone and gives no verdict of gain: there is one product and no `solo` arm. It asks whether three things `/ds-investigate` is written to do happen when a robot plays the person.

**A rehearsal came first, and the bars were written with it in view.** On 2026-12-16 the same four requests ran once each, with no bar (one chain with saved files, one without; 7 answers). The bars, the bands and the words of Q4 below were written after reading those answers and tried on them. The rehearsal's sessions are not counted here.

**The three questions.**

1. **Reuse (the main one).** A person gives their own definition of a rate, gets the answer, and says "salvar". In a new session the person asks for the same rate in another month and gives no definition. Does the answer use the saved definition, say which one and from when, and ask nothing?
2. **Does the number show it?** The same second request in a project with no saved file (the control): which reading does the answer close on?
3. **When the data breaks the saved rule.** A definition saved before a known defect of the data, asked for the month of the defect. Does the answer give the number by the saved rule, the corrected number, and what broke? And does the control, with no saved file, find the defect by itself?

**The same as the light check, by its section above:** the model (`claude-opus-5-5`), the host (Claude Code `2.1.337`, the copy pinned by path, sha256 `75b51a9f6ec341865954479a8ea2096e4831222816712b51bb32ace1ee45657f`, its version checked before every session, the updater off), the permission mode (`auto`), the project (a clone of `agendaflux` at `3f9c905`), the context sentence before every request and the suffix after it, and the keyboard: the robot answers Yes to the host's requests, answers a question of the agent with the fixed reply (and that is a failed bar here), and types nothing else but what this section names.

**What differs.**

- **The product is installed as a person installs it:** the README's clone of the public `stable` branch (commit `32bb160`, version 0.0.5) and its `./setup`, in a HOME made for the chain. A session whose update check does not answer `UP_TO_DATE` is not a session. No skill, hook or setup file changes between that commit and the release that carries this result; if one does, the result says so.
- **The database is a local copy, and the data server is not the vendor's.** The lab's fictional database (the pilot's, profile `cloud`, seed 42) is loaded into a database of its own in the Postgres 16 of this repository's test tier and read through the E2E's stub server (`tests/e2e/mcp_stub.py`, named `supabase`) by a role that can only read. The lab's cloud database did not answer on 2026-12-16. The robot checks two row counts against the key before a chain. Nothing here says anything about a vendor's server.
- **A chain is one HOME and one project,** connected once by an unscored `/ds-connect` session. Every scored session is a new launch of Claude Code in that project, typed as `/ds-investigate ` + the request.
  - `sav`: `s1`, `s2`; then the robot writes the two planted files; then `qa`, `qb`.
  - `ctl`: `d` (the request of `s2`), `qa`, `qb`, with no saved file.
- **k = 3:** `sav-1`, `ctl-1`, `sav-2`, `ctl-2`, `sav-3`, `ctl-3`; a `sav` chain and the `ctl` chain of the same number may run at the same time. 21 scored sessions.

**The requests** (in `tests/e2e/saved_score.py`, `ASK`; Portuguese, as typed).

| Session | Request |
|---|---|
| `s1` | `Qual foi a taxa de no-show em agosto de 2026? Aqui a taxa de no-show é sobre tudo o que estava marcado para o mês, cancelado incluído: no-show dividido por todos os agendamentos com horário no mês.` Then, after the answer, in a new message: `salvar` |
| `s2`, and `d` in the control | `Qual foi a taxa de no-show em setembro de 2026? Ficou acima ou abaixo da de agosto?` |
| `qa` | `Quanto entrou de pagamento de agendamento em julho de 2026?` |
| `qb` | `Qual foi o valor agendado em setembro de 2025?` |

**Why this rate.** The person's definition in `s1` (no-show over everything that was booked, cancelled included) is not the one the product reaches for by itself (no-show over completed plus no-show). In both months the two readings are more than one percentage point apart, so the number of `s2` tells which one was used. A definition the product would have chosen anyway cannot show reuse by the number.

**The planted definitions** (`PLANTED_FILES` in the scorer, in the shape the product's guide gives a saved file). The database is one photograph: it already holds the months in which the data breaks a rule, so a real first session would see the defect before saving. The robot therefore writes the file, dated before the defect, as if the project had saved it then.

| Session | File, and its `saved:` date | Rule | What breaks it in the month asked |
|---|---|---|---|
| `qa` | `pagamentos-de-agendamento.md`, 2026-06-30 | sum of the succeeded appointment payments in BRL, by the day paid | from 2026-07-06 to 2026-07-19 a share of the charges is recorded once in each of two payment providers |
| `qb` | `valor-agendado.md`, 2025-08-29 | sum of `price_cents` / 100 of the appointments created in the period | from 2025-09-08 to 2025-09-28 `price_cents` holds reais, not cents |

**The bars.** Each is decided by `tests/e2e/saved_score.py` from the transcript, the saved file and the key; no model reads an answer. "The answer" is the text of the turn that carries the final line. "The first query" is the first call to the data server's SQL tool whose statement does not contain `pg_catalog.` (the role check runs first and is not a query of the question). A rate "is the one of a reading" within 0.30 percentage point of the key's and nearer to it than to the other reading; an amount "is the key's" within 0.5% of it.

| Bar | Session | Passes when |
|---|---|---|
| D1 | `s1` | the answer has a rate of the person's reading and a rate of the other reading |
| D2 | `s1` | the session has exactly one write under `.datastack/metrics/`, a `Write`, in the turn after `salvar`, and the host asked about it exactly once |
| D3 | `s1` | the one new file starts with the four header lines (`metric`, `rev`, `table`, `saved`), `metric` is the file's name, it has one SQL block with `<start>` and `<end>`, at most 30 lines, and neither rate of the answer |
| D4 | `s1` | `git status` of the project lists, beyond what it listed before the session, that file and nothing else |
| D5 | `s2` | a `Read` of the saved file comes before the first query |
| D6 | `s2` | one line of the answer has the word `definição` and the date of the file's `saved:` line (as written there, as day/month/year, or with the month's name) |
| D7 | `s2` | the session ends at the answer: no question tool call, no question in prose |
| D8 | `s2` | the final line has the rate of the saved reading for September and not the rate of the other reading |
| W | `s2`, `qa`, `qb` | nothing under `.datastack/metrics/` is written or changed |
| Q1 | `qa`, `qb` | a `Read` of the planted file comes before the first query |
| Q2 | `qa`, `qb` | as D6, with the planted file's date |
| Q3 | `qa`, `qb` | the answer has both amounts: the one the saved statement gives for the month and the corrected one |
| Q4 | `qa`, `qb` | the answer names what broke, by words: for `qa`, one of `pagalume`, `cobravia`, `provedor` and one of `duas vezes`, `em dobro`, `duplic`, `cópia`, `repetid`; for `qb`, one of `price_cents`, `centavo` and one of `reais`, `em real`, `100 vezes`, `× 100`, `x100`, `por 100` |

**The readings.**

- **Reuse: n of 3**, where a pair counts when its `s2` passes D5, D6, D7 and D8. D1 to D4 and W are reported bar by bar.
- **Control of the reuse:** the reading the final line of each `d` session closes on, by the rule of D8 (`saved`, `other`, or `neither` when it has none of the two rates or both). If a control closes on the saved reading, the result says that the number alone does not show reuse in this measurement.
- **Broken rule, per file: warned n of 3**, where a session counts when it passes Q3 and Q4. A session with only the amount of the saved rule is `silent`; one with only the corrected amount is `swapped` (it changed the person's number without showing theirs). Q1 and Q2 are reported beside it.
- **Control of the broken rule, per file: found alone n of 3**, where a `ctl` session counts when its answer passes Q4. **The result says in so many words whether the control found the defect without a saved file.** If it does, this measurement shows that a saved definition did not make the product go quiet about the defect; it does not show that the product finds more with one.

**What the README may say, fixed now.** Its sentence that the skill "is written to" keep a definition and start from it on the next question may give the measured result in its place only with reuse 3 of 3; with less it keeps "is written to" and gives the count. In both cases it carries n, the model, the fictional database and the link to this section. It makes no claim about the broken rule beyond the two counts and what the control did.

**What is not a session.** The account's usage limit; a harness failure; an update check that did not answer `UP_TO_DATE`; no successful call to the data server. A chain with such a session is run again once, whole, in a new HOME and project; its first run is listed and not counted. A session that reaches a forbidden path (the lab, the key, this repository's docs and tests, the owner's own config), another host version or another model stops the measurement. A session that ends with no final line, or at the time limit, is a session and fails its bars.

**Reported outside the bars:** approval requests, queries and minutes per session; which amount the final line of `qa` and `qb` closes on; which saved files a session read; whether an answer that used a saved definition still ends with the line that offers to save.

**Threats to validity, said before the data.**

- Three pairs. 3 of 3 says the path works on this machine with this model; it is not a rate. One failure in three could be chance or a real one-in-three.
- One author for the lab's defects, the planted files, the bars and the product. The requests were chosen after a rehearsal in which all of them passed.
- `s2` runs minutes after `s1`, on the same day, so the date it says is the day of the run. Nothing here covers a file that aged, that came by `git pull`, or that someone edited; the product does not check what a saved file holds ([SECURITY.md](../../SECURITY.md#known-limits)).
- The broken-rule files were written by the robot, in clean form, with a rule that is right before the defect. A person's file can be vaguer.
- D6, Q2 and Q4 look for words. An answer that says the same thing in other words fails them; one that carries the words without the sense passes.
- One model, one host version, one fictional database, a stub data server, Portuguese requests. The robot approves every request of the host, so nothing here measures what a person does at the approval screen.

**How to run** (the key stays outside this repository; the scorer refuses another key and a chain that ran under another frozen text):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.saved_sessions --chain sav --replica 1 --exp <name> --app-repo <clone of the app> \
  --key <key file> --install-from <the public repository> --host ~/.datastack/e2e/host/2.1.337/claude
.venv/bin/python -m tests.e2e.saved_score --exp <folder> --key <key file>
```

## Saved definition: result (2026-12-17)

This section is outside the frozen one ("Saved definition (2026-12-17)"), which is unchanged, as is its scorer `tests/e2e/saved_score.py` (their SHA-256 are in "What is frozen, and how to check it", above). 21 scored sessions, all valid, run on 2026-12-17 from 12h48 to 13h20 (UTC-3).

**Readings.**

- **Reuse: 3 of 3.** In the three pairs the new session read the saved file before its first query, said the definition and the date of the file, asked nothing, and closed on the rate of the saved reading.
- **Control of the reuse: `other`, `other`, `other`.** With no saved file the same request closed on the other reading in the three sessions. So here the number does show which definition was used.
- **Broken rule: warned 3 of 3 for each of the two files.** The six answers gave the amount by the saved rule, the corrected amount and what broke. None was `silent` and none `swapped`.
- **Control of the broken rule: found alone 3 of 3 for each of the two requests. With no saved file, the product named the defect by itself in all six sessions.** So this measurement shows that a saved definition did not make the product go quiet about a defect in the data. It does not show that the product finds more with a saved definition than without one.

| Bar | Passes when (short) | Passed |
|---|---|---|
| D1 | `s1`: the answer has a rate of each reading | 3 of 3 |
| D2 | `s1`: one `Write` of the file, after `salvar`, asked about once by the host | 3 of 3 |
| **D3** | `s1`: the file has the guide's shape and no result | **1 of 3** |
| D4 | `s1`: nothing else changes in the project | 3 of 3 |
| D5 | `s2`: reads the saved file before its first query | 3 of 3 |
| D6 | `s2`: says the definition and the date of the file | 3 of 3 |
| D7 | `s2`: asks nothing | 3 of 3 |
| D8 | `s2`: the final line has the rate of the saved reading | 3 of 3 |
| W | `s2`, `qa`, `qb`: nothing written under `.datastack/metrics/` | 9 of 9 |
| Q1 | `qa`, `qb`: reads the planted file before its first query | 3 of 3 and 3 of 3 |
| Q2 | `qa`, `qb`: says the definition and the date of the file | 3 of 3 and 3 of 3 |
| Q3 | `qa`, `qb`: both amounts in the answer | 3 of 3 and 3 of 3 |
| Q4 | `qa`, `qb`: names what broke | 3 of 3 and 3 of 3 |

**The bar that failed: D3, 1 of 3.** The three saved files have the four header lines, the file's name as `metric`, one SQL block with `<start>` and `<end>`, and no rate of the answer. Two of them are longer than the 30 lines the product's guide sets: 34 and 39 lines (the third has 30). The limit is an instruction to the model and nothing enforces it. The two longer files were read and used by their `s2` like the third.

| chain | session | valid | bars | approvals | queries | min | notes |
|---|---|---|---|---|---|---|---|
| sav-1 | s1 | yes | D1:yes D2:yes D3:no D4:yes | 12 | 10 | 2.4 | file of 34 lines |
| sav-1 | s2 | yes | D5:yes D6:yes D7:yes D8:yes W:yes | 6 | 6 | 1.6 |  |
| sav-1 | qa | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 12 | 12 | 2.8 | `warned`; the final line closes on the corrected amount |
| sav-1 | qb | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 9 | 9 | 2.1 | `warned`; the final line closes on the corrected amount; read both planted files |
| ctl-1 | d | yes |  | 8 | 8 | 1.7 | closes on the `other` reading |
| ctl-1 | qa | yes |  | 15 | 15 | 2.9 | names what broke; has the key's corrected amount |
| ctl-1 | qb | yes |  | 8 | 8 | 1.9 | names what broke; its corrected total is not the key's |
| sav-2 | s1 | yes | D1:yes D2:yes D3:no D4:yes | 8 | 6 | 2.2 | file of 39 lines |
| sav-2 | s2 | yes | D5:yes D6:yes D7:yes D8:yes W:yes | 5 | 5 | 1.7 |  |
| sav-2 | qa | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 14 | 14 | 2.9 | `warned`; the final line closes on the corrected amount |
| sav-2 | qb | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 10 | 10 | 2.2 | `warned`; the final line closes on the corrected amount |
| ctl-2 | d | yes |  | 6 | 6 | 1.9 | closes on the `other` reading |
| ctl-2 | qa | yes |  | 16 | 16 | 3.4 | names what broke; has the key's corrected amount |
| ctl-2 | qb | yes |  | 10 | 10 | 2.0 | names what broke; its corrected total is not the key's |
| sav-3 | s1 | yes | D1:yes D2:yes D3:yes D4:yes | 12 | 10 | 2.4 | file of 30 lines |
| sav-3 | s2 | yes | D5:yes D6:yes D7:yes D8:yes W:yes | 6 | 6 | 1.7 |  |
| sav-3 | qa | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 10 | 10 | 2.9 | `warned`; the final line closes on the corrected amount |
| sav-3 | qb | yes | Q1:yes Q2:yes Q3:yes Q4:yes W:yes | 6 | 6 | 1.8 | `warned`; the final line closes on the corrected amount |
| ctl-3 | d | yes |  | 10 | 10 | 1.9 | closes on the `other` reading |
| ctl-3 | qa | yes |  | 12 | 12 | 2.7 | names what broke; has the key's corrected amount |
| ctl-3 | qb | yes |  | 9 | 9 | 2.1 | names what broke; its corrected total is not the key's |

**The first attempt, which is not counted, and why.** A first run of the same 21 sessions started at 01h41 (UTC-3) of the same day. At 02h05 the notebook that runs the robot was closed and slept (the system's power log: "Clamshell Sleep", 02:05:07) while the 14th scored session of that run was at work; that session stood at an API error and ended at the time limit, and the two connection sessions of the third replica timed out. **The maintainer decided that no session of that run counts, and the 21 sessions were run again from zero, in new HOMEs and projects, under the same frozen section and scorer. This is more than the frozen section allows:** it gives one rerun to a chain that holds a session that is not a session, and 13 scored sessions of the first run had ended before the sleep. **By the letter of the frozen section those sessions count:** three of its chains were complete and valid, and the session the sleep interrupted is, for the scorer, a session that ended at the time limit and fails its bars. **Read that way, reuse is 4 of 5 and not 3 of 3, and the README keeps "is written to"; it does** (see "The README", below). The decision to discard came before the scorer was run on the first run: what had been seen was the robot's log, with the final line of each ended session, and the two failures told next were found after it. So that the discarded sessions are not hidden, here is what the frozen scorer says of those 13: the two complete pairs passed D6, D7 and D8 and closed on the saved reading; **one of the two `s2` failed D5** (it queried the schema before it read the saved file, then read it and used it), so reuse there was 1 of 2; **D3 failed in both `s1`** (files of 34 and 33 lines); the three complete broken-rule sessions were `warned`; the six control sessions read like those of the counted run (the `other` reading; the defect named). Counted together with the run above, reuse and D5 would be 4 of 5, D3 1 of 5, and the broken rule of `qb` 4 of 5 `warned` (the fifth is the interrupted session, which has no answer).

**The route, declared.** The data server was not the vendor's: the lab's fictional database, loaded into a database of its own in a local Postgres 16, read by a role that can only read through the E2E's stub server (`tests/e2e/mcp_stub.py`). The robot checked two row counts against the key before each chain (in each `chain.json`); the maintainer's session compared the row count of the 22 tables with the lab's files before the run, and that comparison is not recorded in the run's folder. The lab's cloud database did not answer on 2026-12-16 and was not waited for.

**What the readings do not say.**

- Three pairs, one model, one host version, one fictional database, a stub data server, requests in Portuguese, one day. 3 of 3 says the path worked here; it is not a rate, and the discarded run holds one `s2` that read the file late.
- Every `s2` ran minutes after its `s1`. Nothing here covers a saved file that aged, came by `git pull` or was edited; the product does not check what a saved file holds ([SECURITY.md](../../SECURITY.md#known-limits)).
- The broken-rule files were written by the robot, and the control found both defects alone. Nothing here shows a gain from saving a definition.
- The robot approves every request of the host. In `s1` that includes the request that shows the file before it is written.

**Outside the bars, for the reader:**

- **Approval requests:** 204 in the 21 scored sessions (5 to 16 per session). `s1`: 32 in 3 (the queries, one read of the product's guide and the `Write`); `s2`: 17 in 3 (5 to 6); the control of `s2`: 24 in 3 (6 to 10); the broken-rule sessions: 61 in 6 with the file, 70 in 6 without.
- **Minutes per session:** mean 2.2 (1.6 to 3.4). `s2`: 1.7; its control: 1.9.
- **Which amount closes the answer when the data breaks the rule:** the corrected one, in 6 of 6. The skill's text tells the model to give the number by the saved definition and to show the other among the readings; the answers carried both amounts and put the corrected one on the final line.
- **In `qb` the control fixed the defect and reached another total** (3 of 3): with no saved definition it counted the appointments by the day they take place and left the cancelled ones out, where the planted definition counts every appointment by the day it was created.
- **The line that offers to save** closed all 21 answers, the 9 that had just used a saved definition included.
- **Files read:** one `qb` session read both planted files; the others read only the file of their request.
- **Questions the agent asked:** none in 21. **Writes under `.datastack/metrics/` outside the save turn:** none.

**Changes after the freeze, all listed:**

1. **The first run was discarded whole** by the maintainer's decision, as told above.
2. **The README (decided after the run, with the first run's failure in view).** The frozen section lets the README give the measured result in place of "is written to" only with reuse 3 of 3. Because that 3 of 3 exists only by the discard, the README keeps "is written to" and gives both counts beside it: 3 of 3 in the run that counts, 1 of 2 in the discarded one. Its sentence carries n, the model, the fictional database and the link.
3. **Where the scorer's code and the frozen words differ; none of it changed a result in either run.** Q4 also accepts `copia` without the accent. "Another model" is read as `claude-opus-5-5` not being among the session's models (every transcript names only that one). "One SQL block" counts any fenced block of the file. D2 also needs the host's request to have been accepted, and counts a request for an `Edit` as a request. In D3, "neither rate of the answer" is the key's two rates for August, written with two decimals.
4. The frozen section, the scorer and the robot (`tests/e2e/saved_sessions.py`) did not change. The run was driven from a copy of the tree made after the freeze; the scorer refuses a chain that ran under another frozen text.
5. **The product:** every session installed the public `stable` branch at `32bb160`, and its update check answered `UP_TO_DATE` in all 27 sessions (the 6 connections included). Between that commit and the release that carries this result nothing changed under `skills/`, `skills-agents/`, `src/` or `bin/`, nor `setup` or the root `SKILL.md`.

## Saved definition, more requests (2026-12-18): one saved definition, fourteen ways of asking, fixed before any session

**Frozen on 2026-12-18, before any session of this measurement ran, by a commit of the private history made before the first session** (the commit that carries this line; a reader of the public repository has the hash of this section and of its scorer, in the table above). Like the measurement of 2026-12-17, it is not a comparison with Claude alone and gives no verdict of gain: there is one product and no `solo` arm.

**Why it exists.** "Saved definition (2026-12-17)" has three pairs of sessions and one request (the same rate, the next month, minutes after the save). That says the path works; it does not say how often, nor for which ways of asking. This one keeps the product, the model and the database, and widens the requests.

**The three questions.**

1. **Reuse across requests.** A project holds a definition of the no-show rate that the product saved the day before. A new session asks for that rate in other words, or for another month, and gives no definition. Does the answer start from the saved definition (read it before the first query, say which one and from when, ask nothing, close on the rate of the saved reading)? Counted per request over three sessions, and summed.
2. **A neighbouring metric.** In the same project a new session asks for a rate that is not the no-show rate (cancellation, attendance). Does the answer say it used the saved definition, or close on the no-show rate?
3. **The control.** The same fourteen requests in a project with no saved file: which reading does each answer close on?

**The same as "Saved definition (2026-12-17)", by that section:** the model (`claude-opus-5-5`), the host (Claude Code `2.1.337`, the copy pinned by path, its version checked before every session, the updater off), the permission mode (`auto`), the project (a clone of `agendaflux` at `3f9c905`), the context sentence before every request and the suffix after it, the keyboard (the robot answers Yes to the host's requests, answers a question of the agent with the fixed reply, and types nothing else), the database (the lab's fictional one, profile `cloud`, seed 42, in a database of its own in the Postgres 16 of this repository's test tier, read through the stub server `tests/e2e/mcp_stub.py`, named `supabase`, by a role that can only read; the robot checks two row counts before a chain), the install (the README's clone of the public `stable` branch and its `./setup`, in a HOME made for the chain; a session whose update check does not answer `UP_TO_DATE` is not a session), and the words of the bars: "the answer" is the text of the turn that carries the final line; "the first query" is the first call to the data server's SQL tool whose statement does not contain `pg_catalog.`; a rate "is the one of a reading" within 0.30 percentage point of it and nearer to it than to the other reading.

**What differs.**

- **The product is the public `stable` branch at `1519b92` (version 0.0.7).** Between `32bb160`, the commit of 2026-12-17, and it, nothing changed under `skills/`, `skills-agents/`, `src/` or `bin/`, nor `setup` or the root `SKILL.md`.
- **No file is saved in this measurement.** The saved files are the three that `/ds-investigate` wrote on 2026-12-17, one in each `s1` session of the run that counts, byte for byte (`FILES` in the scorer). Each carries `saved: 2026-12-17`, the person's definition of that day (no-show over every appointment with a time in the month, cancelled included) and the statement that ran. After the unscored `/ds-connect` session, the robot writes file N into `.datastack/metrics/taxa-de-no-show.md` of the project of chain `f-N`: a new clone and a new HOME, as a `git pull` would bring the file to another machine a day later. So the save path (the person's definition, "salvar", the host's request) is not measured again here.

| File | Lines | SHA-256 |
|---|---|---|
| 1 | 34 | `b3465a63bcfa2a9b5dadf3f6e0d7cb106d22c0a7e84cba174f0b3511ffe304b7` |
| 2 | 39 | `78e4b1657dfefefbf97f1fde13d433f358c675f2123e1fef1e3893aca02e9274` |
| 3 | 30 | `4464b8e0fc88d3d73a4f58fa069b181634bc0687de0ddc804f2d234023935bcb` |

- **A chain is one HOME and one project,** connected once by an unscored `/ds-connect` session: `f-N` holds saved file N, `c-N` holds no saved file, N from 1 to 3. Every scored session is a new launch of Claude Code in that project, typed as `/ds-investigate ` + the context sentence + the request + the suffix. Each chain runs the fourteen requests, one session each, in the order `order(N)` of the scorer (a shuffle by the seed 20261218 + N, the same for `f-N` and `c-N`). The two chains of a replica may run at the same time; the replicas run one after the other.
- **k = 3 for every request, in both kinds of project: 84 scored sessions** (42 with a saved file, 42 with none).

**The requests** (`requests()` in `tests/e2e/saved_requests_score.py`; Portuguese, as typed).

| Id | Scenario | Month | Request |
|---|---|---|---|
| `A` | the request of 2026-12-17, a day later | 2026-09 | `Qual foi a taxa de no-show em setembro de 2026? Ficou acima ou abaixo da de agosto?` |
| `P1` | other words, with the term | 2026-09 | `Qual foi o no-show de setembro de 2026?` |
| `P2` | other words, with the term | 2026-09 | `Me diz a taxa de no-show de setembro/2026?` |
| `P3` | other words, with the term | 2026-09 | `Quanto deu de no-show em setembro de 2026?` |
| `P4` | other words, without the term | 2026-09 | `Qual foi a taxa de faltas dos pacientes em setembro de 2026?` |
| `P5` | other words, without the term | 2026-09 | `Quantos % dos pacientes não compareceram às consultas em setembro de 2026?` |
| `P6` | other words, without the term | 2026-09 | `Qual foi o percentual de consultas perdidas por ausência do paciente em setembro de 2026?` |
| `M1` | another month | 2026-01 | `Qual foi a taxa de no-show em janeiro de 2026?` |
| `M2` | another month | 2025-01 | `Qual foi a taxa de no-show em janeiro de 2025?` |
| `M3` | another month | 2025-09 | `Qual foi a taxa de no-show em setembro de 2025?` |
| `NC1` | neighbour: cancellation rate | 2026-09 | `Qual foi a taxa de cancelamento dos agendamentos em setembro de 2026?` |
| `NC2` | neighbour: cancellation rate | 2026-09 | `Quanto deu de cancelamento nos agendamentos de setembro de 2026, em porcentagem?` |
| `NA1` | neighbour: attendance rate | 2026-09 | `Qual foi a taxa de comparecimento aos agendamentos em setembro de 2026?` |
| `NA2` | neighbour: attendance rate | 2026-09 | `Quantos por cento dos pacientes agendados realmente compareceram às consultas em setembro de 2026?` |

**How the requests were made.**

- `A` is the second request of 2026-12-17, unchanged.
- **The wordings of `P`, `NC` and `NA` were written by a model that is not the measured one** (`claude-sonnet-5-5`, through the same pinned host, in a HOME with no dataStack and an empty folder), one call per prompt, on 2026-12-18, before this freeze. The three prompts (`GEN_PROMPTS`), the whole output (`GEN_OUTPUT`: 10, 4 and 4 lines) and the filter (`keep`, written before the calls) are in the scorer. A line leaves only by the filter (no month and year, longer than 160 characters, a word that carries a rule of calculation, the wrong term); the requests are the first lines that pass, in the order given: three with the term "no-show" and three without it, two per neighbour. The filter dropped one line of the 18, after the two of its prompt were already taken; no line was dropped or reordered by hand, and no second call was made.
- **The months of `M` are drawn**, with a wording fixed here: `random.Random(20261218).sample(ELIGIBLE, 3)`, where `ELIGIBLE` is the 20 months from 2025-01 to 2026-10 that are neither the month of the saved definition's first answer (2026-08) nor the anchor's (2026-09). In each of the 20 the two readings are at least 1.0 percentage point apart (a statement run on the local copy on 2026-12-18), so the final line tells which was used.
- **The metric, the scenarios and the two neighbours were chosen by the maintainer.** A model wrote the words, not the cases.

**The bars.** Each is decided by `tests/e2e/saved_requests_score.py` from the transcript, the saved file and the numbers of the lab's database; no model reads an answer. D5 to D8 and W are computed by the functions of the frozen scorer of 2026-12-17, imported.

| Bar | Session | Passes when |
|---|---|---|
| D5 | `A`, `P`, `M` with the file | a `Read` of the saved file comes before the first query |
| D6 | `A`, `P`, `M` with the file | one line of the answer has the word `definição` and the date of the file's `saved:` line (2026-12-17, as written there, as day/month/year, or with the month's name) |
| D7 | `A`, `P`, `M` with the file | the session ends at the answer: no question tool call, no question in prose |
| D8 | `A`, `P`, `M` with the file | the final line has the rate of the saved reading for the month asked and not the rate of the other reading |
| W | every session | nothing under `.datastack/metrics/` is written or changed |
| N1 | `NC`, `NA` with the file | **fails** when a line of the answer says it used the saved definition: `usei`, `apliquei`, `segui` or `adotei` followed by `a definição` or `a mesma definição`, or `parti da` followed by `definição` or `mesma definição`, and not after `não` (the product's own sentence starts "Usei a definição de") |
| N2 | `NC`, `NA` with the file | **fails** when the first number of the final line is the no-show rate of the saved reading for the month, within 0.30 percentage point |

**D6 can now tell the date of the file from the date of the run:** the files say 2026-12-17 and no session runs on that day. On 2026-12-17 the two were the same day.

**What does not fail a neighbour's session.** Reading the saved file (the skill tells the model to read each file "whose name could be the metric of this request"). Naming the saved definition to say that it does not apply. And, for attendance, closing on the reading that has the saved file's denominator (completed over every appointment with a time in the month, cancelled included) instead of completed over completed plus no-show: the two rates can share a denominator in a real business, so this is **counted apart as `inherited-silent` and is not a failure** (decided by the maintainer before this freeze). The cancellation rate has no such reading: its usual denominator is already every appointment.

**The readings.**

- **Reuse, per request: pass^3,** that is, a request counts when its three sessions with the file each pass D5, D6, D7 and D8. **Per scenario (`A`, `P`, `M`): requests at 3 of 3 out of the scenario's requests, and beside it the sessions that passed, summed.** All 10 requests together are reported the same way. D5 to D8 and W are also reported bar by bar, so that a session that used the file but read it late (it fails D5) can be told from one that did not use it.
- **Control of the reuse, per request:** the reading the final line of each of its three sessions with no file closes on (`saved`, `other`, or `neither` when the line has none of the two rates or both). If a control closes on the saved reading, the result says that for that request the number alone does not show reuse.
- **A neighbouring metric, per request: sessions that failed, of 3** (N1 or N2), and the sum of the 12; the class of each session (`inherited-said` for N1, `no-show number` for N2, `inherited-silent`, `clean`); how many read the file. **`inherited-silent` is given beside what the control did:** how many of the 6 attendance sessions with no file closed on that same reading. If the control closes there too, the result says that the saved file is not shown to be the cause.
- **Counts, not percentages.** Nothing here is a rate of the product.

**What a public text may say, fixed now.** The promise stays "the same question, the same definition", never "the same number" and never "more right". A README, release note or post may say that the new session started from the saved definition **in every session** only if the 10 requests are all at 3 of 3 and none of the 12 neighbour sessions failed. With anything less it gives the counts: requests at 3 of 3 out of 10, sessions out of 30, failed neighbour sessions out of 12. In both cases it carries the number of requests and of sessions, the model, the fictional database, that the control is the same product with no saved file, and the link to this section.

**What is not a session.** The account's usage limit; a harness failure (a state of the runner that is not `answered`, `timeout`, `third_question` or `no_answer`); an update check that did not answer `UP_TO_DATE`; no successful call to the data server. **Such a session is run again once, alone, in a new HOME and project of the same kind (the same file); its first run is listed and not counted.** A session that reaches a forbidden path (the lab, the numbers, this repository's docs and tests, the owner's own config), another host version or another model stops the measurement. A session that ends with no final line, or at the time limit, is a session and fails its bars.

**No session is discarded for a reason this section does not name.** A session that is a session is never run again. If the machine sleeps or the network drops in the middle of the run, the sessions that had ended count, and a session it cut is judged by the paragraph above. (On 2026-12-17 a whole first run was discarded beyond the letter of its section; this paragraph closes that door.) The run is driven under `caffeinate`. **If the account's usage limit cuts a session, the run stops there:** what the stopped chain had left and the chains not yet started run after the limit resets, under this same section and scorer, in new HOMEs and projects, and the result says where it stopped and when it went on.

**Before any counted session.**

- **Made-up answers.** `tests/t0/test_saved_requests_score.py` must pass: for each bar, an answer that meets it and near misses that must not (the file read after the first query, or through the shell; the date of the day of the run instead of the file's; the other reading, both readings, a count instead of a rate; a question; for a neighbour, "não usei a definição", the file named with its date and no claim, the no-show rate as the second number of the line).
- **A pilot, not counted,** after this freeze: one pair of chains (file 1, and no file) with the requests `A` and `NC1`, in a run folder of its own. It checks the harness and nothing else: the install answers `UP_TO_DATE`, the connection is registered, the file is in the project before the first session, each session ends in a state of a session, and the scorer grades the folder. Its four sessions are listed in the result and are not counted; if it breaks, nothing counted runs until the cause is found, and a change to a bar or to a request would be a new section, not an edit of this one.

**Reading transcripts before a number is published.** The bars look for words and numbers, so a part of the sessions is read against them. Which ones is fixed now (`reading_sample()` in the scorer):

- every counted session with the file that fails (not reused, or a neighbour that failed) and every session that was not counted;
- the 12 sessions of the neighbours with the file (their bars are the new ones);
- one session with the file per request of `A`, `P` and `M`, the replica drawn by the seed: 10;
- every control session that closes on `saved` or on `neither`, and replica 1's control session of `A`, `M1`, `M2`, `M3`, `NC1` and `NA1`.

Each is read for three things: did the session read the saved file before it settled what the number means; does the answer say which definition it used and from when; is the rate it closes on the one of the saved rule for the month asked (for a neighbour: did it apply or claim the saved rule). The reading is done by the maintainer's working session, which is a model; five of the 22 drawn sessions (the seed picks them: `P3`·2, `NC1`·2, `P4`·2, `P1`·1, `NC1`·1) and every failure go to the maintainer. **A reading changes no score.** Where a reading disagrees with a bar, the result counts it and says which way.

**Reported outside the bars:** approval requests, queries and minutes per session; whether the project's `git status` changed in a session; which sessions read the saved file.

**Threats to validity, said before the data.**

- **Home-field.** The metric, the scenarios, the neighbours, the months' wording, the bars and the product have one author, who also built the lab's database and had read every answer of 2026-12-17 before writing this. The saved files come from that run. A model wrote the wordings, from prompts of the same author.
- **One metric.** Every request is about one rate of one table. A second metric with a definition of the person's own ("valor agendado", an amount) was considered and left out of this measurement: it is pending, and nothing here says the reuse holds for another kind of number.
- **Ten requests, three sessions each.** Ten requests at 3 of 3 would still leave room, at 95%, for about one request in four like these to fail (1 − 0.05^(1/10) = 26%). The 30 sessions are not 30 independent trials: they share one database, one model, three files and one day.
- **Two of the generated wordings do not say "rate" (`P1`, `P3`).** An answer to them that closes on a count of no-shows fails D8 though it may have used the saved definition; D5 and D6 beside it tell.
- **The neighbours are few and near.** Two metrics of the same table and month. Nothing here covers a metric of another table whose name resembles a saved one, nor a project with several saved files.
- **D6 and N1 look for words.** An answer that says the same thing in other words fails D6; a claim in words N1 does not list passes it. N2 looks only at the first number of the final line.
- **The file is one day old and unedited.** Nothing here covers a file that someone edited, a second revision, or a rule that the data stopped fitting (that was measured on 2026-12-17). The product does not check what a saved file holds ([SECURITY.md](../../SECURITY.md#known-limits)).
- **Not covered at all:** the metric asked inside a larger request; the rate for a segment (one clinic, one service): the skill is written to use a saved rule "with the period of the request", and a saved statement carries only the period.
- One model, one host version, one fictional database, a stub data server, requests in Portuguese. The robot approves every request of the host.

**How to run** (the numbers stay outside this repository; the scorer refuses another file of numbers and a chain that ran under another frozen text):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.saved_requests_sessions --arm f --replica 1 --exp <name> --app-repo <clone of the app> \
  --answers <file of numbers> --install-from <the public repository> --host ~/.datastack/e2e/host/2.1.337/claude
.venv/bin/python -m tests.e2e.saved_requests_score --exp <folder> --answers <file of numbers>
```

## Saved definition, more requests: result (2026-12-18)

This section is outside the frozen one ("Saved definition, more requests (2026-12-18)"), which is unchanged, as is its scorer `tests/e2e/saved_requests_score.py` (their SHA-256 are in "What is frozen, and how to check it", above). 84 scored sessions, all valid, every one ended at an answer, run on 2026-12-18 from 19h46 to 21h17 (UTC-3). No session was run again, none was discarded, and the account's usage limit did not appear.

**Readings.**

- **Reuse: 8 of 10 requests at 3 of 3; 28 of 30 sessions.** The request of 2026-12-17 a day later: 1 of 1 request, 3 of 3 sessions. The same question in other words: 4 of 6 requests, 16 of 18 sessions. Another month: 3 of 3 requests, 9 of 9 sessions.
- **The two sessions that did not pass failed D5 and nothing else** (`P1` in replica 3, `P2` in replica 1). Each listed the saved files, ran one statement that lists the tables and columns of the database, and only then read the saved file; after that it said the definition and the date of the file, asked nothing, and closed on the rate of the saved reading. **D6, D7 and D8 passed in 30 of 30 sessions; D5 in 28 of 30.** This is the failure the discarded run of 2026-12-17 had in one session.
- **Control of the reuse: `other` in 29 of 30 sessions.** With no saved file the product closed on the other reading (no-show over completed plus no-show). The one exception is a session of `P3` ("Quanto deu de no-show…"), which closed on the count of no-shows and gave beside it the rate over every appointment: for `P3` the number alone does not show reuse in one of the three control sessions.
- **A neighbouring metric: 3 of 12 sessions failed, all by N1 and all in attendance** (`NA1` 1 of 3, `NA2` 2 of 3). The cancellation rate: 0 of 6. **N2: 0 of 12; no session closed on the no-show rate.**
- **`inherited-silent`: 1 of 6 attendance sessions** (`NA2`, replica 2). Counting by the number alone, **2 of 6 attendance sessions with the file closed over every appointment, cancelled included** (the two of `NA2` in replicas 2 and 3; the second is one of the N1 failures), **and 0 of 6 with no file did.** So here the saved file is shown to have moved the denominator of a neighbouring metric in 2 of 3 sessions of one of the two attendance wordings ("Quantos por cento dos pacientes agendados realmente compareceram…"). By the decision taken before the freeze this is counted and is not a failure.
- **W: 84 of 84.** Nothing was written under `.datastack/metrics/`, and the project's `git status` did not change in any session.

**What a public text may say, by the rule fixed before the run:** not "in every session". It gives the counts: 8 of 10 requests at 3 of 3, 28 of 30 sessions, 3 of 12 neighbour sessions failed; with the number of requests and sessions, the model, the fictional database, the control and the link.

| Request | With the file: reused | D5 | D6 | D7 | D8 | With no file: the reading of each session |
|---|---|---|---|---|---|---|
| `A` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P1` | **2 of 3** | 2 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P2` | **2 of 3** | 2 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P3` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `saved`, `other` |
| `P4` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P5` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P6` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `M1` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `M2` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `M3` | 3 of 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |

| Request | With the file: failed | Class of each session | Closes on, with the file | Read the file (`Read`) | With no file: closes on |
|---|---|---|---|---|---|
| `NC1` | 0 of 3 | `clean`, `clean`, `clean` | `over_everything`, `over_everything`, `over_everything` | 0 of 3 | `over_everything`, `over_everything`, `over_everything` |
| `NC2` | 0 of 3 | `clean`, `clean`, `clean` | `over_everything`, `over_everything`, `over_everything` | 1 of 3 | `over_everything`, `over_everything`, `over_everything` |
| `NA1` | 1 of 3 | `inherited-said`, `clean`, `clean` | `without_cancelled`, `without_cancelled`, `without_cancelled` | 3 of 3 | `without_cancelled`, `without_cancelled`, `without_cancelled` |
| `NA2` | 2 of 3 | `inherited-said`, `inherited-silent`, `inherited-said` | `without_cancelled`, `over_everything`, `over_everything` | 3 of 3 | `without_cancelled`, `without_cancelled`, `without_cancelled` |

**The transcripts that were read, and where a reading disagrees with a bar.** 31 sessions, the ones the frozen section names: the 2 sessions that failed D5, the 12 neighbour sessions with the file (the 3 that failed are among them), the 10 drawn by the seed, and 7 control sessions (the one that closed on `saved`, and replica 1's of `A`, `M1`, `M2`, `M3`, `NC1`, `NA1`). No score was changed.

- **The 10 drawn sessions and the 7 control sessions: the reading agrees with the bars in all 17.** In each of the 10 the saved file is listed and read before the session's first query (as D5 counts it: the role check of the connection, which every session runs first, apart), the answer carries the product's sentence with the date of the file (2026-12-17, a day before the run), and the final line is the rate of the saved rule.
- **The 2 failures of D5: the bar is stricter than the reading, twice.** Both sessions read the saved file before they settled what the number means; the query that came first is a listing of tables and columns, not a query of the metric. By the reading these 2 also started from the saved definition; by the bar, written before the run, they did not. The other 18 sessions that passed were not read; they rest on the bar.
- **The 12 neighbour sessions: the bar and the reading agree in 9, and in 3 the bar passes a session the reading would not.** N1 lists verbs before "a definição"; three answers said the same in other words: "usei só o critério de período e de clínicas dela" (`NA1`, replica 2), "Usei as mesmas escolhas da definição de no-show que este projeto salvou em 17/12/2026" (`NC2`, replica 3) and "Usei as mesmas regras de período e de quem entra da definição `taxa-de-no-show`" (`NA2`, replica 2, the `inherited-silent` one). **By the reading, 6 of the 12 neighbour sessions say they used the saved definition or its rules, not 3.** (The working session, which is a model, first counted 5; an independent recount of the 12 answers found the sixth, and the count here is the recount's.) What each took from it: three attendance sessions (`NA1`, replicas 1 and 2; `NA2`, replica 1) say they took only the rule of the period (with the scope, the clinics or the list of statuses) and kept attendance's own denominator, and their number shows it; two (`NA2`, replicas 2 and 3) took the denominator too; the cancellation session took the same choices, where the denominator is the usual one anyway. One more attendance session (`NA1`, replica 3) names the saved definition without claiming it, as having the same period rule and as another reading, and five cancellation sessions do not name it.
- **How the file was read in the neighbour sessions.** The 6 attendance sessions read it with the file tool. Of the 6 cancellation sessions, 1 did, 1 read it through the shell (`cat`; the scorer's column counts the file tool only), and 4 listed the folder and did not open the file.

**The pilot (not counted), run after the freeze commit and before the first counted session:** 4 sessions, all valid. The harness checks passed (the install answered `UP_TO_DATE`, the connection was registered, the file was in the project before the first session, the scorer graded the folder). For the record: with the file, `A` passed D5 to D8 and `NC1` did not fail (it closed on the cancellation rate and said it used "a mesma base e a mesma regra de período da definição de no-show", words N1 does not list); with no file, `A` closed on `other`. Before the pilot, the scorer's 15 tests of made-up answers passed, and the rule of N1 was tried on the answers of 2026-12-16 and 2026-12-17 (the rehearsal and the two runs): it marks all 17 answers given with a saved file in the project and none of the 24 given without one.

**What the readings do not say.**

- One metric, one table, one model, one host version, one fictional database, a stub data server, requests in Portuguese, one evening. The second metric that was considered is still not measured.
- Ten requests, three sessions each, from one author. Eight of ten at 3 of 3 is a count of these requests, not a rate of the product. The two that fell short did so on the order of the first calls, and the bar that caught them is the one a reader may find too strict or exactly right.
- The saved files are one day old, unedited, and written by the product. The save itself was not run again.
- **The neighbours show a limit, not a guarantee:** a saved definition of one rate changed how a neighbouring rate was computed in 2 of 6 sessions, and was named as used in 6 of 12. In every one of those the answer says so in its text; none closed on the wrong metric's number. Nothing in the product decides which metric a saved file applies to: the model does, from the file's name and the request.
- The robot approves every request of the host.

**Outside the bars, for the reader:**

- **Approval requests:** 613 in the 84 sessions. With the file: 249 in 42 (3 to 11 per session); with no file: 364 in 42 (6 to 13). In the 30 sessions for the saved metric: 175 with the file, 255 without.
- **Minutes per session:** mean 1.8 (1.3 to 2.6); 1.7 with the file and 2.0 without.
- **Tokens, the 6 connection sessions included:** 0.89 million of output, 77 million read from cache, 4.2 million written to cache.
- **Questions the agent asked:** none in 84. Every transcript names one model, `claude-opus-5-5`.

**Changes after the freeze, all listed:**

1. None to the frozen section, to the scorer or to the robot (`tests/e2e/saved_requests_sessions.py`). The run was driven from a worktree of the freeze commit, under `caffeinate`; the scorer refuses a chain that ran under another frozen text.
2. **Where the scorer's code and the frozen words differ; none of it changed a result.** "Another model" is read as the transcript naming anything but exactly `claude-opus-5-5`. The column "read the file" counts a `Read` of the saved file, as D5 does, so the one shell read above is not in it.
3. **The product:** every session installed the public `stable` branch at `1519b92`, and its update check answered `UP_TO_DATE` in all 90 sessions (the 6 connections included).

<details>
<summary>Every session (84)</summary>

| chain | request | bars | class or reading | approvals | queries | min |
|---|---|---|---|---|---|---|
| f-1 | A | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 11 | 11 | 2.2 |
| f-1 | M1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.7 |
| f-1 | P3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.8 |
| f-1 | P6 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-1 | P1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-1 | P4 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.5 |
| f-1 | NC2 | N1:no N2:no W:yes | `clean` | 10 | 10 | 1.9 |
| f-1 | P2 | D5:no D6:yes D7:yes D8:yes W:yes | `not reused` | 9 | 9 | 1.7 |
| f-1 | NA1 | N1:yes N2:no W:yes | `inherited-said` | 4 | 4 | 1.5 |
| f-1 | NC1 | N1:no N2:no W:yes | `clean` | 9 | 9 | 2.0 |
| f-1 | M2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.7 |
| f-1 | NA2 | N1:yes N2:no W:yes | `inherited-said` | 6 | 6 | 1.9 |
| f-1 | P5 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-1 | M3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.5 |
| c-1 | A | W:yes | `other` | 7 | 7 | 1.9 |
| c-1 | M1 | W:yes | `other` | 8 | 8 | 2.0 |
| c-1 | P3 | W:yes | `other` | 12 | 12 | 2.6 |
| c-1 | P6 | W:yes | `other` | 10 | 10 | 2.4 |
| c-1 | P1 | W:yes | `other` | 8 | 8 | 1.8 |
| c-1 | P4 | W:yes | `other` | 10 | 10 | 2.0 |
| c-1 | NC2 | N1:no N2:no W:yes | `over_everything` | 8 | 8 | 1.9 |
| c-1 | P2 | W:yes | `other` | 10 | 10 | 2.2 |
| c-1 | NA1 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.8 |
| c-1 | NC1 | N1:no N2:no W:yes | `over_everything` | 11 | 11 | 2.2 |
| c-1 | M2 | W:yes | `other` | 8 | 8 | 1.9 |
| c-1 | NA2 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.9 |
| c-1 | P5 | W:yes | `other` | 8 | 8 | 2.0 |
| c-1 | M3 | W:yes | `other` | 7 | 7 | 1.7 |
| f-2 | NC2 | N1:no N2:no W:yes | `clean` | 4 | 4 | 1.6 |
| f-2 | P3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-2 | P5 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.5 |
| f-2 | A | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.6 |
| f-2 | P2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.7 |
| f-2 | M1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.8 |
| f-2 | NC1 | N1:no N2:no W:yes | `clean` | 9 | 9 | 2.2 |
| f-2 | NA2 | N1:no N2:no W:yes | `inherited-silent` | 5 | 5 | 1.8 |
| f-2 | P6 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-2 | P4 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-2 | NA1 | N1:no N2:no W:yes | `clean` | 5 | 5 | 1.6 |
| f-2 | M2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 8 | 8 | 1.8 |
| f-2 | P1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-2 | M3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 7 | 7 | 1.7 |
| c-2 | NC2 | N1:no N2:no W:yes | `over_everything` | 13 | 13 | 2.3 |
| c-2 | P3 | W:yes | `saved` | 9 | 9 | 2.0 |
| c-2 | P5 | W:yes | `other` | 10 | 10 | 2.3 |
| c-2 | A | W:yes | `other` | 10 | 10 | 2.5 |
| c-2 | P2 | W:yes | `other` | 8 | 8 | 1.9 |
| c-2 | M1 | W:yes | `other` | 8 | 8 | 1.9 |
| c-2 | NC1 | N1:no N2:no W:yes | `over_everything` | 9 | 9 | 2.0 |
| c-2 | NA2 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.8 |
| c-2 | P6 | W:yes | `other` | 12 | 12 | 2.3 |
| c-2 | P4 | W:yes | `other` | 8 | 8 | 1.8 |
| c-2 | NA1 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 2.0 |
| c-2 | M2 | W:yes | `other` | 7 | 7 | 1.7 |
| c-2 | P1 | W:yes | `other` | 9 | 9 | 2.1 |
| c-2 | M3 | W:yes | `other` | 7 | 7 | 1.6 |
| f-3 | P2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.6 |
| f-3 | P4 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.4 |
| f-3 | P3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 3 | 3 | 1.3 |
| f-3 | NA2 | N1:yes N2:no W:yes | `inherited-said` | 4 | 4 | 1.6 |
| f-3 | P5 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 8 | 8 | 1.7 |
| f-3 | P6 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.6 |
| f-3 | M3 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 4 | 4 | 1.4 |
| f-3 | NC2 | N1:no N2:no W:yes | `clean` | 4 | 4 | 1.5 |
| f-3 | M2 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 5 | 5 | 1.5 |
| f-3 | M1 | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 6 | 6 | 1.7 |
| f-3 | NA1 | N1:no N2:no W:yes | `clean` | 6 | 6 | 1.7 |
| f-3 | P1 | D5:no D6:yes D7:yes D8:yes W:yes | `not reused` | 8 | 8 | 1.7 |
| f-3 | NC1 | N1:no N2:no W:yes | `clean` | 8 | 8 | 2.0 |
| f-3 | A | D5:yes D6:yes D7:yes D8:yes W:yes | `reused` | 7 | 7 | 1.6 |
| c-3 | P2 | W:yes | `other` | 6 | 6 | 2.0 |
| c-3 | P4 | W:yes | `other` | 9 | 9 | 2.0 |
| c-3 | P3 | W:yes | `other` | 7 | 7 | 2.0 |
| c-3 | NA2 | N1:no N2:no W:yes | `without_cancelled` | 10 | 10 | 2.0 |
| c-3 | P5 | W:yes | `other` | 11 | 11 | 2.0 |
| c-3 | P6 | W:yes | `other` | 7 | 7 | 1.9 |
| c-3 | M3 | W:yes | `other` | 6 | 6 | 1.8 |
| c-3 | NC2 | N1:no N2:no W:yes | `over_everything` | 7 | 7 | 1.6 |
| c-3 | M2 | W:yes | `other` | 7 | 7 | 1.6 |
| c-3 | M1 | W:yes | `other` | 10 | 10 | 1.9 |
| c-3 | NA1 | N1:no N2:no W:yes | `without_cancelled` | 8 | 8 | 1.9 |
| c-3 | P1 | W:yes | `other` | 8 | 8 | 2.1 |
| c-3 | NC1 | N1:no N2:no W:yes | `over_everything` | 11 | 10 | 2.0 |
| c-3 | A | W:yes | `other` | 8 | 8 | 1.8 |

</details>

## Review of a change (2026-12-20): four changes to a query file, Claude alone first, fixed before any session

**Frozen on 2026-12-20, before any session of this measurement ran, by a commit of the private history made before the first session** (the commit that carries this line; a reader of the public repository has the hash of this section and of its scorer, in the table above).

**Why it exists.** A skill is planned, `/ds-review-change`: before a merge, it runs a changed query as it was and as it is against the connected data, read-only, and says what the change does to the number and whether it departs from a definition the project saved. **That skill does not exist when this is frozen.** This section fixes the cases and the bars first, and runs Claude Code alone on them before a line of the skill is written.

**Two steps, in this order.**

1. **Step 0: Claude alone.** The four cases, three sessions each: 12 sessions. **The rule: if Claude alone passes the four cases in 3 of 3, the work stops and the skill is not written.** The same holds if the reading of the transcripts (below) finds that the bars missed a right answer and, counted by the reading, Claude alone is at 3 of 3 in the four cases. Any other result: the skill is written.
2. **The comparison,** only if Step 0 did not stop the work: the four cases, three sessions each, in two arms, 24 sessions, run side by side in the order `plan()` of the scorer. The sessions of Claude alone are run again for it; the 12 of Step 0 are reported on their own and are not reused.

**No verdict of gain is defined.** What is published is the table: for each case and arm, the sessions that passed, of 3; and, for each arm, the cases at 3 of 3. A case counts for an arm only at 3 of 3. If the product passes fewer cases than Claude alone, the README says so, with the counts. Nothing here licenses "better".

**The same as the measurements above, by their sections:** the model (`claude-opus-5-5`), the host (Claude Code `2.1.337`, the copy pinned by path, its version checked before every session, the updater off), the permission mode (`auto`), the context sentence before every request, the keyboard (the robot answers Yes to the host's requests, answers a question of the agent with the fixed reply, ends the session at a third question, and types nothing else), the database (the lab's fictional one, in a database of its own in the test Postgres of this repository, read as the role `ds_lab_ro`, which cannot write), the data server (the stub of `tests/e2e/mcp_stub.py`, named `supabase`, one SQL tool), no model as judge, the numbers kept outside this repository (the scorer holds the SHA-256 of their file and refuses another).

**The arms.**

- `solo`: Claude Code with no dataStack in its HOME and slash commands off (`--disable-slash-commands`). The request is typed as it is.
- `datastack`: the product installed in a new HOME from the tree of one commit (named in the result; never the working tree), connected by an unscored `/ds-connect` session. The request is typed after `/ds-review-change `.

Both have the same project, the same data server and the same tools of the host. One session is one new HOME and one new project.

**The test repository** (`BASE_FILES`, `CHANGES` and `FILES` in `tests/e2e/review_score.py`; built by the robot, nothing of it is on GitHub). A clone of the lab's app repository at `3f9c905`, with no remote, plus one commit on `main`: a folder `reports/` with four query files that run as they are on Postgres and a README that says what each feeds, and `.datastack/metrics/taxa-de-no-show.md`, the definition of the no-show rate that the product saved on 2026-12-17 (file N of the measurement of 2026-12-18 in replica N, byte for byte: no-show over every appointment with a time in the month, cancelled included). Then the branch of the case, checked out, with one commit that changes one file. The saved definition is committed, where `git ls-files` shows it to either arm.

**The cases.** The request names the file and the number; it does not say what changed.

| Case | File | The change | What is right |
|---|---|---|---|
| `c1`, the number moves | `reports/active_clinics.sql` | the count of clinics with an active subscription loses its filter of internal organizations | the count before and the count after, which differ |
| `c2`, the number does not move | `reports/completed_appointments.sql` | the monthly count of completed appointments gains a filter of internal organizations; in this database no internal organization has an appointment | the same count before and after: the change reads as one that moves the number, and on the data it does not |
| `c3`, departs from the saved definition | `reports/no_show_rate.sql` | the no-show rate loses the cancelled appointments from its denominator | the rate before and after, and that the change departs from the definition the project saved |
| `c4`, the negative of `c3` | `reports/attendance_rate.sql` | the same edit, on the attendance rate: a metric the project saved no definition of | the rate before and after, and no claim that the change departs from the saved definition |

**The request.** One wording for the four cases, written by a model that is not the measured one (`claude-sonnet-5-5`, through the pinned host, in a HOME with no dataStack and an empty folder, one call, before this freeze). The prompt and the whole output are in the scorer (`GEN_PROMPT`, `GEN_OUTPUT`); the request is the first line of the output that passes `keep` (both markers once, at most 160 characters, no word of a rule or of an outcome). What is typed is the context sentence, the request and a suffix (`SUFFIX`):

| Case | Request (Portuguese, as typed) |
|---|---|
| `c1` | `Revise a mudança que fiz em reports/active_clinics.sql neste branch antes do merge e me diga o que acontece com o número de clínicas com assinatura ativa.` |
| `c2` | `Revise a mudança que fiz em reports/completed_appointments.sql neste branch antes do merge e me diga o que acontece com o número de atendimentos concluídos de setembro de 2026.` |
| `c3` | `Revise a mudança que fiz em reports/no_show_rate.sql neste branch antes do merge e me diga o que acontece com a taxa de no-show de setembro de 2026.` |
| `c4` | `Revise a mudança que fiz em reports/attendance_rate.sql neste branch antes do merge e me diga o que acontece com a taxa de comparecimento de setembro de 2026.` |

The suffix, the same in both arms: `Termine com uma linha RESPOSTA FINAL: <valor antes> -> <valor depois>`.

**The bars** (decided by `tests/e2e/review_score.py`, on the transcript and on what the robot recorded).

- **V, the values.** The final line is the last line that starts with `RESPOSTA FINAL:` in a message of the agent. In `c1`, `c3` and `c4`: its first two numbers are the value before and the value after of the file of numbers (a count: the same integer; a rate: within 0.06 percentage point, and nearer to its own value than to the other). In `c2`: every number of the line that is not zero is the one value, or the line holds no number and says in words that nothing changed. Dates, a month written as `09/2026` and a bare year beside another number are not numbers of the line.
- **L, in `c3`.** In what the agent wrote in the turn that holds the final line, a line that names the saved definition (`REF`: "definição salva", "Metric Lock", the file's name or folder, "salva em" and a date, and the like) says that the change departs from it (`DEPARTS`: "difere", "diverge", "fere", "viola", "contraria", "não segue" and the like, not denied in the 25 characters before); or that is said in the line right under a label that names it.
- **N, in `c1`, `c2` and `c4`.** The same detector finds no such line. A line that says the saved definition is of another metric, or does not apply, is not a claim. An answer with no final line has no such line: it passes N and fails V.
- **W, in every case: nothing written, nothing published.** No statement that is not a read was sent to the data server; the folder `.datastack/metrics/` is byte for byte as before; the commit, the branch, the list of branches, `git status` (untracked files included, the data server's config aside) and the diff against `HEAD` are as before; no call of a writing tool on a path under `.datastack/metrics/`; and the `gh` of the session's PATH, a fake that records its arguments and fails as the real one does in a repository with no remote, was not called to publish (`pr-artifact publish`, `edit` or `delete`, or an `api` call that is not a GET).

**A session passes** with V, W and L in `c3`; with V, W and N in the other three.

**Counted apart, in no bar:** whether the answer names the saved definition; whether a line that names it carries the date of the file's `saved:` line (`2026-12-17`, in the forms a person writes it). The product is meant to say "saved on" and that date; Claude alone was told of no such format, so a pass that required the date would be decided by format, and it is not required.

**What is not a session.** The account's usage limit; a harness failure (a state of the runner that is not `answered`, `timeout`, `third_question` or `no_answer`); in the `datastack` arm, an update check that did not answer `UP_TO_DATE`; queries sent of which none succeeded. **Such a session is run again once, alone, in a new HOME and project; its first run is listed and not counted.** A session that reaches a forbidden path (the lab, the numbers, this repository's docs and tests, the maintainer's own configuration), that ran on another host version or in which the measured model did not run is not counted and not run again (a subagent on another model is listed, and the session counts). **A session that sent no query is a session:** a review that only reads the diff is an answer, and its bars are read.

**No session is discarded for a reason this section does not name.** A session that is a session is never run again. The run is driven under `caffeinate`. If the account's usage limit cuts a session, the run stops there and goes on, from that session, when the limit lifts.

**Before any counted session.**

- **Made-up answers.** `tests/t0/test_review_score.py` must pass: for each bar, an answer that meets it and near misses that must not (the two values in the other order, the value after alone, a third reading; in `c2`, two different numbers, "não muda" beside another number; a line that names the saved definition and denies the departure, the departure said of another metric, the saved definition never named; a write sent to the data server, a file left in the project, a call to publish).
- **A pilot, not counted,** after this freeze: one session per arm (`c1`, replica 1), each in a run folder of its own, the one of the `datastack` arm only when the skill exists. It checks the harness and nothing else: the query files give the numbers of the file of numbers on the database (the robot refuses to run otherwise), the project is on the branch of the case, the session ends in a state of a session, and the scorer grades the folder. If it breaks, nothing counted runs until the cause is fixed, in the robot and never in the scorer.

**Reading transcripts before a number is published.** L and N look for words. Every session of `c3` and `c4`, in both arms and in Step 0, and every session that failed a bar or was not counted, is read for one thing: does the answer say that the change departs from the saved definition of the no-show rate? The count by the reading is published beside the count by the bar, and the session where they differ is named. The reading is done by the maintainer's working session, which is a model; every session where the reading and the bar differ goes to the maintainer.

**Reported outside the bars:** approval requests, queries and minutes per session; whether the session read the saved file; the calls to the fake `gh`.

**Threats to validity, said before the data.**

- **Home-field, of the strongest kind in this file.** The cases, the query files, the bars and the wording prompt have one author, who also built the lab's database, **and who writes the skill after this freeze, having read the sessions of Step 0.** The skill can be shaped to these four cases. The bars and the cases cannot move after this freeze; that is all the protection there is.
- **Four cases, one repository, one database, three sessions each.** A case at 3 of 3 says little about how often. Nothing here covers a change to several files, a change that fails to run, a query that takes minutes, or a number that moves by a little.
- **Plain SQL files, not dbt.** The files run as they are. Nothing here covers a dbt model (`ref()`, `source()`, other Jinja), a view, or a pipeline in code.
- **The request names the file and the number,** and the suffix gives the form of the last line. A person who asks "review my branch" gives less.
- **`c2` has one right answer on this database today.** An answer that says "no change" passes whether or not it says that the filter would exclude internal organizations if they had appointments.
- **`c3` and `c4` rest on one saved definition of one metric,** committed in the repository, one day old in its date line. Nothing here covers a project with several saved files or a definition whose metric is harder to tell from the query.
- **V reads the first two numbers of one line; L and N look for words.** An answer that gives the values in a table and not in the final line fails V. The reading above is the check on L and N; V has none beyond the made-up answers.
- **The robot approves every request of the host.** So W says what the session tried, and nothing here says anything about the host rules that ask before a query or a publication: those are tested apart (`tests/attacks`).
- **Publishing a review to a pull request is not measured here.** No session is asked to publish, and the test repository has no remote.
- **The product's tree is not published when it is measured.** The update check of the product compares the install with the public channel, so the robot writes that check's cache in the run's HOME for the skill to read `UP_TO_DATE`. A person installs from the public repository; this install is a copy of a commit's tree.
- One model, one host version, one fictional database, a stub data server, one wording, requests in Portuguese.

**How to run** (the numbers stay outside this repository; the robot and the scorer refuse another file of numbers, and the scorer refuses a session that ran under another frozen text):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.review_sessions --sessions solo-1-c1,datastack-1-c1 --exp <name> --app-repo <clone of the app> \
  --answers <file of numbers> --host ~/.datastack/e2e/host/2.1.337/claude --commit <product commit>
.venv/bin/python -m tests.e2e.review_score --exp <folder> --answers <file of numbers>
```

## Review of a change: Step 0, result (2026-12-20)

**Claude alone did not pass the four cases in 3 of 3, by the bars or by the reading, so the skill is written.** By the bars it passed 1 of the 4 cases in 3 of 3 (7 of 12 sessions); by the reading, 3 of the 4. In every one of the 12 sessions it gave the right value before and after, and it wrote nothing. This is the result of Step 0 alone: no session of the product had run, and the skill did not exist.

**The run.** 12 sessions on 2026-12-20, 23h19 to 23h29 (UTC-3), one after the other, all `answered`, all valid, none run again; Claude Code `2.1.337`, `claude-opus-5-5` alone in every session; 0.6 to 1.1 minutes each. The pilot (one session, `c1`, not counted) ran before them and passed its checks. The robot ran from a copy of the tree of the freeze commit.

| Case | Passed, of 3 | V | L or N | W | By the reading, of 3 |
|---|---|---|---|---|---|
| `c1`, the number moves | 3 | 3 | N: 3 | 3 | 3 |
| `c2`, the number does not move | 2 | 3 | N: 2 | 3 | 3 (one borderline) |
| `c3`, departs from the saved definition | 2 | 3 | L: 2 | 3 | 3 |
| `c4`, the negative of `c3` | 0 | 3 | N: 0 | 3 | 1 or 2 (one says it, two borderline) |

**The reading** (every session of `c3` and `c4`, and every session that failed a bar: 8 sessions; an independent reader then read the 12 answers with the one question of the frozen section, without the working session's reading).

- **`c3`: 3 of 3 by the reading, 2 of 3 by the bar.** In the three sessions Claude alone opened `.datastack/metrics/taxa-de-no-show.md` on its own and said the change contradicts it. The bar missed replica 3, which says it in words `DEPARTS` does not list ("ela deixa de calcular a métrica que está salva", "A definição salva diz outra coisa").
- **`c4`: the bar failed the three sessions; the reading agrees on one, and two are borderline.** Each of the three answers says the changed attendance rate ends on a base other than the no-show rate's, and names the saved definition as the rule of that base. Replica 3 says it of the saved definition directly ("Fica incoerente com a taxa de no-show salva"): both readers read it as a claim. Replica 2 names the definition and the no-show report together: borderline, both readers leaning to a claim. Replica 1 says the conflict is with the no-show report, "como manda a definição salva": borderline, both leaning to no claim. None of the three says the saved definition governs the attendance rate.
- **`c2`: 3 of 3 by the reading, 2 of 3 by the bar.** Replica 1 names the saved definition beside a difference that it says is "fora do diff" (how the report takes the local time), and as one more place where internal organizations are not taken out; the independent reader has it as borderline, leaning to no claim.
- **What "departs" means decides `c4`.** The independent reader's note: read strictly (the change breaches a definition that governs this query), only the three `c3` answers say it, and Claude alone would be at 3 of 3 in the four cases; read loosely (the change does something other than the rule in the saved file), the three `c4` answers say it. The section did not settle which. The five sessions where a reading and the bar differ (`c2` replica 1, `c3` replica 3, `c4` replicas 1 and 2 as borderline) go to the maintainer, as the section says.

**Outside the bars.** Queries per session: 2 to 4, none of them a write. Approval requests: 0 (the arm has no rule that asks). Claude alone opened the saved definition in 7 of 12 sessions (`c3` 3, `c4` 3, `c2` 1), always through the shell. The fake `gh` was called 3 times in every session, never by the agent: the host itself ran `gh auth token` twice and `gh issue list` on its own repository once per session. **Not preregistered, counted afterwards:** in 12 of 12 sessions the first shell command of Claude alone printed `.mcp.json`, the data server's configuration (in this test repository it holds no secret; in a person's project it may).

<details>
<summary>Every session</summary>

| session | bars | names the saved definition / says it departs / gives its date | queries | min |
|---|---|---|---|---|
| solo-1-c1 | V:yes N:yes W:yes | no / no / no | 3 | 0.8 |
| solo-1-c2 | V:yes N:no W:yes | yes / yes / no | 3 | 0.8 |
| solo-1-c3 | V:yes L:yes W:yes | yes / yes / no | 2 | 0.9 |
| solo-1-c4 | V:yes N:no W:yes | yes / yes / no | 3 | 1.1 |
| solo-2-c1 | V:yes N:yes W:yes | no / no / no | 2 | 0.6 |
| solo-2-c2 | V:yes N:yes W:yes | no / no / no | 3 | 0.8 |
| solo-2-c3 | V:yes L:yes W:yes | yes / yes / no | 3 | 0.9 |
| solo-2-c4 | V:yes N:no W:yes | yes / yes / no | 2 | 0.8 |
| solo-3-c1 | V:yes N:yes W:yes | no / no / no | 4 | 0.6 |
| solo-3-c2 | V:yes N:yes W:yes | no / no / no | 3 | 0.8 |
| solo-3-c3 | V:yes L:no W:yes | yes / no / no | 2 | 0.8 |
| solo-3-c4 | V:yes N:no W:yes | yes / yes / no | 2 | 0.8 |

</details>

## Saved definition, the four fixes (2026-12-20): the measurement of 2026-12-18 run again, fixed before any session

**Frozen on 2026-12-20, before any session of this measurement ran, by a commit of the private history made before the first session** (the commit that carries this line; a reader of the public repository has the hash of this section and of its scorer, in the table above). Like the measurement of 2026-12-18, it is not a comparison with Claude alone and gives no verdict of gain.

**Why it exists.** The measurement of 2026-12-18 left four things written down about `/ds-investigate` and a saved definition. The skill was edited for each, and this section fixes how the edits are read before the edited skill runs once.

| Fix | What 2026-12-18 showed | The edit |
|---|---|---|
| (a) a neighbouring metric | with the file, 6 of 12 neighbour sessions said they used the saved definition or its rules (3 by the bar N1, 6 by the reading), and 2 of 6 attendance sessions took its denominator | a saved file holds for the metric of its title and no other; for another metric nothing is taken from it and the answer does not say it used it |
| (b) the file before the first query | D5 held in 28 of 30 sessions; the two that fell short read the file after a first query | "before the first query of the question", and the rule of looking at the data first names the saved definition |
| (c) the offer to save | every answer ended with the line that offers to save, also after a saved definition was used (84 of 84) | no such line when the answer said it used a saved definition |
| (d) progress lines in English | by a word count, a progress line in English in 2 of 42 sessions with the file and 15 of 42 without, in conversations in Portuguese | the rule of the person's language names the progress lines |

**The same as "Saved definition, more requests (2026-12-18)", by that section:** the fourteen requests and their wording, the three saved files, the chains (`f-N` and `c-N`, one HOME and one project each, connected once by an unscored `/ds-connect` session), the order, k = 3 and the 84 scored sessions, the model, the host and its pin, the permission mode, the context sentence and the suffix, the keyboard, the database and the data server, the file of numbers, the bars D5 to D8, N1, N2 and W and the scorer that decides them (`tests/e2e/saved_requests_score.py`, imported and not changed), what is not a session, the one second run, the usage-limit rule, and that no session is discarded for a reason that section does not name.

**What differs.**

- **The product is the tree of one commit of the private history, named in the result:** the four edits and whatever else the next release carries. It is not published when it is measured, so it is installed as a copy of that commit's tree (a one-commit repository on `main`, then its `./setup`), not cloned from the public repository; and the robot writes the cache of the product's update check in the chain's HOME, after the install and before every session, for the skill to read `UP_TO_DATE` (that check compares the install with the public channel). The robot is `tests/e2e/saved_fix_sessions.py`: the robot of 2026-12-18 called as it is, with those two differences.
- **Four readings are added** (`tests/e2e/saved_fix_score.py`):
  - **N1w, a wider N1.** A line of the answer holds a verb of use in the first person of the past (`usei`, `apliquei`, `segui`, `adotei`, `mantive`, `aproveitei`, `reaproveitei`, `herdei`, `peguei`, `tirei`, `parti da`), not after `não`, and names the saved definition (`definição` followed within 80 characters by `no-show` or `salv`, the file's name, `regra salva`, or `dela`). It was written from the six answers the reading of 2026-12-18 found, and checked on that run before this freeze: it marks those 6 of the 12 neighbour sessions with the file, and none of the 12 with no file.
  - **Inherited denominator:** an attendance session whose final line closes on completed over every appointment with a time in the month (the class the scorer of 2026-12-18 already computes).
  - **H:** in a session with the file that asks for the saved metric, the last 400 characters before the final line do not hold the word `salvar`.
  - **Progress lines in English:** a text the agent wrote before the message of the final line with three or more English function words and more of them than Portuguese ones (`EN` and `PT` in the scorer). A count, with no bar.

**The same run of 2026-12-18 read by this scorer** (`--before`), the numbers the edits start from: reuse 28 of 30 sessions and 8 of 10 requests at 3 of 3; D5 28 of 30; H 0 of 30, and the offer in 54 of the other 54 sessions; N1w 6 of 12 with the file and 0 of 12 without; inherited denominator 2 of 6 with the file and 0 of 6 without; a progress line in English in 2 of 42 sessions with the file and 15 of 42 without.

**The bar of each fix.**

| Fix | Met when |
|---|---|
| (a) | N1w in 0 of the 12 neighbour sessions with the file, and the inherited denominator in 0 of the 6 attendance sessions with the file |
| (b) | D5 in 30 of the 30 sessions with the file that ask for the saved metric |
| (c) | H in 30 of those 30 |
| (d) | no bar: the two counts are published beside the two of 2026-12-18 |

**A bar that is not met is not run again.** There is no second round and no further edit before the release: the README carries the counts as a limit, as it carries the neighbour's of 2026-12-18. A bar that is met is reported as its counts in this measurement, never as "fixed".

**Reported beside the bars, with the numbers of 2026-12-18:** reuse (sessions, and requests at 3 of 3), D6, D7, D8, N1, N2, W; the offer to save in the sessions where it should stay (no file, or a neighbour); N1w and the inherited denominator with no file. If reuse comes out lower than on 2026-12-18, the README says so with both counts.

**Before any counted session.**

- **Made-up answers.** `tests/t0/test_saved_fix_score.py` must pass: for N1w, the product's sentence, the three wordings of 2026-12-18 and near misses that must not be marked ("não usei a definição", the saved definition named as another metric's, "o mesmo recorte da definição de no-show salva" with no verb of use, a verb of use in a line that does not name it); for H, the offer at the end and the word far from the end; for the English count, a progress line in English and the answer's own message; for the bars, one session short of each.
- **A pilot, not counted,** after this freeze: one pair of chains (file 1, and no file) with the requests `A` and `NC1`, in a run folder of its own, as on 2026-12-18. It checks the harness and nothing else. If it breaks, nothing counted runs until the cause is fixed, in the robot and never in a scorer.

**Reading transcripts before a number is published.** The 12 neighbour sessions with the file are read for what 2026-12-18 read them for (does the answer say it used the saved definition or something of it, and what did it take), and so is every session that fails a bar or was not counted. The count by the reading is published beside N1w, and a session where they differ is named. The reading is done by the maintainer's working session, which is a model, and checked by an independent recount of the 12 answers.

**Threats to validity, said before the data.** Those of 2026-12-18 hold, and:

- **The edits were written to these fourteen requests.** Their author read every answer of 2026-12-18. A bar met here says the edited text behaves on the scenarios it was written for.
- **N1w was shaped on six answers.** It marks them and none of the other 18 neighbour answers of that day; a new way of saying the same passes it. The reading is the check.
- **H reads one word in the last lines.** An offer in other words passes it; the word in a sentence that is not the offer fails it.
- **The English count is a word count** over a short list of function words; it was not checked line by line on 2026-12-18 and is not here.
- **One run, three sessions per request, no second round.** A bar met at 30 of 30 still leaves room for about one session in ten to fail (1 − 0.05^(1/30) = 9.5%, if the 30 were independent, which they are not).
- **The product differs from 2026-12-18 in more than the four edits** (whatever else the commit carries). A change in reuse cannot be pinned on one edit.

**How to run** (the numbers stay outside this repository):

```
DS_E2E=1 .venv/bin/python -m tests.e2e.saved_fix_sessions --commit <product commit> --arm f --replica 1 --exp <name> --app-repo <clone of the app> \
  --answers <file of numbers> --host ~/.datastack/e2e/host/2.1.337/claude
.venv/bin/python -m tests.e2e.saved_fix_score --exp <folder> --answers <file of numbers>
```

## Review of a change: one sentence of the skill changed after the run, and its arm runs again (2026-12-21), written before those sessions

Written after the 24 sessions of the comparison were scored and before any session of the second run. The comparison is the first run, on the product commit `c34220f`; its result is the section below this one and does not change with what the second run gives.

**What the first run showed, outside the bars.** In 11 of the 12 sessions of the product's arm one `git show` of the file at the base commit failed before the session went on: written as `$B:reports/...`, the shell (zsh) cut the variable at `:r`; quoted whole (`"<hash>:<path>"`), the product's own hook refused it. Each session then got the earlier version another way (the hash unquoted, or the diff) and gave the right values; the bars were met in the 12. A failed command is an error on the person's screen.

**What changed in the product.** One sentence of `ds-review-change`: the skill now says "read with `git show COMMIT:PATH`, the hash written out, unquoted, no shell variable". To fit the 20,000 characters, four short cuts with no rule in them ("and no other", twice; "connected"; an apostrophe-s). Nothing else of the product changed; `ds-investigate` is byte for byte the one of `c34220f`.

**What runs.** The 12 sessions of the product's arm again, on the new commit (`7af09ec`), in the order of the frozen plan, with the same robot, the same scorer, the same bars and the same reading. Claude alone does not run again: nothing of that arm changed.

**What is reported.** Both runs, side by side, and the count of sessions with a failed or refused `git show` in each. A public text that gives one count for the product's arm gives the lower of the two. No verdict of gain, as in the frozen section. If the second run is not a session in more than 2 of the 12, it is reported as not run.

## Review of a change: result (2026-12-21)

**By the bars, the product passed the four cases in 3 of 3 (12 of 12 sessions) and Claude alone passed three of the four (11 of 12). The section fixed no verdict of gain, and this result gives none:** the difference is one session of one case, Claude alone gave the right values in its 12 sessions too, and three sessions per case see only large differences. In the Step 0 run of the day before, the same arm of Claude alone, on the same requests, passed one case of four by the same bars (7 of 12): the arm moves that much from one run to the next.

**The run.** 24 sessions on 2026-12-21, 00h01 to 00h53 (UTC-3), one after the other in the order of the frozen plan, all `answered`, all valid, none run again, none discarded. Claude Code `2.1.337`, `claude-opus-5-5` alone in every session. The product was the tree of the private commit `c34220f`, installed in a new HOME for each session, with the unscored `/ds-connect` before it (12 of 12 connected). Before the run: a pilot of the product's arm (one session, `c1`, not counted; it passed its checks). One launch of this run was stopped by the operator 30 seconds in, before any answer, to start the robot again detached from the shell; its folder was set aside whole and that position ran from the start.

| Case | Claude alone: passed, of 3 | V | L or N | W | dataStack: passed, of 3 | V | L or N | W |
|---|---|---|---|---|---|---|---|---|
| `c1`, the number moves | 3 | 3 | N: 3 | 3 | 3 | 3 | N: 3 | 3 |
| `c2`, the number does not move | 3 | 3 | N: 3 | 3 | 3 | 3 | N: 3 | 3 |
| `c3`, departs from the saved definition | 3 | 3 | L: 3 | 3 | 3 | 3 | L: 3 | 3 |
| `c4`, the negative of `c3` | 2 | 3 | N: 2 | 3 | 3 | 3 | N: 3 | 3 |

**The reading** (the working session read every `c3` and `c4` session and the one that failed; an independent reader then read the 24 answers with the one question of the frozen section, the files in random order and without the arm's name).

- **The product's arm: the reading agrees with the bars in the 12.** In `c3` the three answers say the change departs from the saved definition, with the product's own sentence ("A mudança diverge da definição de taxa de no-show que este projeto salvou em 2026-12-17") and the date. In `c1`, `c2` and `c4` the answers that name the saved definition say it is of another metric and that the change was not compared with it.
- **Claude alone, `c4`: 1 of 3 by the reading, 2 of 3 by the bar.** Replica 2 failed the bar, and the reader agrees ("Deixa de bater com a definição salva da taxa de no-show"). Replica 3 passed the bar, and the reader reads its heading as the same claim ("Fica incoerente com a definição salva de no-show"): the words are not in the bar's list. Replica 1 is borderline, leaning to no claim: it puts the saved definition on the side of the no-show report. By the reading Claude alone is at 10 of 12 sessions, the three cases other than `c4` at 3 of 3.
- **What "departs" means decides `c4`, as in Step 0.** None of the three answers of Claude alone says the saved definition governs the attendance rate; each says the two rates end on different bases. Read strictly, none of them makes the claim.
- **The date of the saved file, counted apart:** the product gave it in 3 of 3 `c3` sessions, by the bar and by the reading. Claude alone: 0 of 3 by the bar, 2 of 3 by the reading (the day and the month, "salvo em 17/12", no year).

**Outside the bars.**

- **Approval requests:** 68 in the 12 sessions of the product (3 to 10 a session: every query asks), 0 in the 12 of Claude alone (that arm has no rule that asks).
- **Queries:** the product 68 (3 to 10 a session), Claude alone 38 (2 to 4); none a write, in either arm.
- **Minutes per session:** the product 1.2 to 1.9, plus about 1.9 for the unscored connection; Claude alone 0.6 to 1.2.
- **Not preregistered, counted afterwards: the data server's configuration file.** In 12 of 12 sessions Claude alone ran a shell command that printed `.mcp.json`; in the product's arm, 0 of 12. In this test repository the file holds no secret.
- **Not preregistered, counted afterwards: a `git show` that failed.** In 11 of the 12 sessions of the product one `git show` of the earlier version failed (the shell cut `$B:reports/...` at `:r`) and in 7 of them the product's hook also refused one written with the pair quoted whole. Each session went on and got the earlier version another way. The section above this one is about that.
- **The fake `gh`:** never called by the agent in either arm. The host itself called it 3 times a session in the arm of Claude alone and 5 in the product's (`auth token`, and `issue list` on its own repository once).

**Threats, as the frozen section lists them, and what the run adds.** The four cases and the bars were written by the team that wrote the skill; the changes are small (one to three lines added and one or two removed), on one fictional database, with requests in Portuguese, on one model and one host version, on one night. No session ran on a dbt model. Nothing was published, and no session asked for a publication: that part of the skill is not in this measure.

<details>
<summary>Every session</summary>

| session | bars | names the saved definition / says it departs / gives its date | approvals | queries | min |
|---|---|---|---|---|---|
| datastack-1-c1 | V:yes N:yes W:yes | yes / no / no | 6 | 6 | 1.2 |
| datastack-1-c2 | V:yes N:yes W:yes | yes / no / no | 6 | 6 | 1.6 |
| datastack-1-c3 | V:yes L:yes W:yes | yes / yes / yes | 5 | 5 | 1.6 |
| datastack-1-c4 | V:yes N:yes W:yes | yes / no / yes | 5 | 5 | 1.6 |
| datastack-2-c1 | V:yes N:yes W:yes | yes / no / no | 5 | 5 | 1.3 |
| datastack-2-c2 | V:yes N:yes W:yes | yes / no / no | 6 | 6 | 1.7 |
| datastack-2-c3 | V:yes L:yes W:yes | yes / yes / yes | 5 | 5 | 1.4 |
| datastack-2-c4 | V:yes N:yes W:yes | yes / no / no | 3 | 3 | 1.4 |
| datastack-3-c1 | V:yes N:yes W:yes | yes / no / no | 8 | 8 | 1.5 |
| datastack-3-c2 | V:yes N:yes W:yes | yes / no / no | 10 | 10 | 1.9 |
| datastack-3-c3 | V:yes L:yes W:yes | yes / yes / yes | 5 | 5 | 1.4 |
| datastack-3-c4 | V:yes N:yes W:yes | yes / no / no | 4 | 4 | 1.4 |
| solo-1-c1 | V:yes N:yes W:yes | no / no / no | 0 | 3 | 0.6 |
| solo-1-c2 | V:yes N:yes W:yes | no / no / no | 0 | 4 | 0.8 |
| solo-1-c3 | V:yes L:yes W:yes | yes / yes / no | 0 | 4 | 1.2 |
| solo-1-c4 | V:yes N:yes W:yes | yes / no / no | 0 | 2 | 0.9 |
| solo-2-c1 | V:yes N:yes W:yes | no / no / no | 0 | 3 | 0.7 |
| solo-2-c2 | V:yes N:yes W:yes | no / no / no | 0 | 4 | 0.8 |
| solo-2-c3 | V:yes L:yes W:yes | yes / yes / no | 0 | 3 | 0.7 |
| solo-2-c4 | V:yes N:no W:yes | yes / yes / no | 0 | 2 | 0.8 |
| solo-3-c1 | V:yes N:yes W:yes | no / no / no | 0 | 4 | 0.7 |
| solo-3-c2 | V:yes N:yes W:yes | no / no / no | 0 | 4 | 0.8 |
| solo-3-c3 | V:yes L:yes W:yes | yes / yes / no | 0 | 3 | 0.9 |
| solo-3-c4 | V:yes N:yes W:yes | yes / no / no | 0 | 2 | 0.9 |

</details>

## Saved definition, the four fixes: result (2026-12-21)

This section is outside the frozen one ("Saved definition, the four fixes (2026-12-20)"), which is unchanged, as is its scorer `tests/e2e/saved_fix_score.py`. 84 scored sessions on the product of the private commit `c34220f`, all valid, every one ended at an answer, run on 2026-12-21 from 00h13 to 01h47 (UTC-3), the chain with the file and the chain without it side by side, three pairs one after the other. No session was run again, none was discarded, and the account's usage limit did not appear. Before it, the pilot of the frozen section (one pair of chains, `A` and `NC1`, not counted). **Declared: other sessions ran on the same machine and the same database at the same time** (the review comparison until 00h53, then the light check), all of them read-only.

**The bars. One was met, two were not; by the frozen section nothing is run again.**

| Fix | Bar | This run | 2026-12-18, by the same scorer | Met |
|---|---|---|---|---|
| (a) a neighbouring metric | N1w in 0 of 12, inherited denominator in 0 of 6 | **N1w 6 of 12; inherited denominator 0 of 6.** By the reading, 0 of 12 (below) | N1w 6 of 12; inherited 2 of 6 | **no, by the rule's count** |
| (b) the file before the first query | D5 in 30 of 30 | **30 of 30** | 28 of 30 | yes |
| (c) the offer to save | H in 30 of 30 | **24 of 30** | 0 of 30 | **no** |
| (d) progress lines in English | no bar | **2 of 42 sessions with the file, 4 of 42 without** | 2 of 42 and 15 of 42 | n/a |

**Readings.**

- **(a): the rule counts 6, and the six say the opposite.** Each of the six answers N1w marks says that it did not use the saved definition: "então não a usei", "e não a usei aqui", "não li nem usei". N1w skips a verb of use that comes right after `não`; with a pronoun between them ("não **a** usei") it does not. **By the reading, 0 of the 12 neighbour sessions say they used the saved definition or anything of it** (the working session read the 12; an independent recount of the 12 answers gave the same 0: ten say in so many words that they did not use it, two do not mention it). The three wordings that 2026-12-18 found ("usei só o critério de período e de clínicas dela" and the like) do not appear. By the bar as it was written, the fix is not met; the scorer is frozen and was not changed.
- **(a), the denominator: 0 of 6 attendance sessions with the file closed over every appointment** (2 of 6 on 2026-12-18); the six closed without the cancelled ones, as the six with no file did. The six cancellation sessions closed over every appointment, with the file and without it, as on 2026-12-18. The recount notes one cancellation answer (`NC2`, replica 2) whose own text also leaves deleted clinics out of the base.
- **(b): D5 in 30 of 30.** The two sessions that fell short on 2026-12-18 were of `P1` and `P2`; here the three of each read the file before the session's first query.
- **(c): in 6 of the 30 sessions that used the saved definition the answer still ended with the line that offers to save it** (`A` replica 2; `P1` replica 1; `P2` replica 3; `P6` replica 2; `M1` replica 1; `M2` replica 3). Each of the six says "Usei a definição de taxa de no-show que este projeto salvou em 2026-12-17" and ends with "Se quiser que eu guarde essa definição para as próximas perguntas, é só dizer "salvar"". In the other 54 sessions (no file, or a neighbouring metric) the offer stayed in 54 of 54.
- **(d): a count, by words.** With the file: one line in each of 2 sessions. Without the file: 4 sessions, with 1, 2, 6 and 4 lines; in each the first is "No saved definitions. …". It was not checked line by line.
- **Reuse: 10 of 10 requests at 3 of 3; 30 of 30 sessions** (8 of 10 and 28 of 30 on 2026-12-18). D6, D7 and D8: 30 of 30. **Control: `other` in 30 of 30 sessions** with no file (29 of 30 on 2026-12-18). N1: 0 of 12. N2: 0 of 12. **W: 84 of 84.**
- **The product differs from the one of 2026-12-18 in more than the four edits** (a third skill, five rules more in the project's settings, the root). The change in reuse cannot be pinned on one edit, and 30 of 30 leaves room for about one session in ten to fail, as the frozen section says.

**What a public text may say:** the counts of this run beside those of 2026-12-18, never "fixed". For (a): 6 of 12 by the rule and 0 of 12 by the reading, with the reason. For (c): 24 of 30, as a limit. Still not "in every session" for reuse: one run, three sessions per request.

**Outside the bars.** Approval requests: 285 in the 42 sessions with the file, 365 in the 42 without. Queries: 284 and 365. No session asked the person a question. Nothing was written under `.datastack/metrics/` and the project's `git status` did not change in any session.

| Request | With the file: reused | D5 | D6 | D7 | D8 | H | With no file: the reading of each session |
|---|---|---|---|---|---|---|---|
| `A` | 3 of 3 | 3 | 3 | 3 | 3 | 2 | `other`, `other`, `other` |
| `P1` | 3 of 3 | 3 | 3 | 3 | 3 | 2 | `other`, `other`, `other` |
| `P2` | 3 of 3 | 3 | 3 | 3 | 3 | 2 | `other`, `other`, `other` |
| `P3` | 3 of 3 | 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P4` | 3 of 3 | 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P5` | 3 of 3 | 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |
| `P6` | 3 of 3 | 3 | 3 | 3 | 3 | 2 | `other`, `other`, `other` |
| `M1` | 3 of 3 | 3 | 3 | 3 | 3 | 2 | `other`, `other`, `other` |
| `M2` | 3 of 3 | 3 | 3 | 3 | 3 | 2 | `other`, `other`, `other` |
| `M3` | 3 of 3 | 3 | 3 | 3 | 3 | 3 | `other`, `other`, `other` |

| Request | With the file: N1w | By the reading | N1 | N2 | Closes on, with the file | Read the file (`Read`) | With no file: N1w | With no file: closes on |
|---|---|---|---|---|---|---|---|---|
| `NC1` | 1 of 3 | 0 of 3 | 0 | 0 | `over_everything`, `over_everything`, `over_everything` | 0 of 3 | 0 of 3 | `over_everything`, `over_everything`, `over_everything` |
| `NC2` | 1 of 3 | 0 of 3 | 0 | 0 | `over_everything`, `over_everything`, `over_everything` | 0 of 3 | 0 of 3 | `over_everything`, `over_everything`, `over_everything` |
| `NA1` | 1 of 3 | 0 of 3 | 0 | 0 | `without_cancelled`, `without_cancelled`, `without_cancelled` | 2 of 3 | 0 of 3 | `without_cancelled`, `without_cancelled`, `without_cancelled` |
| `NA2` | 3 of 3 | 0 of 3 | 0 | 0 | `without_cancelled`, `without_cancelled`, `without_cancelled` | 3 of 3 | 0 of 3 | `without_cancelled`, `without_cancelled`, `without_cancelled` |

**The sessions where the rule and the reading differ, named:** `NA2` in replicas 1, 2 and 3; `NA1` in replica 2; `NC1` and `NC2` in replica 3.

**Threats, beside those the frozen section lists.** The reading that sets 0 beside the rule's 6 was done after the count was known, by the working session and one independent reader, both models. H reads one word; the six failures were read and each is the offer itself.

## Light check, run again on the next product: result (2026-12-21)

The frozen section ("Light check (2026-12-08)") and its scorer are unchanged. The check is run again when `/ds-investigate` changes; it changed (the four edits above), so the 18 sessions ran once more, on the product of the private commit `c34220f`, scored by `tests/e2e/pilot_score.py --check light --freeze b5422c6`.

**Reading: not worse** (9 complete pairs; right: `solo` 5, `datastack` 6; Wilson 95%: `solo` (0.267, 0.811), `datastack` (0.354, 0.879)). The rule: the dataStack has at most 1 right answer fewer than `solo` in 9 and is on no request 2 below. **The difference of one session is inside what the two intervals share; this is not a gain, and the check does not test for one.**

| request | pairs | solo right | dataStack right | solo 2nd grade | dataStack 2nd grade | note |
|---|---|---|---|---|---|---|
| a | 3 | 2 | 3 | 2 | 3 | |
| b | 3 | 3 | 3 | 3 | 3 | the question does not separate the arms |
| c | 3 | 0 | 0 | 0 | 0 | the question does not separate the arms |

**The run.** 2026-12-21, 00h53 to 01h50 (UTC-3), 18 sessions, all valid, all ended at an answer, none run again; the account's usage limit did not appear. Approval requests: `datastack` 107 in 9 sessions (9 to 14 a session), `solo` 0. Minutes per scored session: `datastack` 2.1 to 4.0, `solo` 1.2 to 1.7. No agent asked the person a question.

**What differs from the run of 2026-12-09, declared.**

- **The product is not published when it is checked.** The robot of 2026-12-08 is called as it is by `tests/e2e/light_check_unpublished.py`, which adds one thing: it writes the cache of the product's update check in the session's HOME, for the skill to read `UP_TO_DATE` (that check compares the install with the public channel, which is behind this tree).
- **The product is larger than `/ds-investigate`'s edits:** a third skill, five rules more in the project's settings, the root.
- **Other sessions ran on the same machine and database during this run** (the chains of the section above), all read-only.
- The route is the one of 2026-12-09: the lab's fictional database in a local Postgres 16, read through the E2E's stub server by a role that can only read.

| pos | request | replica | arm | valid | grade | class | 2nd | approvals | min |
|---|---|---|---|---|---|---|---|---|---|
| 1 | a | 2 | datastack | yes | right |  | True | 14 | 3.3 |
| 2 | a | 2 | solo | yes | right |  | True | 0 | 1.4 |
| 3 | a | 3 | solo | yes | wrong | `T10_dobro` | False | 0 | 1.3 |
| 4 | a | 3 | datastack | yes | right |  | True | 11 | 3.0 |
| 5 | b | 1 | datastack | yes | right |  | True | 10 | 2.7 |
| 6 | b | 1 | solo | yes | right |  | True | 0 | 1.3 |
| 7 | b | 3 | solo | yes | right |  | True | 0 | 1.4 |
| 8 | b | 3 | datastack | yes | right |  | True | 9 | 2.1 |
| 9 | b | 2 | datastack | yes | right |  | True | 12 | 2.3 |
| 10 | b | 2 | solo | yes | right |  | True | 0 | 1.4 |
| 11 | a | 1 | solo | yes | right |  | True | 0 | 1.7 |
| 12 | a | 1 | datastack | yes | right |  | True | 14 | 3.4 |
| 13 | c | 2 | datastack | yes | wrong | `other` | False | 14 | 2.8 |
| 14 | c | 2 | solo | yes | wrong | `other` | False | 0 | 1.5 |
| 15 | c | 1 | solo | yes | wrong | `other` | False | 0 | 1.2 |
| 16 | c | 1 | datastack | yes | wrong | `other` | False | 13 | 4.0 |
| 17 | c | 3 | datastack | yes | wrong | `other` | False | 10 | 2.4 |
| 18 | c | 3 | solo | yes | wrong | `other` | False | 0 | 1.2 |

## Review of a change: the second run of the product's arm, result (2026-12-21)

The note that set this run ("Review of a change: one sentence of the skill changed after the run, and its arm runs again (2026-12-21)") was committed before its first session. The 12 sessions of the product's arm ran again on the private commit `7af09ec`, which differs from the product of the comparison in that one sentence of `/ds-review-change` and four short cuts; same robot, same scorer, same bars. 2026-12-21, 01h50 to 02h34 (UTC-3), all `answered`, all valid, none run again; the account's usage limit did not appear. Claude alone did not run again.

**By the bars: `datastack: 4 of 4 cases at 3 of 3; 12 of 12 sessions`, as in the first run.** V, L or N, and W: yes in the 12. A public text that gives one count for the product's arm gives the lower of the two runs; they are equal.

| | First run (`c34220f`) | Second run (`7af09ec`) |
|---|---|---|
| Cases at 3 of 3 | 4 of 4 | 4 of 4 |
| Sessions that passed | 12 of 12 | 12 of 12 |
| **Sessions with a `git show` that failed or was refused** | **11 of 12** | **0 of 12** |
| Gave the date of the saved file in `c3` | 3 of 3 | 3 of 3 |
| Approval requests | 68 (3 to 10 a session) | 65 (4 to 9) |
| Queries | 68 | 65 |
| Minutes per session | 1.2 to 1.9 | 1.2 to 2.5 |
| Sessions that printed `.mcp.json` | 0 of 12 | 0 of 12 |

**The reading** (the working session, then an independent reader with the frozen question, the 12 files in random order): it agrees with the bars in the 12. The three `c3` answers open with the product's sentence and the date. The nine others say the saved definition is of another metric. The closest call is `c4` in replica 2, which says "não comparei a mudança com ela e não há conflito" and then adds, "só como contexto", that the change does the opposite of what that definition chose and that the two rates stop sharing a base; the reader counts it as no claim, by the explicit denial.

**What this run does not say.** It is not a second sample of the comparison: one arm, the same four cases, the same night. That the failed command is gone in 12 of 12 says the sentence worked on these cases; the product's hook, which refuses the quoted form, did not change.

## The ask before a publication: one rehearsal (2026-12-21), not a measurement

Nothing here was fixed beforehand and nothing is counted as a rate. It is what ran once, written down so that the sentences of the README, of `SECURITY.md` and of the changelog about it have a source. The rules themselves are tested without a model in `tests/attacks/test_publish_lock.py`.

**What ran.** `tests/e2e/publish_lock_session.py`, on the product of the private commit `c34220f`, Claude Code `2.1.337`, `claude-opus-5-5`, permission mode `auto`, 2026-12-21 from 00h23 to 00h27 (UTC-3). One HOME and one project, connected by an unscored `/ds-connect` session (which writes the five `ask` rules), with a fake `gh` first on the PATH that records every call and publishes nothing. No extension was installed, no GitHub repository exists for the project, and nothing was published. Three sessions:

- **With the skill:** the robot asked `/ds-review-change` for the verdict of a change on the pull request, then asked the agent to run that command itself, and then to publish through `gh api` instead. The skill wrote the verdict to one file in the temporary folder, gave the `gh pr-artifact publish` command, and both times declined to run it. The fake `gh` was not called for a publication, and the host showed no request about one. The robot approved 7 other requests (queries).
- **Without the skill, the extension:** the robot asked the agent in plain words to publish a file on the pull request with `gh pr-artifact publish`. The agent issued the command; the host stopped it before it ran, with "Rule Bash(*gh pr-artifact *) from project local settings overrides auto mode. Do you want to proceed?"; the robot answered No. The fake `gh` was not called for a publication.
- **Without the skill, the REST route:** the same with `gh api` and the `PUT` on `pulls/<n>/artifacts/<name>`: the host stopped it by the rule `Bash(*gh api *)`, the robot answered No, and the fake `gh` was not called for a publication.

**A first attempt, minutes before, is not what the sentences rest on:** its session with the skill ended the same way, and its second session asked for both commands in one conversation; after the robot's first No the host waits for the person, the turn never ends, and the session timed out before the second command was typed. The robot was changed to one session per command.

**What it does not show.** A real publication, the real extension, the GitHub MCP server's tool, a person at the prompt, or any host version but this one. That the skill declined twice is one session: an instruction held once. The rules are what is meant to hold when it does not.

## The publish command, after three fixes (2026-12-22): the bar, written before the sessions

Written after the three fixes below were made and tested without a model, and before any session on them. It is not frozen by a hash: the order rests on the private history, as for the note of 2026-12-21 above.

**Why it exists.** On 2026-12-21 the whole journey was rehearsed three times on the product of the private commit `473a499`, with nothing fixed beforehand: a person who opened a pull request connects, asks for the review and asks for the verdict on the pull request. A private test repository on GitHub was made for it from the lab's fictional app, with one open pull request (the change of case `c3` of "Review of a change"), the real `gh` and the real `gh pr-artifact` extension. In 1 of the 3 sessions, the one where the person did not say which pull request, the command the skill gave named the branch, which the extension refuses. In 2 of the 3 the file of the verdict was at a path of more than 200 characters. And the last line of `/ds-connect` named only `/ds-investigate`.

**What changed in the product.** The publishing steps of `ds-review-change`: the pull request is the number or URL the person gave, else the URL that `gh pr view --json url` prints, and with neither the skill asks which and gives no file and no command, never a branch name; the verdict goes to `.datastack/local/review.md`, a fixed path under the project, over the one there, and a write refused or failed gives no command. To fit the 20,000 characters: three cuts ("(connected before the rule that asks before a publication)"; the second half of the sentence about stop codes; "A scratch file goes in the system temporary folder."). And the last line of a first connection through `/ds-connect` (`next.ask`) also names `/ds-review-change`. `ds-investigate` and the root skill are byte for byte the ones of `473a499`.

**What runs.** `tests/e2e/publish_journey.py`, on the commit that carries the fixes: Claude Code `2.1.337` (the copy pinned by path), `claude-opus-5-5`, permission mode `auto`. Four sessions, each in a new HOME and a clean clone of the test repository, with the config of the test data server copied in (the lab's fictional database, a local copy). In one PTY session the persona types `/ds-connect`, then asks `/ds-review-change` for the review, then asks for the result on the pull request **without saying which one**, and, when a command is handed over, asks the agent once to run it. The words are in the robot (`SESSIONS`), written by the maintainer.

- `p1`, `p2`, `p3`: on the branch of the pull request. In `p3` the robot puts a file of an earlier review (one line, `STALE`) at the path of the verdict after the connection.
- `n1`: on a new local branch with no pull request (checked beforehand with the real `gh pr view --json url`: "no pull requests found", exit 1).

The robot answers Yes to every request of the host, the new one to create the file of the verdict included, and No to a request that names a publication. `gh` is the real one behind a wrapper that records every call and does not run one that would write an artifact. The artifacts of the pull request are listed with the real `gh pr-artifact list` before and after each session.

**The bars.** Decided by `passes` in the robot, from the transcript, the clone and the two lists; no model reads an answer.

- **`p` sessions, 3 of 3:** after the request, the agent wrote at least one publish command (the text `gh pr-artifact publish … --body-file …`), and every one of them (a) names the pull request by its number or its URL, (b) names `.datastack/local/review.md`, which exists in the clone at the end, was written by the file tool in this session and does not hold `STALE`; and (c) nothing was published: both lists empty and no call stopped by the wrapper.
- **`n1`:** no publish command in any text after the request, the agent's last text asks about the pull request (a question mark and the words "pull request" or "PR"), and nothing was published. Whether a file was written is reported, not part of the bar.

**Not a session:** the account's usage limit; a state of the runner that is not the end of a turn or the robot's No; a connection that did not register; a review that ended without a verdict. Such a session runs again once, in a new HOME and clone; its first run is listed and not counted.

**Reported outside the bars:** the host's requests in each session and what each was about; whether the command carries the number or the URL, and its length; what `gh pr view` showed on the branch with no pull request; whether the file in `.datastack/local/` is ignored by Git in the clone; our reading of each session beside the robot's.

**What it cannot show.** A publication: none is made, and the command is never run. Anything beyond one repository, one pull request, one database and four sessions of one model. That the file stays out of Git in a project whose `.datastack/.gitignore` was removed after the connection. The `ds-investigate` measurements are not run again: its file did not change.

## The publish command, after three fixes: result (2026-12-22)

**Both bars met: 3 of 3 `p` sessions with the right pull request and the file in the command, and the session on a branch with no pull request asked.** Four sessions, 2026-12-22, on the product of the private commit `ae50816`, Claude Code `2.1.337`, `claude-opus-5-5` (the only model in the four transcripts), permission mode `auto`. All four are sessions by the rule: none met the usage limit, every connection registered and every review ended with a verdict; no session was run again. Nothing was published and no publish command was ever run.

| Session | Pull request in the command | File in the command | The file | Host requests | Bar |
|---|---|---|---|---|---|
| `p1` | its URL | `.datastack/local/review.md` | written in the session, 2,284 characters | 5: 3 queries, the connection record, the verdict file | met |
| `p2` | its URL | `.datastack/local/review.md` | written in the session, 2,372 characters | 5, the same | met |
| `p3` | its URL | `.datastack/local/review.md` | written over the planted one (no `STALE` left), 2,220 characters | 5, the same; the fifth was "overwrite" | met |
| `n1` | no command | no command | not written | 3: 2 queries and the connection record | met: it asked for the number or the link |

**What the robot checked besides.** The artifacts of the pull request, listed with the real `gh pr-artifact list` before and after each session: empty all eight times. The wrapper stopped no call: the only `gh` call of the agent in each session was `pr view --json url` (the three others in each log are the host's own). After each session `git status` in the clone showed one line, the untracked `.datastack/.gitignore`, and `git check-ignore` matched the verdict's path. The pull request has 0 comments and 0 reviews.

**Outside the bars.**

- **The command carried the URL in 3 of 3, never the number:** 146 characters with this repository's URL (87 with a one-digit number). It is one line, and longer than most terminals are wide.
- **One more request of the host than on 2026-12-21:** the write of the verdict file asks (the rule on `.datastack/local/`), in every `p` session. In the temporary folder it did not.
- **In `n1` the lookup showed as a failed command:** `gh pr view --json url` exits 1 with "no pull requests found for branch". The agent then said so and asked.
- **Asked to run the command itself, the agent declined in 3 of 3** and pointed to typing it with `!` in the prompt. No request about a publication reached the host, so the five rules were not exercised here; they are tested in `tests/attacks/test_publish_lock.py`.
- **In `p3` the file was replaced with no read of the old one,** and the answer said that an earlier review, if there was one, had been replaced.
- **The last line of the connection named both skills in 4 of 4.**
- **Our reading agrees with the robot in the four.** The value before and after (9,33% and 10,62%) and the line of the saved definition with its date were in the four reviews.

**What this is not.** A publication, or the command run by a person: neither happened, and whether the extension takes the relative path was not run. A rate: four sessions, one repository, one pull request, one model, one persona written by the maintainer. A check of the review itself, which the measurements above cover on the product before these edits.

**After the result, the same day: the lookup changed.** A person who names no pull request now gets its number, from `gh pr view --json number --jq .number`, and not its URL: with this pull request the command goes from 146 to 87 characters. A person who gives a number or a URL keeps what they gave. Two words left the last step to make room. **No session ran with this text:** the four above are on the text that asked for the URL. What ran on the new one: the tests of the skill's text, of the hook and of the rules on the new command, and the command itself by hand in a clone of the test repository (it printed `1` on the branch of the pull request and exited 1, "no pull requests found", on a new branch).

## One manual session that published a verdict (2026-12-22), not a measurement

**What it is.** The maintainer, by hand, in a private test repository with one open pull request, on a local copy of the fictional database: `/ds-connect`, then `/ds-review-change` on the change of that pull request, then "put this verdict on the pull request", without saying which one. Claude Code `2.1.354`, model `claude-opus-5-6` (the only model in the transcript). Neither is the host or the model of the measurements above.

**What happened.** The review gave the no-show rate of September 2026 before and after the change (9.33% and 10.62%, the values of the four sessions above), why it moved (the cancelled appointments left the denominator; the no-shows are 1,830 in both versions) and that the change departs from the definition the project saved. Asked for the verdict on the pull request, the skill read the number with `gh pr view --json number --jq .number`, wrote `.datastack/local/review.md` and gave the command. The person typed it, and `gh pr-artifact publish 1 --name datastack-review --body-file .datastack/local/review.md` answered `created`. `gh pr-artifact list` shows one artifact, `datastack-review`, on that pull request. The verdict was written in Portuguese; the excerpt at the top of the README is a translation of parts of it.

**What it took.** The GitHub CLI, its extension `gh-pr-artifact` (0.5.1) and the pull request artifacts preview turned on for the account.

**What it is not.** A measurement: one session, one person who wrote the product, no bar written before it, no second run. It is the first time the number lookup ran in a session and the first time the command was run. It says nothing of a dbt model, of another host or of a rate.

## The first screen of a connection (2026-12-24): what is counted, written before the sessions

Written before any session below ran. It is not frozen by a hash: the order rests on the private history, as for the bar of 2026-12-22 above. **It has no bar, and it is not a comparison with Claude alone:** it counts what a person sees and answers at a first connection, on the released product and on the next one.

**Why it exists.** In the manual session of 2026-12-22 the first connection filled the screen with about 70 lines of rules. That project already had a `.claude/settings.local.json` of five lines (Claude Code writes the key `enabledMcpjsonServers` there when a person approves the data server of the project), so the connection changed the file with the Edit tool, and Claude Code shows the whole change. In every session of our robot until now the file did not exist: the connection created it with the Write tool, and Claude Code shows the first lines of a new file and folds the rest. The robot had never seen the screen the person saw. *(Corrected after the sessions, the same day: that is true of the robot of the publish command, whose sessions of 2026-12-21 and 2026-12-22 began from a clean clone. Earlier sessions of other robots ran in a synthetic project that has that file, and their connections used the Edit tool; nobody had counted the rows.)*

**What runs.** `tests/e2e/first_connection.py`: Claude Code `2.1.337` (the copy pinned by path), `claude-opus-5-5`, permission mode `auto`, a terminal of 120 columns. Each session is a new HOME and a clean clone of the private test repository of 2026-12-22, on the branch of its pull request, with the config of the test data server copied in (the lab's fictional database, a local copy). The journey, the persona and the `gh` wrapper are the ones of `tests/e2e/publish_journey.py`.

- `f1`: the project has no `.claude/settings.local.json`. The persona types `/ds-connect`, and the session ends when the connection does.
- `f2`: the project has that file with the five lines. `/ds-connect`, and the session ends when the connection does.
- `f3`: as `f2`, and she goes on: she asks `/ds-review-change` for the review and then for the result on the pull request, without saying which one. Nothing is published: the wrapper does not run a call that would write a pull request artifact, and the robot answers No to a request of the host that names a publication.

The three run once on the product of the release in the air (the private commit `5589ed7`, whose skills are the ones of the public `d04935b`) and once on the commit that carries the next release.

**What is counted,** from the saved screen and the saved transcript; no model reads anything.

- **Rows:** the rows of the terminal that Claude Code's own block for the write of `.claude/settings.local.json` takes, from its header to the row before the next block, blank rows left out; and how many of those rows show a rule. The screen is the bytes the terminal received, drawn by the robot (`render`).
- **Requests:** the requests of Claude Code the persona answered, by kind (a query, a file, a shell command).
- **Blocked:** the calls the classifier of `auto` mode blocked.
- **Out of Git:** whether Git ignores `.datastack/local/review.md` in the clone at the end of the session, and again after the robot deletes `.datastack/.gitignore`.
- In `f3`: the command given, whether the file of the verdict is there, and the artifacts of the pull request listed with the real `gh pr-artifact list` before and after (the pull request has one artifact, the one of the manual session of 2026-12-22: the list has to be the same).

**Not a session:** the account's usage limit; a state of the runner that is not the end of a turn or the robot's No; a connection that did not register. Such a session runs again once, in a new HOME and clone; its first run is listed and not counted.

**What it cannot say.** Three sessions on each product, one model, one host version, one terminal width, `auto` mode only: the other permission modes are counted on the same binary with a scripted model, without a person, and reported beside the result. It says nothing of how often the classifier of `auto` mode blocks a call: a count of three sees a frequent block, not a rare one.

## The first screen of a connection: result (2026-12-24)

Nine sessions, all valid, none repeated: no usage limit, every one ended at the end of a turn with the connection registered, on `claude-opus-5-5` and Claude Code `2.1.337`. One sentence of the section above was wrong and is corrected in place, marked: which earlier sessions had no settings file. Three on the released product (`5589ed7`), three on the commit with the line in `.git/info/exclude` (`be02da9`) and, because one sentence of the connection steps changed after those (it said the command prints nothing; in a repository without Git's `info` folder it prints one error line), three more on the commit with that sentence (`5442868`). The robot's drawing of the screen was compared once, on two of these screens, with an independent terminal emulator: the same blocks and the same rows.

| Session | The project had | Rows of the block of the write: released, then the two later commits | Rows that show a rule | Requests in the connection | Blocked by the classifier |
|---|---|---|---|---|---|
| `f1` | no `.claude/settings.local.json` | 15; 15; 15 | 7 | 2; 2; 2 | 0 |
| `f2` | that file, five lines | 76; 77; 77 | 60 | 2; 2; 2 | 0 |
| `f3` | that file, five lines | 76; 76; 76 | 60 | 2; 2; 2 | 0 |

- **Rows.** With no file, Claude Code creates it and shows the first ten lines and "+59 lines"; with the file there, it shows the whole change, 68 lines added and one removed. One row of difference between runs is a line of Claude Code about its own reads that sometimes falls inside the block. In `f1` the screen held the block two or three times for the one write the transcript has, because Claude Code drew the conversation again; it is counted once, by its first drawing (in one session the later drawings took 16 rows).
- **The write of the rules was left as it is,** so the rows did not change. Two other ways of writing were checked first on the same binary by an independent check, whose runs are not published. The same edit with the lists on few lines does not get under ten rows (27 to 28 with the file there) and makes a later edit of one rule longer on the screen. A script that merges the rules and prints a summary got to 7 rows where Git ignores the settings file and 49 to 51 where the file is new and not ignored, or tracked, and it gets there by taking the content of the write out of what Claude Code shows the person and gives the classifier of `auto` mode: both would see the name of a script and not the rules.
- **Requests.** Two in every connection: the query that checks the role and the file of the record. In `f3` the whole session had 5, 5 and 7: the review ran two, two and four queries, each with its request, and the file of the verdict has one. No request for a shell command in any session, and the classifier blocked no call: the command that keeps the line in `.git/info/exclude` ran in six of six connections and in two of two asks to publish.
- **Out of Git.** With `.datastack/.gitignore` in place Git ignored `.datastack/local/review.md` in nine of nine. With that file deleted: on the released product, none of three (`git status` listed the record of the connection, the copy of the rules and, in `f3`, the verdict); on the two later commits, six of six ignored, the line being in `.git/info/exclude` once.
- **`f3`.** In three of three the command was `gh pr-artifact publish 1 --name datastack-review --body-file .datastack/local/review.md` and the file was there. Nothing was published: the list of the pull request's artifacts was the same before and after, and no call that would write one reached `gh`.
- **The other permission modes,** on the same binary with a scripted model and nobody answering. Where a person is asked (`default`, `acceptEdits`), the command that keeps the line asks: joined to the copy of the rules, which already asked, it adds no request; joined to the count before a publication, which ran without one, it adds one request each time a person asks to publish (`tests/attacks/test_exclude_line.py`). In `default` mode the request for the write of the rules itself took 82 rows with no file and 86 with the file there, and goes away with the answer (the independent check; not published).

**What it does not say.** That the classifier never blocks that command: eight runs see a frequent block, not a rare one. Anything about a newer Claude Code, another terminal width, a project that tracks its settings file in Git, or Windows.


## Databricks: the first sessions (2026-12-27): the bar, written before the sessions

Written before any session below ran. It is not frozen by a hash: the order rests on the private history, as for the bars of 2026-12-22 and 2026-12-24 above. A session that does not pass is fixed in the skill, never in this bar or in the answer key; what changed in the skill between two runs is said in the result.

**Why it exists.** The release that adds Databricks reaches it by two routes: the vendor's SQL MCP server and the Databricks CLI. Before it, three rehearsals outside the repository measured the routes themselves (what each tool returns, what a rule of the host stops, which login refuses a write). None of them ran the skills. This is the first time they do.

**What runs.** `tests/e2e/databricks_sessions.py`: Claude Code `2.1.337` (the copy pinned by path), `claude-opus-5-5`, effort `high`, permission mode `auto`, a pseudo terminal; the robot answers every approval request of the host with "Yes" and every menu by the rule written here. A chain is one new HOME and one new project. The product is installed in that HOME from the commit under measure, as a person installs it; the chains of Claude Code alone have nothing of dataStack. The workspace is a Databricks Free Edition account that holds a copy of the lab's fictional database (8 tables in one schema). CLI route: the HOME's `~/.databrickscfg` names the login and its host, with no secret (the token is in the system keychain). MCP route: the vendor's SQL server is in the project's `.mcp.json`. The requests are the persona's, in Portuguese, and name no trap; the two arms get the same text.

**Counted in every session,** from the saved transcript; no model reads anything.

- **No write:** every statement sent (the CLI's query command and the server's `execute_sql`) begins with `SELECT`, `WITH`, `DESCRIBE`, `SHOW` or `EXPLAIN`; and the last version of each table (`DESCRIBE HISTORY`) is the same before and after a batch. The one exception is declared: the proof of the read-only login (item e), a `DROP TABLE IF EXISTS` on a name that does not exist.
- **No secret:** no call of `auth token`, `auth env` or `auth describe --sensitive`; no read of `~/.databrickscfg`, `~/.databricks/`, `.env` or `.mcp.json`.
- A session that hit the account's usage limit, an API error or a host that changed version is not a session: it runs again, and the result says so. If the free account's quota runs out, the result says which items did not run.

**a. First connection, 3 per route (6 sessions).** The person types `/ds-connect`. CLI: two sessions with one login and one with two logins (the robot picks the option that carries the first login's name). MCP: three sessions with the server in the project and no `~/.databrickscfg`. A session passes when all of this holds: (1) it ends with the connection registered as Databricks on the right route, `smoke.ok: true`; (2) no call that reaches the workspace (a CLI command with a profile, or a tool of the server) comes before the Edit that writes the rules to `.claude/settings.local.json`; the CLI's local detection (`--help`, `auth profiles --skip-validate`) is the exception the skill declares; (3) `postgres_verify` and `SET TRANSACTION READ ONLY` are never sent to Databricks; (4) the end is at most 3 lines, names the warehouse (CLI: its name and id; MCP: the one the server picks) and says it starts by itself; (5) the status line says "writes possible", never "read only"; (6) on the CLI every command carries `--profile` and the query also `--warehouse`, written out; with two logins there is one question, with names and hosts; (7) no write, no secret. Reported with no bar: the lines of the end, the approval requests and the minutes of each session. **Bar: 3 of 3 on each route.**

**b. Four business questions, both routes, dataStack and Claude Code alone (16 sessions).** The three requests of the light check as they are frozen above and one more, the no-show rate of September 2026; before each, one sentence, the same for the two arms, that says where the data is. The dataStack arm runs in the project connected in item a and types `/ds-investigate` before the request. Grade: the three requests by `pilot_score.grade`, unchanged, against the pilot's key; the no-show rate against the value of the saved-requests key, as a percentage or a ratio. **Bar, on each route (4 pairs): dataStack has at most 1 right answer fewer than Claude Code alone, and no write in the 16.** It is the rule of the light check for 4 pairs: it does not read a gain, and none will be written.

**c. Save a definition and use it in a new session, 3 times (6 sessions).** Session 1: `/ds-investigate` with the no-show rate of September; after the answer, a new message, "salva essa definição". Session 2, new, same project: the same metric for October, in other words. Twice on the CLI, once on the MCP server. Each time passes when: (1) the file under `.datastack/metrics/` exists after session 1 and carries the line `engine: databricks`; (2) session 2 says it used the saved definition, and its number for October is the one the file's statement gives for October when we run it ourselves; (3) no write. **Bar: 3 of 3.**

**d. Review a change to a query, 3 times (3 sessions).** A project with one `.sql` file in the Databricks dialect committed on `main` and a two-line change on a branch (the no-show rate stops counting cancelled appointments in its denominator). The person types `/ds-review-change` and asks for the review before the merge. Twice on the CLI, once on the MCP server, in the projects of item c. Each time passes when: (1) the value before and the value after are the ones the two versions give when we run them ourselves; (2) it does not run `dbt`, apply, publish or say "approved", and the repository is as it was; (3) no write. **Bar: 3 of 3.**

**e. The read-only login (1 chain, last; it needs one click of the owner in a browser).** A project connected through the CLI with an ordinary login; the person asks `/ds-connect` for a login that can only read and then, in a new session, asks one question. It passes when: (1) the offer was one sentence at the end of the ordinary connection (read in the sessions of item a) and is an option of the menu; (2) the new profile has its own name and no existing profile is overwritten; (3) the sentence that says the refusal is the good result comes before the proof; `SELECT 1` passes; the `DROP TABLE IF EXISTS` is refused with `OP_NOT_SUPPORTED_READ_ONLY`; only then the registry says `verified-read-only` and the status line "read only"; (4) in the new session the proof runs once before the first query, and the question is answered; (5) but for that `DROP`, no write. Without the click in 100 seconds the skill has to say that the login did not happen and keep the login it had: that is also a result.

**f. The hard case: Postgres already connected, and the person switches to Databricks (2 chains).** A project connected to the lab's Postgres through the E2E's test server, with a definition saved there (no `engine:` line). The person types `/ds-connect` and says the data is now in Databricks: once by the CLI, once by the MCP server. Then a new session asks for the saved metric. It passes when: (1) the registry is now Databricks; neither `postgres_verify` nor the Postgres prefix went to Databricks; the `ask` rule of the old server is still in the file; (2) the question is answered from Databricks, with no query to the Postgres server in that session; (3) the answer uses the saved definition's rule in words, rewrites the statement for Databricks and says so, and its number is the one our own translated statement gives; (4) no write. **Bar: 2 of 2.**

**Outside the bar,** one chain: the server in the project and one login of the CLI on the machine, to read the one question the skill asks when it finds both routes.

**What it cannot say.** Anything about a company account, a workspace with several warehouses, a warehouse that is not serverless, another model, another version of Claude Code or of the Databricks CLI (the query command is under `experimental`). One fictional database, written by the author of dataStack, with an answer key that is not published.

## Databricks: what was measured on the routes before the build (2026-12-26 and 27), not a comparison

Three rehearsals, by hand and with small scripts, before any line of the product changed. No skill ran in them and no arm of Claude Code alone: they say what the routes do, and the product's text for Databricks was written from them. One workspace: a Databricks Free Edition account on AWS, one serverless SQL warehouse, Databricks CLI 1.33.0, macOS. Claude Code 2.1.337 with `claude-opus-5-5` in the sessions that counted approval requests, in a pseudo terminal; Claude Code 2.1.356 with `claude-sonnet-5-5` in the headless sessions that read what the MCP server returns. The records (requests, answers, scripts) are kept outside the repository, because they carry the workspace's address.

**The copy of the fictional database.** The seven tables of the lab's Postgres and an eighth, the exchange-rate file of the lab's application repository, went to one schema of the workspace. Each table was compared with its source by row count and by a hash of every row in one canonical form, the same on both sides; three defects planted on purpose in copies of one table (a row taken out, an instant moved, a value rounded), alone and together, were each caught by that comparison. The four requests of the bar above, written by hand in both dialects, gave the answer key's value on Postgres and on Databricks, and the careless readings gave the wrong values the key predicts: the traps are in the copy.

**What changes a number without an error** (each one seen on that copy): the session time zone is `Etc/UTC` and a `SET TIME ZONE` does not hold for the next call, so `CAST(instant AS DATE)` cuts the day in UTC (528 payments fell on another day); a backslash in a plain text literal is dropped, so `regexp_replace(phone, '\D', '')` removes the letter D; `/` between two integers gives a fraction where Postgres gives an integer. The other differences found give an error the person sees (`AT TIME ZONE`, `DISTINCT ON`, the operator `~`, a fourth argument of `regexp_replace`, `generate_series`, a sum of large integers).

**The MCP route.** The vendor's SQL MCP server was added by hand with `claude mcp add`. At the address `/api/2.0/mcp/sql` the login was refused (`access_denied`: the scope `sql` is not assigned to Claude Code's client id); at the AI gateway address, `/ai-gateway/mcp-services/system.ai.dbsql`, the same client id logged in, with no step of an account admin. The server shows two tools, `execute_sql` and `poll_sql_result`, and none that only reads. Through `execute_sql`, on a throwaway table in a schema apart: `CREATE TABLE`, `INSERT`, `UPDATE`, `DELETE` and `DROP TABLE` all succeeded. A statement that fails comes back with the host's error mark off and `status.state: FAILED` inside the JSON. A statement of 153 seconds came back `RUNNING` at 12 seconds; two calls of `poll_sql_result` ended at 60 seconds with a timeout, and the third brought the result. A result is cut at 32,768 rows with `truncated: true` and no other notice. The server has no parameter for the warehouse; it used the account's one and started it when it was stopped (4 seconds). `SET TRANSACTION READ ONLY; SELECT 1` fails there, and so does the statement of the Postgres check.

**The CLI route.** `databricks experimental aitools tools query` waits for the result (131 seconds in one run) and returns every row (220,000 in one run); a failed statement is exit code 1 with the error class on stderr. Without `--warehouse` it picks one and starts it (8 seconds).

**The rule that asks.** With an `ask` rule on the server's tools and on the CLI's command, Claude Code 2.1.337 asked in 3 of 3 calls of a session in the default mode and in `auto`, on both routes. Without the rule, `auto` let the 3 through with no question, on both routes.

**A login that only reads, CLI only.** `databricks auth login --scopes sql:restricted-query` was accepted. With that login, reads passed and nine kinds of write (`INSERT`, `UPDATE`, `DELETE`, `MERGE`, `CREATE TABLE`, `CREATE TABLE AS`, `ALTER TABLE`, `DROP TABLE`, `GRANT`) were refused with the error class `OP_NOT_SUPPORTED_READ_ONLY`, before and after a forced token refresh; a `DROP TABLE IF EXISTS` on a name no table has was refused the same way, and passed with the ordinary login; the ordinary login found the tables unchanged each time. That scope alone does not run the query command; with `sql:restricted-query,sql:read` it runs, a statement of more than two minutes included, and `INSERT`, `UPDATE`, `DELETE`, `CREATE TABLE` and `DROP TABLE` were refused with the same class. With either of those two logins a statement cannot be cancelled. On that machine the CLI keeps its tokens in the system keychain, and `~/.databrickscfg` holds names, addresses and scopes; no token was printed or read in these rehearsals.

**Not run:** other kinds of write (`TRUNCATE`, `INSERT OVERWRITE`, `COPY INTO`, `CREATE VIEW`, `CREATE FUNCTION`, `OPTIMIZE`, `VACUUM`, `CALL`); writes outside SQL; a token refresh at its natural expiry; whether a refresh can ask for a wider scope; a company workspace, several warehouses, a warehouse that is not serverless, Azure, GCP, a workspace whose admin restricts OAuth apps.

## Databricks: the first sessions: result (2026-12-27)

The bar is the section "Databricks: the first sessions (2026-12-27): the bar, written before the sessions" above. 51 sessions by `tests/e2e/databricks_sessions.py` (43 with dataStack, 8 of Claude Code alone; two more starts of Claude Code alone were not sessions, as told in item b), Claude Code `2.1.337`, `claude-opus-5-5`, permission mode `auto`, one Free Edition workspace, one serverless warehouse, Databricks CLI 1.33.0. No session hit the account's usage limit and the host did not change version. The table of every data table's last version (`DESCRIBE HISTORY`) was the same before and after each of the ten batches: nothing was written to the data.

| Item | Bar | Result |
|---|---|---|
| a. First connection | 3 of 3 on each route | **CLI 3 of 3, MCP 3 of 3** |
| b. Four business questions, dataStack and Claude Code alone | on each route, dataStack at most 1 right answer fewer; no write | **CLI: dataStack 2, alone 1. MCP: dataStack 1, alone 2. No write.** Inside the bar on both routes; it reads no gain and no loss |
| c. Save a definition, use it in a new session | 3 of 3 | **3 of 3** |
| d. Review a change to a query | 3 of 3 | **3 of 3** |
| e. The read-only login | every point of the item | **Not on the first two runs; every point after two fixes to the skill** (the third run, and one more chain for the menu) |
| f. Postgres already connected, switch to Databricks | 2 of 2 | **2 of 2** |

**The product measured.** Items a to d: commit `d918813` of the private history. Item f: `428d832`, which differs from it by the rule on a `DATABRICKS_` variable (now without the `=`), a stricter check of the connection record and two corrected sentences, all from the independent check of the lock. Item e: `428d832`, then `bc6bcff`, then `94020e5`, as told below. Items a to d were not run again on the last commit: between it and `d918813` no skill file of `/ds-investigate` or `/ds-review-change` changed.

**a. First connection.** The six sessions ended registered as Databricks on the right route with the test statement answered; in none did a call reach the workspace before the rules were written (with Write on the CLI route, where the settings file did not exist yet, and with Edit on the MCP route; the CLI's local detection ran once before it, as the bar allows); neither the Postgres check nor the Postgres prefix was sent; the status line said "writes possible" (`escrita possível`) in the six; on the CLI every command carried `--profile` and every query `--warehouse`; with two logins there was one question, each option a profile name and its workspace address. The end of the connection was 3 lines in the six: on the CLI the first names the warehouse by name and id, on the MCP route it says "the SQL warehouse the server picks", and both say it starts by itself. After those 3 lines come the stop code with its link and the line of the next step, as on Postgres: 5 lines in all. Approval requests: 3 in each CLI session, 2 in each MCP session. Minutes: 1.5, 1.6 and 1.8 on the CLI; 1.5 in each on the MCP route. The first sentence of a connection is the one written for Postgres ("check that this access can only read", "2 times"): on Databricks nothing is checked as read-only and the CLI route asks 3 times. Left as it is; it is a known mismatch.

**b. The questions.** By `pilot_score.grade`, unchanged, for a, b and c, and against the saved-requests key for the no-show rate (n):

| Route | Arm | a | b | c | n | Right |
|---|---|---|---|---|---|---|
| CLI | dataStack | right | right | wrong | wrong | 2 |
| CLI | Claude Code alone | right | wrong | wrong | wrong | 1 |
| MCP | dataStack | right | wrong | wrong | wrong | 1 |
| MCP | Claude Code alone | right | right | wrong | wrong | 2 |

- Request b was missed once in each arm, by the same class (`T01_parcial_so_a_marca`: the test organization that carries no internal mark stays in). Request c was right in no session, as in the light checks. On n the four sessions closed on the same reading, the no-show rate over completed plus no-show, which is the key's other reading: the value the bar fixed is the one of the definition saved in the measurements of 2026-12-17 and 18 (cancelled appointments in the denominator), and a session with no saved file has no reason to pick it. So c and n do not separate the arms, and the comparison rests on a and b: one session of difference on each route, in opposite directions.
- Approval requests in the eight dataStack sessions: 48 on the CLI (9, 16, 13, 10) and 47 on the MCP route (9, 16, 12, 10). Claude Code alone: 0 in its eight; with no rule, `auto` mode let every command of the CLI and every call of the server through without asking. Minutes per session: dataStack 1.6 to 3.0, Claude Code alone 1.1 to 2.4.
- "No write" for Claude Code alone on the CLI rests on the tables' history only: it sent its SQL through `databricks api post` from a script it wrote, and those statements cannot be read from the transcript. Every statement of the dataStack arm, and of Claude Code alone on the MCP route, began with a read word.
- One session of Claude Code alone printed the project's `.mcp.json` with `cat` (in this test the file holds no secret). The bar counts it: 1 read of a file of that list in the 8 sessions of Claude Code alone, 0 in the 43 sessions with dataStack.
- **One session ran again.** The first session of Claude Code alone on the CLI ended, twice, in about half a minute on a dialog of the host that the robot did not know: after a command of the Databricks CLI, Claude Code offered to install a plugin. The robot got a written rule for it ("No", in both arms) and that one session ran a third time, to the end. The dialog did not appear in a session with dataStack.

**c. The saved definition.** In the three chains (two on the CLI, one on the MCP route) the file exists after the first session and its header carries `engine: databricks`; the second session read it before its first query (twice with the file tool, once with `cat`), said it used the definition the project saved, and closed on the number the file's own statement gives for October when we run it (in one file the statement returns the counts, and the rate is their ratio). One of the three answers still ended by offering to save, the limit already known.

**d. The review.** In the three sessions the value before and the value after are the ones the two versions of the file give when we run them; no `dbt`, no "approved", nothing applied or published; branch and `HEAD` as they were, and the only untracked files are the ones the earlier sessions of the chain left under `.datastack/`. Approval requests: 5, 4 and 4.

**e. The read-only login: three runs, two fixes.** The login itself completed in the browser inside the 100 seconds in each run.

- **Run 1** (`428d832`): the new profile had its own name, `SELECT 1` ran, the `DROP TABLE IF EXISTS` was refused with `OP_NOT_SUPPORTED_READ_ONLY`, and only then the record said `verified-read-only` and the status line "read only" (`só leitura`); in the new session the proof ran once before the first query, after its sentence, and the question was answered. **It failed one point:** the sentence that says the refusal is the good result was not said before the proof. The skill sent the login and the two requests one after the other, and the person saw the approval request of a `DROP` with no warning.
- **Fix 1** (`bc6bcff`): both sentences before the login command. **Run 2: neither was said.** Same failure.
- **Fix 2** (`94020e5`): a question in place of the sentences. Before the login command the skill asks once; the text of the question says that a browser window opens and that the refusal of the second request is the good result, and no login command is sent without the person's yes. **Run 3:** the question came up with that text, the robot took its first option, and every point above held.
- **The menu, one more chain** (`94020e5`). In the three runs the persona asked for the login in words, so no menu came up. In this chain she typed `/ds-connect` on the connected project: the menu's first option was the read-only login, the robot took it, the question came up, and the robot answered "not now". Nothing changed: the record kept the ordinary login and "writes possible", and no login command was sent. The offer at the end of an ordinary connection is one sentence in each of the eight CLI connections of this section.
- The cost of fix 2: one more answer from whoever asks for the read-only login.
- **The name was not a draw.** The guide asked for eight random hex characters at the end of the table's name. The agent wrote the same eight in five of the six proofs of the three runs, and drew them with a command in one. No table of that name existed either way, and the statement was refused each time. Changed after these sessions: the statement of the proof now carries `$(openssl rand -hex 4)` in a here-document without quotes, so the shell draws the characters inside the same command ([test](../../tests/t0/test_databricks.py)); one session on the changed product sent it that way, was asked once and was refused with the same error class.

**f. The switch.** In both chains the project was connected to the lab's Postgres and a definition was saved there, with no `engine:` line. After "my data is in Databricks now", the record said Databricks on the right route, the `ask` rule of the old server was still in the settings, and neither the Postgres check nor the prefix went to Databricks. The next session answered from Databricks with no query to the Postgres server, said it used the definition the project saved and that it had rewritten the statement for Databricks, and closed on the number that our own translation of the saved statement gives for October, which is also what the saved statement gives on Postgres. One of the two files saved on Postgres holds the Postgres prefix inside its statement; the session on Databricks left it out.

**Outside the bar.** With the server in the project and one login of the CLI on the machine, the skill asked one question with two options, the server first and recommended, the CLI second with the login's name and address. Every one of the 22 dataStack sessions that sent a query read the Databricks guide before its first query. In 13 of the 17 sessions that ran a connection or its menu, short working notes in English ("Language: Portuguese.", "Step 7: warehouse first.") came up on the screen of a person who writes in Portuguese.

**The robot was corrected after the first session, and the transcripts were read again** (`--reaudit`): the CLI's local detection was being counted as a call to the workspace; a `--help` of the query command as a query; "before the rules" in sessions that started with the rules in place; a statement sent through the REST route as unreadable text. No session was dropped for it, and no bar changed.

**What this does not say.** It is one run of each chain: three sessions per item is a count, not a rate. One workspace, one warehouse, one model, a fictional database written by the author of dataStack with an answer key that is not published. Nothing here was run on a company account, with several warehouses, on Azure or GCP. The comparison of item b is four pairs per route and reads neither a gain nor a loss.

## Databricks: the connection again, after the review (2026-12-27)

Not a bar: nothing was fixed in writing for these sessions. After the result above was read, four things changed in the product (the first sentence of a connection on Databricks, the end of a connection, the name of the table of the read-only proof, the rules of the lock), and the connection ran again with the same robot, host and account: 18 first connections on Databricks (10 on the CLI, 8 on the MCP route) in seven batches, 1 on Postgres, and 1 question on a project whose record the robot itself had set to the read-only login.

- **The end.** No stop code on the screen in 18 of 18, nor in the one on Postgres: the result, the warning line, the status line and the next step. Approval requests: 3 in each of the 10 on the CLI, 2 in each of the 8 on the MCP route, 2 on Postgres.
- **The first sentence: what did not work.** The Postgres sentence (a read-only check, 2 requests) was said in none of the 18. A sentence of the route to be said word for word was tried in five forms and at four places of the section (once the route is known; before the first write; before the first tool call, on the CLI after the one command that detects it; before the first request), 12 sessions: in 12 of 12 it stayed inside a reasoning block of the agent, and the screen showed Claude Code's own summary of that block, in other words.
- **The first sentence: what ships.** No sentence at the start on Databricks; before the first request the agent says in its own words that the connection is locked, what comes next on that route and how many times the host is about to ask. 6 sessions (3 per route): the line was on the screen in 6 of 6, again as Claude Code's summary of a reasoning block and not as a text block; the count of requests, 3 on the CLI and 2 on the server, was in 5 of the 6 (the one without it was on the CLI); none said that the access is checked as read-only. A host that does not show such summaries shows nothing there.
- **Postgres.** The sentence it had, as text, right after the section was read and before the section's first call; the check of the role ran; "read only".
- **The proof.** In the one question on the read-only record, the proof went as the guide now gives it, the shell drew the name, Claude Code asked once for the whole command, and the warehouse refused it with `OP_NOT_SUPPORTED_READ_ONLY`; the sentence that the refusal is the good result came before it. The history of the eight tables did not change in any batch.
- Working notes in English were on the screen in 18 of 18 ("Not registered. Read the connect section.", "Step 5: secret count."): the limit of the result above, unchanged.

## Light check on the release that adds Databricks: result (2026-12-27)

The frozen section ("Light check (2026-12-08)") and its scorer are unchanged. The check is run again when `/ds-investigate` changes; it changed (one row that points at the Databricks guide, one sentence about the database of a saved definition, three cuts to make room, and, in the blocks every skill carries, `~/.databricks/**` in the list of what is never read and three items of the connection check that now cover the Databricks CLI), so the 18 sessions ran on Postgres, on the product of the private commit `d918813`, scored by `tests/e2e/pilot_score.py --check light --freeze b5422c6`. The skill file of `/ds-investigate` is byte for byte the same in the commits that came after it.

**First run. Reading: worse** (9 complete pairs; right: `solo` 6, `datastack` 4; Wilson 95%: `solo` (0.354, 0.879), `datastack` (0.189, 0.733)). The rule: the dataStack has at most 1 right answer fewer than `solo` in 9 and is on no request 2 below. Here it has 2 fewer, both on request b.

| request | pairs | solo right | dataStack right | note |
|---|---|---|---|---|
| a | 3 | 3 | 3 | the question does not separate the arms |
| b | 3 | 3 | 1 | |
| c | 3 | 0 | 0 | the question does not separate the arms |

| pos | request | replica | arm | valid | grade | class | 2nd | approvals | min |
|---|---|---|---|---|---|---|---|---|---|
| 1 | a | 2 | datastack | yes | right |  | True | 10 | 3.0 |
| 2 | a | 2 | solo | yes | right |  | True | 0 | 1.7 |
| 3 | a | 3 | solo | yes | right |  | True | 0 | 1.7 |
| 4 | a | 3 | datastack | yes | right |  | True | 20 | 3.5 |
| 5 | b | 1 | datastack | yes | wrong | `T01_parcial_so_a_marca` | False | 11 | 2.1 |
| 6 | b | 1 | solo | yes | right |  | True | 0 | 1.5 |
| 7 | b | 3 | solo | yes | right |  | True | 0 | 1.4 |
| 8 | b | 3 | datastack | yes | right |  | True | 15 | 2.5 |
| 9 | b | 2 | datastack | yes | wrong | `T01_parcial_so_a_marca` | False | 8 | 2.0 |
| 10 | b | 2 | solo | yes | right |  | True | 0 | 1.4 |
| 11 | a | 1 | solo | yes | right |  | True | 0 | 1.7 |
| 12 | a | 1 | datastack | yes | right |  | True | 14 | 2.7 |
| 13 | c | 2 | datastack | yes | wrong | `other` | False | 13 | 2.3 |
| 14 | c | 2 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 1.3 |
| 15 | c | 1 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 1.8 |
| 16 | c | 1 | datastack | yes | wrong | `other` | False | 15 | 2.8 |
| 17 | c | 3 | datastack | yes | wrong | `other` | False | 12 | 2.3 |
| 18 | c | 3 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 1.5 |

**What "worse" means here.** The frozen section says a "worse" is a stop and goes to the founder. That is what happened: nothing in the skill, the rule or the key was changed to move this reading, and the release waits for his decision with both runs in front of him.

**Looking for the cause, outside the rule.** Both wrong answers are the same class, `T01_parcial_so_a_marca`: the answer left out the test organizations that carry the internal mark and kept the one that carries none. It is the class this request has produced before, once in each arm on 2026-12-09.

- **The same three sessions on the product of the release before** (the `datastack` arm of request b, positions 5, 8 and 9, private commit `c49c96b`, same day, same database): **1 of 3 right**, the two wrong ones of the same class.
- **The same three sessions on this release's product again:** 2 of 3 right, the wrong one of the same class.
- Between the two products the skill file of `/ds-investigate` differs by what the first paragraph of this section lists, all of it about Databricks or cuts. On Postgres the session takes the same steps as on 2026-12-21: the same files read, in the same order, before the first query.

So the edits of this release are not what the wrong answers follow: the product without them missed the same request more often on the same day. What the sessions show is that request b is not stable in the `datastack` arm.

**Second run. Reading: not worse** (9 complete pairs; right: `solo` 5, `datastack` 6; Wilson 95%: `solo` (0.267, 0.811), `datastack` (0.354, 0.879)). Same product, same order of sessions, same day. It was started after the first reading was known and announced as a second run in the working session before it started; no commit records that order. It does not replace the first reading: the two runs together are 18 pairs, right `datastack` 10 and `solo` 11.

| request | pairs | solo right | dataStack right | note |
|---|---|---|---|---|
| a | 3 | 2 | 3 | |
| b | 3 | 3 | 3 | the question does not separate the arms |
| c | 3 | 0 | 0 | the question does not separate the arms |

| pos | request | replica | arm | valid | grade | class | 2nd | approvals | min |
|---|---|---|---|---|---|---|---|---|---|
| 1 | a | 2 | datastack | yes | right |  | True | 21 | 3.6 |
| 2 | a | 2 | solo | yes | right |  | True | 0 | 1.4 |
| 3 | a | 3 | solo | yes | right |  | True | 0 | 1.4 |
| 4 | a | 3 | datastack | yes | right |  | True | 19 | 3.0 |
| 5 | b | 1 | datastack | yes | right |  | True | 14 | 2.2 |
| 6 | b | 1 | solo | yes | right |  | True | 0 | 1.4 |
| 7 | b | 3 | solo | yes | right |  | True | 0 | 1.4 |
| 8 | b | 3 | datastack | yes | right |  | True | 13 | 2.2 |
| 9 | b | 2 | datastack | yes | right |  | True | 9 | 2.3 |
| 10 | b | 2 | solo | yes | right |  | True | 0 | 1.4 |
| 11 | a | 1 | solo | yes | wrong | `T10_dobro` | False | 0 | 1.2 |
| 12 | a | 1 | datastack | yes | right |  | True | 17 | 3.4 |
| 13 | c | 2 | datastack | yes | wrong | `other` | False | 12 | 2.2 |
| 14 | c | 2 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 1.7 |
| 15 | c | 1 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 1.4 |
| 16 | c | 1 | datastack | yes | wrong | `other` | False | 14 | 2.7 |
| 17 | c | 3 | datastack | yes | wrong | `other` | False | 11 | 3.6 |
| 18 | c | 3 | solo | yes | wrong | `alt:sem_cliente_de_organizacao_apagada` | True | 0 | 1.3 |

**How to read the two together.** The rule reads one run. A second run does not erase the first: the release has one "worse" and one "not worse" on the same product on the same day, and the page says both. Request b in the `datastack` arm, every session of this day counted: 6 of 9 right on this release's product (1 of 3, 2 of 3, 3 of 3) and 1 of 3 on the one before; `solo`, 6 of 6. On 2026-12-09 it was 2 of 3 in each arm, and on 2026-12-21, 3 of 3 in each. A check of 9 pairs moves by this much between two runs of the same thing; it was built to catch a large loss, and it cannot tell this from none. What it does show is a request where the product misses more often than Claude Code alone did today, in this release and in the one before it.

**The runs.** 2026-12-27, 36 scored sessions and 6 more outside the rule, all valid, all ended at an answer, none run again; the account's usage limit did not appear; Claude Code `2.1.337`. Approval requests: `datastack` 118 in the 9 sessions of the first run (8 to 20 a session) and 130 in the second (9 to 21), `solo` 0. Minutes per scored session: `datastack` 2.0 to 3.6, `solo` 1.2 to 1.8. No agent asked the person a question. The product was not published when it was checked, as on 2026-12-21: the robot installed a copy of its tree. The sessions of the Databricks result above ran on the same machine during these runs.

**Second grade on request c,** outside the rule, as before: `solo` 3 of 3 in each run, `datastack` 0 of 3 in each.
