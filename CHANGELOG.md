# Changelog

One entry per version: what changed and what was measured. The version rule is in [CONTRIBUTING.md](CONTRIBUTING.md#versions).

## 0.1.1 (2026-12-24)

Finishing only: no new capability. One more place keeps the connection's files out of Git, the troubleshooting page covers `/ds-review-change`, and the README's reading of the check is one clause shorter.

**What changed**

- **`.datastack/local/` stays out of Git without the `.gitignore`.** Until now only `.datastack/.gitignore` kept the record of the connection and a saved verdict out of Git; with that file deleted, `git status` listed them. The connection now also keeps one line, `**/.datastack/local/`, in the repository's own `.git/info/exclude`, added only when it is not there, and `/ds-review-change` checks it again before it writes a verdict to a file. It is one command joined to one each step already ran. Outside a Git repository it does nothing; in a linked worktree the line goes to the main repository's file; a project in a subfolder is covered. "Undo" leaves the line. A project connected before this release gets it the next time it asks to publish a verdict or the connection copies its rules again. In a repository without Git's `info` folder the line is not added and one error line shows. [README](README.md#security), [docs/privacy.md](docs/privacy.md#what-datastack-writes-on-your-machine).
- **`/ds-review-change`**, five short cuts to make room for that command, each a phrase the skill says elsewhere; no rule left. The skill file is 19,990 characters, inside the 20,000 it has to fit.
- **[docs/troubleshooting.md](docs/troubleshooting.md#reviewing-a-change)** has a section for `/ds-review-change`: the line "I could not tell what this change does to...", the line about the missing rule before a publication, and what to do when the publish command fails (the GitHub CLI, its extension `gh-pr-artifact`, the preview on the account). The skill has no stop code of its own, and the page says so.
- **README, "Measured":** the reading of the check a skill has to pass is now "not worse than Claude Code alone"; the words "no gain shown yet" left the README and stay in the [summary of the measurements](docs/eval/prereg-fatia1.md#summary-of-the-measurements), which the README links. No claim of gain was added, and the test of the README still refuses the same words.
- **The page of the measurements** has a title that covers the whole page, without a version number. No frozen section and no hash changed.
- **The first screen of a connection was left as it is.** When the project already has a `.claude/settings.local.json`, Claude Code shows the whole change, about 76 rows, 60 of them rules. Two other ways of writing the rules were checked and neither kept: one does not get under ten rows, and the other gets there by taking the rules out of what Claude Code shows the person and gives the classifier of `auto` mode. The count and the reasons are in the [result](docs/eval/prereg-fatia1.md#the-first-screen-of-a-connection-result-2026-12-24).
- **The version rule** in [CONTRIBUTING.md](CONTRIBUTING.md#versions) and the README now names a fix on top of a `0.X.0`: `0.0.X` and `0.X.Y` with Y above zero fix or clarify; `0.X.0` adds a capability. The rule did not change; the text did not say it.
- `/ds-investigate`: its skill file is byte for byte the one of the release before. Only the connection steps every skill carries changed.

**What was measured**

- [The first screen of a connection](docs/eval/prereg-fatia1.md#the-first-screen-of-a-connection-result-2026-12-24), what is counted written before the sessions, no bar and no comparison with Claude Code alone: nine sessions from a clean clone, with the real model in `auto` mode, three on the release before and six on this one (three of the six before one sentence of the connection steps changed). Rows of the block that writes the rules: 15 with no settings file and 76 or 77 with one, on both products (the one row is a line of Claude Code about its own reads). Requests in a connection: 2 before and 2 after, in nine of nine. The classifier of `auto` mode blocked no call. With `.datastack/.gitignore` deleted, Git ignored the verdict's file in none of three sessions before and in six of six after. One session of each three went on to ask for the verdict on a pull request: the command was given, the file was there and nothing was published.
- The cost of the new line where a person is asked (`default` and `acceptEdits` modes), against the pinned Claude Code binary with a fake API (`tests/attacks/test_exclude_line.py`): none at the connection, where the command it joins already asked; **one more request each time you ask to publish a verdict,** because the count it joins there ran without one. It is a known cost of this release.
- **The "not worse" check was not run again.** The sessions it scores start already connected: the connection steps that changed run before them, in a step of the harness that is not scored, and the skill file of `/ds-investigate` did not change by one byte.
- An independent read of the README, the troubleshooting page and the privacy page with two questions (a false sentence; a number that differs between two places) found five places that the new line had made false or incomplete; they were fixed before this release.
- Small, and one of a kind: one model (Claude Opus 5.5), Claude Code 2.1.337, a terminal of 120 columns, one private test repository on the fictional database, requests in Portuguese.

## 0.1.0 (2026-12-23)

A third skill: `/ds-review-change`, which reads a change to a query file before the merge. With it, an ask before anything is published on a pull request, and four edits to `/ds-investigate` from what the measurement of 2026-12-18 found.

**What changed**

- **`/ds-review-change`** (new). It takes the changed file as it was at the base commit (`git show`) and as it is in the working tree, runs each version whole inside one read statement on the connected data, and says what the change does to the number: the value before and after, why, and whether it differs from a definition the project saved for that metric, with the date of the file. A finding is a question, the query, the result and what it means; "no change" is a finding. In a dbt model only `ref()` and `source()` are resolved; anything else is reported as unclear, saying what blocked it. It is told never to run `dbt`, never to write to the database, never to apply a fix and never to call a change "approved".
- **Publishing the verdict on a pull request.** Only when you ask: the skill writes the verdict to `.datastack/local/review.md` (kept out of Git by the `.gitignore` that `/ds-connect` writes; Claude Code asks you before the write, and a second review replaces the file) and gives you the `gh pr-artifact publish` command. The command names the pull request by the number or URL you gave, else by the number that `gh pr view --json number --jq .number` prints for the branch; with neither, the skill asks which one and gives no command. It is told not to run it. That alone is an instruction, so `/ds-connect` now also writes five `ask` rules: `gh pr-artifact`, `gh api`, any command that names `pr-artifact` or `pulls/*/artifacts`, and a pull request artifact tool of a GitHub MCP server. A project connected by an earlier version gets them when you ask the skill to publish, or on the next `/ds-connect` run that touches the connection. What the rules stop and what they do not is in [SECURITY.md](SECURITY.md#known-limits) and in the README's Security section; every `gh api` call now asks first, reads included.
- **`/ds-investigate`**, four edits: a saved file holds for the metric of its title and no other; the saved files are read before the first query of the question; no offer to save when the answer used a saved definition; the rule of the person's language names the progress lines. Two short phrases were cut to keep the skill inside 20,000 characters ("in the person's language" in the heading of the answer, which the language rule already says, and "never a version rewritten or tidied afterwards").
- The last line of a first connection through `/ds-connect` now also names `/ds-review-change`.
- The root skill routes a change to review to the new skill; the hook that refuses reads of `.env` and `.mcp.json` now also runs in it.
- README: it opens with the review of a change, on demo data, and an excerpt of a verdict that went to a pull request; the new skill and what publishing needs (the GitHub CLI, its extension `gh-pr-artifact` and the pull request artifacts preview turned on for the account); the Security row and its limit. The table of the measurements, the comparison with Claude Code alone, its readings and its caveats moved word for word to the [summary of the measurements](docs/eval/prereg-fatia1.md#summary-of-the-measurements), with the rows and caveats of the measurements below; the README keeps the link, the reading in one sentence and the limits that affect who uses it. [docs/hosts.md](docs/hosts.md#reviewing-a-change) says what was run (a plain SQL query file; one publication, by hand) and what was not (a dbt model). [docs/privacy.md](docs/privacy.md) says what the new skill reads and writes.
- The [preregistration](docs/eval/prereg-fatia1.md) has two more frozen sections with their scorers and robots (`tests/e2e/review_score.py`, `review_sessions.py`, `saved_fix_score.py`, `saved_fix_sessions.py`), a robot for the publication rehearsal (`publish_lock_session.py`) and one that runs the "not worse" check on a tree that is not published yet (`light_check_unpublished.py`); `python tools/frozen_hash.py` now prints eleven hashes.

**What was measured**

- [Step 0, before the skill was written](docs/eval/prereg-fatia1.md#review-of-a-change-step-0-result-2026-12-20): Claude Code alone on four small changes to a query file, three sessions each, run before the skill's file was written (the check of the publication rules ran at the same time). The rule fixed beforehand: if it passed the four cases in 3 of 3, the skill would not be written. By the bars it passed 1 of 4 (7 of 12 sessions); by our reading of the answers, 3 of 4, with the fourth turning on how "departs from" is read. Its values before and after were right in 12 of 12. The skill was written.
- [The comparison](docs/eval/prereg-fatia1.md#review-of-a-change-result-2026-12-21), same four cases, three sessions each, two arms, 24 sessions. By the bars the product passed the four cases in 3 of 3 (12 of 12 sessions) and Claude Code alone three of the four (11 of 12; 10 of 12 by our reading of the answers). **No gain is claimed:** the section fixed no verdict of gain, both arms gave the right values in every session, the difference is one session of one case, and the same arm of Claude Code alone went from 7 to 11 of 12 between its two runs. The product gave the date of the saved definition in 3 of 3 sessions of the case that departs from it. It asked for approval 68 times in its 12 sessions; Claude Code alone, 0.
- One sentence of the skill changed after the comparison, with four short cuts to make room. In 11 of the product's 12 sessions a `git show` of the earlier version had failed on screen before the session went on (the shell cut a variable in the 11, and in 7 of them the product's own hook also refused a quoted form); every one of them still met the bars. The skill now names the form that runs, and [the product's arm ran again](docs/eval/prereg-fatia1.md#review-of-a-change-the-second-run-of-the-products-arm-result-2026-12-21), with the note written before its sessions: 12 of 12 by the bars, and 0 of 12 sessions with a failed `git show`. Claude Code alone did not run again. The "not worse" check and the saved-definition run are on the product before that sentence; `/ds-investigate` is byte for byte the same.
- [The saved files asked in ten ways, again](docs/eval/prereg-fatia1.md#saved-definition-the-four-fixes-result-2026-12-21), 84 sessions on the edited `/ds-investigate`, the bars fixed beforehand and no second round. Read before the first query: 30 of 30 sessions (28 of 30 on 2026-12-18); bar met. No offer to save after a saved definition was used: 24 of 30; **bar not met**, and it is a limit in the README. A neighbouring rate: the rule marked 6 of 12 answers, so **the bar is not met by its count**; by our reading and an independent recount, 0 of the 12 say they used the saved definition (the six say they did not, "não a usei", words the rule does not skip), and 0 of 6 attendance sessions took its denominator (2 of 6 on 2026-12-18). Progress lines in English, a word count with no bar: 2 of 42 sessions with the file and 4 of 42 without (2 and 15 on 2026-12-18). Reuse: 30 of 30 sessions, and all three sessions for 10 of 10 requests; with no saved file, another reading in 30 of 30. The control is the same product with no file, not Claude Code alone.
- [The "not worse" check, run again](docs/eval/prereg-fatia1.md#light-check-run-again-on-the-next-product-result-2026-12-21) because `/ds-investigate` changed: not worse, the product 6 of 9 and Claude Code alone 5 of 9. One session of difference; the check cannot tell that from none. Approval requests: 107 in the product's 9 sessions.
- [The publish command, in four sessions](docs/eval/prereg-fatia1.md#the-publish-command-after-three-fixes-result-2026-12-22) on a private test repository with one open pull request, the bar written before them: a person connects, asks for the review and asks for the verdict on the pull request without saying which. In 3 of 3 the command named the pull request by its URL and the file `.datastack/local/review.md`, which was there; on a branch with no pull request the skill asked which one and gave no command. Nothing was published and the command was never run. After these sessions the skill was changed to look up the number of the pull request, not its URL, so that the command is shorter; no session ran with that text. A rehearsal the day before, on the earlier steps, had given a branch name in 1 of 3. The review and `/ds-investigate` measurements above are on the product before these edits; `/ds-investigate` is byte for byte the same.
- The ask before a publication: 12 attack cases against the pinned Claude Code binary with a fake API (`tests/attacks/test_publish_lock.py`: the forms that are stopped, in `auto` and with permissions bypassed, and four forms that pass, pinned as a known limit), and [one rehearsal](docs/eval/prereg-fatia1.md#the-ask-before-a-publication-one-rehearsal-2026-12-21-not-a-measurement) of three sessions with the real model in `auto` mode and a fake `gh` on the PATH. In it the skill wrote the file, gave the command and declined twice to run it; in the sessions without the skill the agent tried `gh pr-artifact publish` and the `gh api` call, Claude Code asked first, the robot answered No, and the fake `gh` was never called for a publication. **Not checked: the ask on a real publication, and the real name of the GitHub MCP server's artifact tool.**
- [One manual session](docs/eval/prereg-fatia1.md#one-manual-session-that-published-a-verdict-2026-12-22-not-a-measurement), not a measurement: the maintainer, by hand, on Claude Code 2.1.354 and another model than the measurements (`claude-opus-5-6`), in a private test repository with one open pull request. It connected, reviewed the change (the no-show rate of September 2026, 9.33% before and 10.62% after), found the pull request without being told which, and the person ran the command: the verdict was created as an artifact of that pull request. One session, no bar written before it; it is the first session with the number lookup and the first time the command was run.
- Outside any bar, counted afterwards: Claude Code alone printed the project's `.mcp.json` through the shell in 12 of 12 sessions of Step 0 and 12 of 12 of the comparison (in the test repository it holds no secret); the product's arm, 0 of 12.
- Small, and one of a kind: one model (Claude Opus 5.5), Claude Code 2.1.337, one fictional database on a local Postgres through a test data server, requests in Portuguese, one night. The product measured was not published, so the robot installed a copy of its tree. The review cases are small changes (one to three lines added, one or two removed) and were written by the team that wrote the skill. No session ran on a dbt model.
- Tests, run in the tree of this release on macOS: 767 static, 109 against a real Postgres, 37 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.

## 0.0.8 (2026-12-18)

Metric Lock, measured wider: the saved definition of one rate, asked in fourteen ways. No skill, no hook and nothing of `./setup` changed. What is new is the measurement, the counts the README gives because of it, and one limit it found.

**What changed**

- README, [Metric Lock](README.md#metric-lock): a line with the new counts, and a line with the limit: nothing in the product decides which metric a saved file applies to. The model does, from the file's name and the request.
- README, [Measured](README.md#measured): one new row, one sentence and one caveat.
- The [preregistration](docs/eval/prereg-fatia1.md) has a fourth frozen section, "Saved definition, more requests (2026-12-18)", and its result. Its scorer (`tests/e2e/saved_requests_score.py`), its robot (`tests/e2e/saved_requests_sessions.py`) and the test of the scorer on made-up answers (`tests/t0/test_saved_requests_score.py`) are in the repository; `python tools/frozen_hash.py` now prints seven hashes.
- `tests/t0/test_readme.py` holds the new counts of the README to the result page.

**What was measured**

- [The saved files a day later, asked in ten ways](docs/eval/prereg-fatia1.md#saved-definition-more-requests-result-2026-12-18), fixed in writing before the sessions. The three files the product saved in the measurement of 2026-12-17 (the 0.0.6 entry) went into new projects, and a robot asked for the same rate with the request of that measurement, six rewordings and three other months, three sessions each. The new session started from the saved definition in 28 of 30 sessions, and in all three sessions for 8 of 10 requests. The 2 sessions that fell short failed one bar: they listed the tables and columns of the database before they read the saved file. After that they said the definition and its date, asked nothing and closed on its rate, as the other 28 did.
- The control was the same product in a project with no saved file, not Claude Code alone: there the same requests closed on another reading in 29 of 30 sessions.
- A neighbouring rate, with the no-show definition saved (cancellation and attendance, two wordings each, 12 sessions): 3 sessions said they used the saved definition by the words the rule lists, all three in attendance, and none closed on the no-show number. Reading the 12 answers, 6 say they used the saved definition or its rules. In 2 of the 6 attendance sessions the answer took the saved definition's denominator; with no saved file, 0 of 6 used it. That was fixed beforehand as a count and not a failure, because both denominators can be defended.
- By the rule fixed before the run, a public text gives these counts and does not say "in every session".
- Small, and one of a kind: one metric, one model (Claude Opus 5.5), Claude Code 2.1.337, one fictional database on a local Postgres through a test data server, requests in Portuguese, one evening. The files were a day old, written by the product and not edited, and saving was not run again. A second metric that was considered was not measured.
- All 84 scored sessions were valid; none was run again and none was discarded. Approval requests: 613 in the 84 sessions, 249 in the 42 with the file and 364 in the 42 without.
- The "not worse" check was not run again: no skill changed.
- Tests, run in the tree of this release on macOS: 644 static, 109 against a real Postgres, 25 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.

## 0.0.7 (2026-12-18)

The saved definition gets a name: Metric Lock. Only the README changed, with one line of its test, the version and this entry. No skill, no hook and nothing of `./setup` changed, and nothing new was measured.

**What changed**

- README: a new section, [Metric Lock](README.md#metric-lock), right after the demo. "The package-lock of your metrics": a lockfile pins the version of a package, and Metric Lock pins the definition of a metric you approved. Say "save" after an answer, and `/ds-investigate` is written to keep that definition in a file of your project (`.datastack/metrics/`) and to start from it when you ask for that metric again. The promise is the same definition for the same question, as an instruction the skill follows: nothing enforces it. It is not the same number, and not a right number.
- `tests/t0/test_readme.py` holds the list of the README's sections, and the list has the new one.
- The name is in the README, in this entry and in that line of the test, and nowhere in the skills. On screen they still say "definition" and "saved", and [SECURITY.md](SECURITY.md#known-limits) and the entries below still say "a saved definition": it is the same file and the same behaviour. It is not the read-only lock of the connection.

**What was measured**

- Nothing new. The section gives the reuse counts of [the measurement of the entry below](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17): a new session started from the saved definition in 3 of 3 pairs in the run that counts and 1 of 2 in a first run that was discarded, 4 of 5 together. The second request asked for the same rate in another month, with no definition.
- The control was the same product in a project with no saved file, not Claude Code alone: there the same request closed on another reading, 3 of 3 in the run that counts. One model (Claude Opus 5.5), one fictional database.
- The "not worse" check was not run again: no skill changed.
- Tests, run in the tree of this release on macOS: 629 static, 109 against a real Postgres, 25 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.

## 0.0.6 (2026-12-17)

The saved definition, measured. `/ds-investigate` was already written to keep a definition in a file of your project when you ask, and to start from it in a new session; until now that had no measurement. No skill, no hook and nothing of `./setup` changed: what is new is the measurement and the counts the README gives because of it.

**What changed**

- README: the answer to "Does \"save this definition\" last?" still says the skill "is written to" do it, and now gives the measured counts beside that; the Measured table has two new rows, one bullet and one caveat in place of "it has no measurement".
- [SECURITY.md](SECURITY.md#known-limits) says in so many words that a saved definition is data the skill is told to read as data, that nothing checks what the file holds or how it got there, and that only a database role that can only read stops a statement in it that writes.
- The [preregistration](docs/eval/prereg-fatia1.md) has a third frozen section, "Saved definition (2026-12-17)", and its result. Its scorer (`tests/e2e/saved_score.py`) and its robot (`tests/e2e/saved_sessions.py`) are in the repository; `python tools/frozen_hash.py` now prints five hashes.
- A `.gitleaksignore` with one line. The export of a release runs a secret scanner, and it read one constant of the new scorer as a key: the SHA-256 of the answer-key file, which stays out of the repository. That hash is not a secret, and the frozen scorer cannot be edited to rename it. A test holds the file to that one line.

**What was measured**

- [A saved definition, in a new session](docs/eval/prereg-fatia1.md#saved-definition-result-2026-12-17), fixed in writing before the sessions: 3 of 3 pairs in the run that counts, 1 of 2 in a first run that was discarded. A robot gave its own definition of a rate, got the answer and typed "salvar"; in a new session it asked for the same rate in another month with no definition. In the three pairs the answer read the saved file before its first query, said the definition and the date of the file, asked nothing and closed on the number of the saved definition. The same request in a project with no saved file closed on another reading, 3 of 3.
- One bar of that measurement failed: 2 of the 3 files the skill saved were longer than the 30 lines its guide sets (34 and 39). Their shape was otherwise the guide's, and the new sessions used them.
- When the month's data broke a saved rule (two rules written by the robot, each dated before a known defect of the fictional database): the answer gave the number by the saved rule, the corrected one and what broke, 6 of 6. With no saved file the product also named both defects by itself, 6 of 6, so this shows that a saved definition did not hide a defect, not that it finds more.
- Not a comparison with Claude Code alone, and small: one model (Claude Opus 5.5), Claude Code 2.1.337, one fictional database, requests in Portuguese, one day. The data server was a test server over a local Postgres 16 with the lab's data, not a vendor's server. The product was installed as the README says, from `stable`.
- A first run of the same sessions was discarded whole after the machine that runs the robot slept in the middle of it. That is more than the frozen rule allows. By its letter those sessions count, and reuse is 4 of 5: one new session of the first run queried the schema before it read the saved file. So the README keeps "is written to", as the rule fixed beforehand says for anything less than 3 of 3. Both saved files of that run were over 30 lines, and the session the sleep interrupted has no answer.
- Approval requests: 204 in the 21 scored sessions, 5 to 16 per session.
- The "not worse" check was not run again: no skill changed.
- Tests, run in the tree of this release on macOS: 629 static, 109 against a real Postgres, 25 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.

## 0.0.5 (2026-12-16)

The refusal of `git diff`, `git show` and `git log -p` now gives the command that runs, and three ways a file name was hidden from the hook are closed. The hook changed (`bin/ds-hook`, `bin/ds-hook-guard.sh`); no skill and nothing of `./setup` did.

**What changed**

- In a session that loaded a dataStack skill, a `git diff`, a `git show` or a `git log -p` without the two exclusions is refused in every repository, as before. The refusal used to give a search (`git grep` with the two exclusions). It now gives the diff itself, ready to run: `git diff -- ':(top,exclude,glob)**/.env*' ':(top,exclude,glob)**/.mcp.json'`, with the note that the same two exclusions work for `git show`, `git log -p` and `git format-patch`, and the form for a stash (`git stash show -p` takes no exclusions). [docs/troubleshooting.md](docs/troubleshooting.md) has the message.
- `git -C <folder> diff` was refused even with the two exclusions. With `-C` and one literal folder before the subcommand it now runs; the exclusions count from the top of whatever repository that folder is in. It has the gaps the same command has without `-C` ([SECURITY.md](SECURITY.md#known-limits)).
- Three forms that printed `.env` or `.mcp.json` and were not refused are now refused: a redirection between the reader and the name (`cat 2>&1 .env`), a name after a substitution (`cat $(true) .env`), and a backslash and a line break inside the name. Commands that read nothing are refused with them: one that names such a file after a substitution (`$(…)`, backquotes, `<(…)`) or a closing parenthesis, as the first command inside a substitution, or after the `&` of a redirection such as `2>&1` (`ls $(pwd)/.env`, `x=$(ls .env)`).
- Nothing that was refused before is let through, but for `git -C` with the two exclusions: the hook cuts a command where it always did, and the three fixes only add refusals.
- Found on the way, as old as the hook, and not closed; each is written in [SECURITY.md](SECURITY.md#known-limits): a git command with a substitution or a redirection that holds a `&` before its subcommand (`git 2>&1 diff`), a name behind `<>` or `>|`, a name glued to a substitution in double quotes, a `#` glued to a substitution (`cat $(true)# .env`), a split name after a comment line that ends in a backslash, a here-string fed to a shell, the lines after a `<<` in a comment, and, in a repository that tracks one of those files, `git status -v`, `git diff --check`, `git cat-file -p <id>` and a few more.

**What was measured**

- The first-run sentence of the README, in a fresh HOME that had no `~/.claude/skills`, no `~/.agents` and no `~/.datastack`, on Claude Code 2.1.337, started with no permission flag, which came up in `auto` mode: it installed 0.0.4 from `stable` in one turn of 23 seconds (32 seconds from the launch of Claude Code to the end of the turn), with one approval request (the host's, to read `./setup` before running it; auto mode accepted the three shell commands), and `/ds-investigate` was listed and loaded in that same session, with no `/reload-skills` and no restart. One run counts; one before it never reached the model (its login had expired).
- 1,251,473 commands through the hook of 0.0.4 and through this one (the shell commands recorded in the Claude Code sessions of the maintainer's machine, the test battery, and seven families of generated ones): with the `git -C` line put back as it was, this hook lets through none that 0.0.4 refused. With the line, what it lets through and 0.0.4 did not is `git -C` with the two exclusions.
- Two independent checks, each given the two versions of the hook and not the author's conclusion. The first found that a first version of these fixes let through commands that 0.0.4 refused, each printing the file (five families, such as `grep ''` followed by a backslash, a line break and ` .env`); the fixes were redone so that they only add refusals. The second found no such command over about 2.4 million generated ones, and ran 1,479 `git -C` commands beside their `cd` form in bash and zsh: none printed the content of a secret file.
- The answer `ds-investigate` gives was not measured again: no skill changed.
- Tests, run in the tree of this release on macOS: 618 static, 109 against a real Postgres, 25 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.

## 0.0.4 (2026-12-12)

The README, as a visitor sees it. No skill, no hook and nothing of `./setup` changed.

**What changed**

- The demo GIF ([docs/assets/demo.gif](docs/assets/demo.gif)) was recorded again and is drawn at twice the scale (1719 by 1435 pixels, from 860 by 718), so a high-density screen does not blur it. It is one real session of our test robot on the fictional database of our test lab, recorded on 2026-12-12 on Claude Code 2.1.337 with dataStack 0.0.3 installed from `stable`. The session took 116 seconds and plays in 26: the wait is sped up, the answer is held on the screen for reading, and its 8 approval requests are not shown. Nothing the session printed was changed, but for 46 no-break spaces that are drawn as plain spaces.
- Two things were settled before the recording, not edited out of it. The session's folder has a neutral name. And between the connection and the question Claude Code was opened 8 times in the session's fresh HOME, with no message: a new HOME shows a launch announcement on the start screen 3 times, then a promotion 3 times, and then neither (the last 2 of the 8).
- README: the skills table is now a list, one block per skill, that fits a phone (the command, what it is for, and one line each for what it reads, writes and is told never to do); the GIF and the transcript share one caption, and the notes under the transcript are titled "About the transcript"; the two sentences that named v0.0.1 say "today" and "this release", and the seal of the file route in docs/hosts.md is "not part of this release"; [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/troubleshooting.md](docs/troubleshooting.md) follow, in the sentences that named v0.0.1 or that seal, and so does the quick-start report form; the pilot is "of the version before our first release" in the Measured table and its caveats; the list of planned skills was reordered; the mark of what is planned is ⏳; the badge of the tests reads "tests" (the workflow was renamed, its file was not), and the legend of the seals, here and in [docs/hosts.md](docs/hosts.md), says "passes the tests".
- `.gitattributes` tells GitHub's language bar that the `.tmpl` files are Markdown.

**What was measured**

- Nothing new. The session of the GIF is a rehearsal: no answer key grades it. Its total, 15,406, is the one of the README's transcript.
- Its side readings are not those of the session of the 0.0.3 GIF: this one says 3,112 completed appointments have only the older date field and that counting by UTC gives the same 15,406; that one said 3,114 and 15,408.
- Two sessions were recorded. The first, with the launch announcement counted as seen in the HOME's configuration, also answered 15,406; its start screen showed the promotion, and it was not used.
- Tests, run in the tree of this release on macOS: 615 static, 109 against a real Postgres, 21 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.

## 0.0.3 (2026-12-12)

Docs and the README test that goes with them. No skill, no hook and nothing of `./setup` changed.

**What changed**

- The README has a demo GIF ([docs/assets/demo.gif](docs/assets/demo.gif)): one real session of our test robot on the fictional database of our test lab, recorded on 2026-12-11 on Claude Code 2.1.337 with dataStack 0.0.2 installed from `stable`. The session took 106 seconds and plays in 25: the wait is sped up, the answer is held on the screen for reading, and its 7 approval requests are not shown. Nothing the session printed was changed, but for 30 no-break spaces that are drawn as plain spaces (the tool that makes the GIF draws them as a small figure).
- The top of the README says the first result: the version before 0.0.1, never released, was right in 0 of 15 against 10 of 15 for Claude Code alone.

**What was measured**

- Nothing new. The session of the GIF is a rehearsal: no answer key grades it. Its total, 15,406, is the one of the rehearsals of 2026-12-09 that the README quotes.
- Three sessions were recorded for the GIF. The first two asked a shorter question ("How many appointments were completed in September 2026?"). The first ran on the stand-in install of our test harness, which was offered an upgrade that an install from `stable` is not offered; it answered in Portuguese, 15,406, and was not used. The second answered 15,404: it took out 2 exact duplicates, which the other runs keep and show as a side reading. The third asked the question of the README's transcript and is the GIF.
- Free tests, run in the tree of this release on macOS: 614 static, 109 against a real Postgres, 21 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.

## 0.0.2 (2026-12-11)

Tests and CI only. Apart from the version number, no file of the product changed: the skills, `bin/` and `./setup` are those of 0.0.1.

**What changed**

- Three tests depended on the author's machine and failed in the [first run of the free tests on GitHub](https://github.com/fex-leocadio/datastack/actions/runs/48912499450), on the commit of 0.0.1:
  - the test of the listing of saved definitions ran `zsh` without checking that it is installed; it now skips where it is not (the Ubuntu runner);
  - the test that `./setup` keeps the mode of the settings file under GNU `stat` used a stand-in for `stat` that only worked on macOS; it now works on Linux too. `./setup` itself kept the mode on the Ubuntu runner;
  - the test of the throwaway keychain of our end-to-end test harness is skipped when `CI` is set: the keychain could not be made on GitHub's macOS runner, and the cause was not investigated yet. It still runs on a local machine.
- One test had the version number written in it and failed on the new one; it now reads `VERSION`.
- The Windows jobs left the free tests workflow. On the Windows runner the tests stopped before running any test (the test harness imports Unix-only modules), and the comment in the workflow said they ran. No real session was run on Windows ([hosts](docs/hosts.md)); the jobs come back when there is support.

**What was measured**

- In that first run the tests against a real Postgres passed on Ubuntu and macOS; the static tests failed on the three tests above (2 on Ubuntu, 1 on macOS) and on no other.
- The two tests fixed for Linux, in a Linux container (the `python:3.12` image: GNU `stat`, no `zsh`): the static tests ran with 599 passed and none failed.
- Free tests, run in the tree of this release on macOS: 613 static, 109 against a real Postgres, 21 attack cases against the pinned Claude Code binary (2.1.337) with a fake API.
- The "not worse" check was not run again: no skill changed.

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
