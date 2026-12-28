"""T0: the lists and numbers of the README, against the repository.

The public page lists what exists, what does not and what is planned. What is checked here against the tree itself:
the skills list against the skill folders; the planned list against them; the two support tables against the rows
and seals of docs/hosts.md, in both directions; the line of the top that says what exists today and what is planned
against the marks of those tables; the rows of the table of the measurements and the counts the code below names
(108 approval requests, the second grade on request c, 12 of 16) against their source pages; the
refusal it prints against the hook, by running it; each cited line of bin/ds-hook against the mode its row names;
the links and anchors against the files; the badges and links of the top as whole markdown.

What is NOT checked: the prose. The demo, the caveats, the dates and the model of the measurements, the legend of the
seals, the sentence of what does not exist, the cells that say what a skill reads or writes or what was run, the
security table, what each row of the hook table says the mode does, and the FAQ are read by a person and by an
independent check before each release; no test here would fail if one of those sentences stopped being true. The
check for a claim of gain is a list of words, not a reading. Since the tone pass of 2026-12-10 (HQ) one rule of form
is pinned too: the top carries no limit. From 2026-12-10 to 0.1.0 the page also said the reading "no gain shown" once;
since 0.1.1 (HQ, 2026-12-23) the README gives the reading as "not worse than Claude Code alone" and nothing more, and
the words "no gain shown" stay where the counts are, in the summary of the result page. No promise of gain took their
place: the list of words below did not change.

Since 2026-12-22 (HQ, with the release that added /ds-review-change) the page opens with the review of a change, on
demo data, and the table of the comparison with Claude Code alone, its readings and its caveats live in the result
page, in "Summary of the measurements", word for word: the checks of those numbers below read that section, and the
README is checked for the link, for the one sentence of reading and for carrying no count of the comparison."""
import json
import os
import re
import struct
import subprocess
import sys

import pytest

pytestmark = pytest.mark.t0

SEALS = ("full", "experimental", "not tested", "not supported", "not part of this release", "planned")


def _text(root, rel):
    return (root / rel).read_text(encoding="utf-8")


def _section(text, title):
    """The body of the `## title` section."""
    m = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert m, f"no section '## {title}'"
    return m.group(1)


def _tables(text):
    """Every markdown table of a text, as a list of rows; a row is a list of cells, header first, no separator row."""
    tables, rows = [], []
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                rows.append(cells)
        elif rows:
            tables.append(rows)
            rows = []
    return tables


def _table(text, first_header):
    found = [t for t in _tables(text) if t[0][0] == first_header]
    assert len(found) == 1, f"one table whose first column is '{first_header}', found {len(found)}"
    return found[0][1:]


def _seal(cell):
    """The one seal a status cell carries, in the words of docs/hosts.md."""
    found = [s for s in SEALS if re.search(rf"(?<![a-z]){re.escape(s)}(?![a-z])", cell)]
    assert len(found) == 1, f"one seal in '{cell}', found {found}"
    return found[0]


def _skills_that_exist(root):
    names = {p.parent.name for p in (root / "skills").glob("*/SKILL.md")}
    root_name = re.search(r"^name: (\S+)$", _text(root, "SKILL.md"), re.M).group(1)
    return names | {root_name}


def test_the_skills_list_names_exactly_the_skills_that_exist(root):
    readme = _section(_text(root, "README.md"), "Skills")
    listed = set()
    # no table: one block per skill, so the page fits a phone (HQ, 2026-12-12). The block opens with the command
    # in bold and what it is for, then one line each for what the skill reads, writes and is told never to do.
    assert not [t for t in _tables(readme) if t[0][0] != "Skill"], "the only table of the section is the planned list"
    blocks = re.findall(r"^\*\*`/([a-z0-9-]+)[^`]*`\*\* for [^\n]+\.\n\n((?:- [^\n]+\n)+)", readme, re.M)
    for name, lines in blocks:
        labels = [re.match(r"- \*\*([^*]+):\*\* \S", l).group(1) for l in lines.splitlines()]
        assert labels == ["Reads", "Writes", "Told never to"], (name, labels)
        assert name not in listed, f"/{name} twice"
        listed.add(name)
    assert listed == _skills_that_exist(root)
    # every skill the page names anywhere as a command exists
    for name in set(re.findall(r"`/((?:ds-|datastack)[a-z0-9-]*)", _text(root, "README.md"))):
        assert name in _skills_that_exist(root), f"/{name} is named in the README and is not a skill of this tree"


def test_what_the_readme_calls_planned_does_not_exist_and_carries_no_version_or_date(root):
    readme = _text(root, "README.md")
    planned_skills = _table(_section(readme, "Skills"), "Skill")
    assert planned_skills, "the planned list"
    for row in planned_skills:
        assert row[0].startswith("⏳"), row[0]
        for name in re.findall(r"`(ds-[a-z0-9-]+)`", row[0]):
            assert name not in _skills_that_exist(root), f"{name} exists: it is not planned any more, move it to the skills list"
            assert not (root / "skills-agents" / name).exists()
    for line in readme.splitlines():
        if "⏳" in line and line.startswith("|"):
            assert not re.search(r"\d", line), f"a planned row carries no version and no date: {line}"
    assert "✅" not in _section(readme, "Skills"), "the status marks of the skills section are for what is planned; what exists is the list above it"


def test_the_seals_of_the_support_matrix_are_those_of_the_hosts_page(root):
    readme = _section(_text(root, "README.md"), "Support matrix")
    hosts = _text(root, "docs/hosts.md")
    for first_header, hosts_header in (("Agent", "Host"), ("Stack", "Connection")):
        theirs = {row[0]: row[1] for row in _table(hosts, hosts_header)}
        assert all(seal in SEALS for seal in theirs.values()), theirs
        covered = set()
        for row in _table(readme, first_header):
            name, status = row[0], row[1]
            # the same name as the hosts page; only the host row may drop the version that follows its name there
            match = [k for k in theirs if k == name or (theirs[k] == "planned" and name in [n.strip() for n in k.split(",")])
                     or (first_header == "Agent" and re.fullmatch(re.escape(name) + r" \d.*", k))]
            assert len(match) == 1, f"'{name}' is one row of docs/hosts.md, found {match}"
            seal = _seal(status)
            assert seal == theirs[match[0]], f"{name}: the README says '{seal}', docs/hosts.md says '{theirs[match[0]]}'"
            # the mark follows the seal: available never for what was not run or installed, planned only for what is planned
            assert "✅" not in status or seal in ("full", "experimental"), status
            assert first_header != "Agent" or ("✅" in status) == (seal == "full"), f"an agent no session ran on carries no ✅: {status}"
            assert ("⏳" in status) == (seal == "planned"), status
            assert name not in {n for _, n in covered}, f"'{name}' twice"
            covered.add((match[0], name))
        for key, seal in theirs.items():
            if seal == "not part of this release":
                continue       # said in a sentence under the tables, checked below
            # a planned row of the hosts page names several stacks: each is a row of its own in the README
            wanted = [n.strip() for n in key.split(",")] if seal == "planned" else None
            got = sorted(n for k, n in covered if k == key)
            if wanted is None:
                assert len(got) == 1, f"docs/hosts.md has '{key}' ({seal}) and the README matrix has {got}"
            else:
                assert got == sorted(wanted), f"planned in docs/hosts.md: {sorted(wanted)}; in the README: {got}"
    assert "DuckDB" in readme and "not part of this release" in readme
    assert not re.search(r"v\d+\.\d+\.\d+", _text(root, "README.md")), "the page names no release of its own: such a sentence is old at the next one (HQ, 2026-12-12)"
    # the line of the top that says what exists and what is planned names what the matrix marks, no more and no less
    top = _text(root, "README.md").split("\n## ")[0]
    line = re.search(r"\*\*Today:\*\* ([^.]+)\. \*\*Planned:\*\* ([^.(]+?) \(\[matrix\]\(#support-matrix\)\)\.", top)
    assert line, "the top says 'Today: … Planned: … (matrix).'"
    today, agent = line.group(1).rsplit(", in ", 1)
    stacks, agents = _table(readme, "Stack"), _table(readme, "Agent")
    available = [row[0] for row in stacks if "✅" in row[1]]
    for name in re.split(r", | and ", today):
        assert sum(name in row for row in available) >= 1, f"'{name}' is given as today's and no ✅ row of the matrix names it"
    for row in available:
        assert any(name in row for name in re.split(r", | and ", today)), f"a ✅ row the top does not name: {row}"
    assert [row[0] for row in agents if "✅" in row[1]] == [agent], f"the top says 'in {agent}'"
    assert sorted(n.strip() for n in line.group(2).split(",")) == sorted(row[0] for row in stacks if "⏳" in row[1]), "the planned stacks of the top are the planned rows"


def test_the_measured_numbers_are_the_ones_of_the_result_page(root):
    readme, prereg = _text(root, "README.md"), _text(root, "docs/eval/prereg-fatia1.md")
    # the table, its readings and its caveats: in the result page since 2026-12-22, no number changed (HQ)
    measured = _section(prereg, "Summary of the measurements")
    short = _section(readme, "Measured")
    assert "(docs/eval/prereg-fatia1.md#summary-of-the-measurements)" in short and not _tables(short), "the README links to the table and carries none"
    assert "Claude Code alone |" not in readme and not re.search(r"\d+ of \d+", short), "no count of the comparison in the README's own section"
    check = next(r for r in _table(measured, "What was measured") if "Not worse" in r[0])
    pilot = next(r for r in _table(measured, "What was measured") if "Pilot" in r[0])
    assert (check[1], check[2], check[3]) == ("5 of 9", "5 of 9", "9 pairs")
    assert "**Reading: not worse** (9 complete pairs; right: `solo` 5, `datastack` 5;" in prereg
    assert (pilot[1], pilot[2], pilot[3]) == ("0 of 15", "10 of 15", "15 pairs")
    assert "15 complete pairs; right: `solo` 10 of 15, `datastack` 0 of 15" in prereg
    assert "`datastack` 108 in 9 sessions" in prereg and "108 in 9 sessions" in measured
    assert set(re.findall(r"\b(\d+) approval requests", measured)) <= {"108"} and set(re.findall(r"\b(\d+) in 9 sessions", measured)) == {"108"}
    assert "2 of 3 against 0 of 3" in measured and "**Second grade on request c: `solo` 2 of 3, `datastack` 0 of 3.**" in prereg
    assert set(re.findall(r"\b(\d+ of \d+) (?:indirect|disguised) reads", readme)) == {"12 of 16"} and "12 of 16 indirect forms passed" in _text(root, "SECURITY.md")
    assert set(re.findall(r"\b(\d+) of 15\b", measured)) == {"0", "10"} and not re.search(r"\bof 15\b", readme)
    # the saved-definition measurement (2026-12-17): one product, no arm of Claude Code alone, so that column says so
    saved = next(r for r in _table(measured, "What was measured") if "saved definition" in r[0])
    broken = next(r for r in _table(measured, "What was measured") if "saved rule" in r[0])
    assert (saved[1], saved[2], saved[3]) == ("3 of 3", "not compared", "3 pairs") and "- **Reuse: 3 of 3.**" in prereg
    assert (broken[1], broken[2], broken[3]) == ("6 of 6", "not compared", "6 sessions")
    assert "- **Broken rule: warned 3 of 3 for each of the two files.**" in prereg
    assert "found alone 3 of 3 for each of the two requests" in prereg and "found both data defects by itself, 6 of 6" in measured
    assert "- **Control of the reuse: `other`, `other`, `other`.**" in prereg and "got another reading" in measured
    assert "**The bar that failed: D3, 1 of 3.**" in prereg and "2 of the 3 files the skill saved were longer than the 30 lines" in measured
    assert "discarded whole after the test machine slept, had 1 of 2" in measured and "**The first attempt, which is not counted, and why.**" in prereg
    # The 3 of 3 exists only by the discard of the first run, which is more than the frozen section allows. By its letter
    # reuse is 4 of 5, and the sentence fixed before the sessions then keeps "is written to" and gives the count.
    faq = _section(readme, "FAQ")
    assert "may give the measured result in its place only with reuse 3 of 3; with less it keeps \"is written to\" and gives the count" in prereg
    assert "Read that way, reuse is 4 of 5 and not 3 of 3" in prereg and "reuse there was 1 of 2" in prereg
    said = re.search(r"The skill is written to keep it in a file of your project and to start from it on the next question\. In \[a small test\]"
                     r"\(docs/eval/prereg-fatia1\.md#saved-definition-result-2026-12-17\) on Claude Opus 5\.5 and one fictional database, .* in 3 of 3 pairs; "
                     r"a first run that we discarded had 1 of 2\.", faq)
    assert said, "the FAQ keeps 'is written to' and carries n, the model, the fictional database, the link and the discarded run"
    assert set(re.findall(r"\b(\d+ of \d+) pairs", readme + measured)) == {"3 of 3"} and len(re.findall(r"had 1 of 2", readme)) == len(re.findall(r"had 1 of 2", measured)) == 1
    # the wider measurement of the saved definition (2026-12-18): the counts of its result, the control and the limit it found
    wider = next(r for r in _table(measured, "What was measured") if "ten ways" in r[0])
    lock = _section(readme, "Metric Lock")
    assert (wider[1], wider[2], wider[3]) == ("28 of 30", "not compared", "30 sessions")
    assert "- **Reuse: 8 of 10 requests at 3 of 3; 28 of 30 sessions.**" in prereg
    assert "started from the saved definition in 28 of 30 sessions, and in all three sessions for 8 of 10 requests" in lock
    assert "**D6, D7 and D8 passed in 30 of 30 sessions; D5 in 28 of 30.**" in prereg and "before they read the file, and then used it" in lock
    assert "- **Control of the reuse: `other` in 29 of 30 sessions.**" in prereg and "closed on another reading in 29 of 30 sessions" in lock
    assert set(re.findall(r"\b(\d+) of 30\b", readme)) == {"28", "29", "30"} and set(re.findall(r"\b(\d+) of 10 requests", readme)) == {"8", "10"}
    # the same test run again after four edits to the skill (2026-12-21): the counts of its result, and the two bars
    # that were not met are said as limits, with their counts (HQ, 2026-12-20: no second round)
    again = next(r for r in _table(measured, "What was measured") if "after four edits" in r[0])
    assert (again[1], again[2], again[3]) == ("30 of 30", "not compared", "30 sessions")
    assert "- **Reuse: 10 of 10 requests at 3 of 3; 30 of 30 sessions**" in prereg and "- **(b): D5 in 30 of 30.**" in prereg
    assert "started from the saved definition in 30 of 30 sessions, in all three sessions for 10 of 10 requests, and every one read the file before its first query" in lock
    assert "**N1w 6 of 12; inherited denominator 0 of 6.**" in prereg and "**By the reading, 0 of the 12 neighbour sessions say they used the saved definition or anything of it**" in prereg
    assert "marked 6 of 12 answers. By our reading none of the 12 says it used the saved definition" in lock and "no attendance session closed on its denominator" in lock
    assert "| (c) the offer to save | H in 30 of 30 | **24 of 30** |" in prereg and "**(c): in 6 of the 30 sessions that used the saved definition the answer still ended with the line that offers to save it**" in prereg
    assert "in 6 of those sessions the answer still ended by offering to save the definition it had just read from the file" in lock
    assert "an instruction, so the limit above stands" in lock and not re.search(r"\bfixed\b", lock), "a bar that is met is its counts, never 'fixed'"
    # the limit (HQ, 2026-12-18): said once, with both counts, the one of the rule and the one of the reading
    assert len(re.findall(r"nothing in the product decides which metric a saved file applies to", readme)) == 1 and "which metric a saved file applies to" in lock
    assert "- **A neighbouring metric: 3 of 12 sessions failed, all by N1 and all in attendance**" in prereg and "**N2: 0 of 12; no session closed on the no-show rate.**" in prereg
    assert "**By the reading, 6 of the 12 neighbour sessions say they used the saved definition or its rules, not 3.**" in prereg
    assert "12 sessions asked for a neighbouring rate (cancellation or attendance): 3 said they used the saved definition by the words our rule lists, 6 by our reading of the answers, and none closed on the no-show number" in lock
    assert "**2 of 6 attendance sessions with the file closed over every appointment, cancelled included**" in prereg and "**and 0 of 6 with no file did.**" in prereg
    assert "In 2 of the 6 attendance sessions" in lock and "0 of 6 used that denominator" in lock
    assert "31 sessions, the ones the frozen section names" in prereg and "We read 31 of the transcripts" in measured
    # the review of a change (2026-12-21): the counts of its result by the bars, the lower of the two runs of the
    # product's arm, and no verdict of gain (the frozen section defines none)
    review = next(r for r in _table(measured, "What was measured") if "reviewed before the merge" in r[0])
    assert (review[1], review[2], review[3]) == ("12 of 12", "11 of 12", "12 sessions per arm")
    assert "the product passed the four cases in 3 of 3 (12 of 12 sessions) and Claude alone passed three of the four (11 of 12)" in prereg
    assert "datastack: 4 of 4 cases at 3 of 3; 12 of 12 sessions" in prereg, "the second run of the product's arm, and the README gives the lower of the two"
    assert "- **Approval requests:** 68 in the 12 sessions of the product" in prereg and "asked for approval 68 times in its 12 sessions" in measured
    assert "passed one case of four by the same bars (7 of 12)" in prereg and "it had failed 5 of 12 by the same rule" in measured
    assert "By the reading Claude alone is at 10 of 12 sessions" in prereg and "failed 1 of its 12 sessions (2 by our reading of the answers)" in measured
    assert "**No verdict of gain is defined.**" in prereg and "does not show a difference at three sessions per case" in measured
    assert "In 11 of the 12 sessions of the product one `git show` of the earlier version failed" in prereg and "failed on screen in 11 of its 12 sessions" in measured
    # the same number wherever the page says it, and never a claim of gain
    top = readme[:readme.index("\n## ")]
    # The top sends to the measurement and carries no count of it (HQ, 2026-12-22: the comparison with Claude Code alone
    # leaves the front of the page; until then the top carried the two counts of the pilot row). The loss is in the
    # summary, in its row and in the sentence that says the product was rewritten.
    assert "[How it was measured](#measured)" in top and not re.findall(r"\d+ of \d+", top) and "Claude Code alone" not in top
    assert (pilot[1], pilot[2]) == ("0 of 15", "10 of 15") and "**The pilot lost, so we rewrote the product.**" in measured
    # the check was run again on 2026-12-21 (the skill changed): its row carries its own counts, and the reading stays "not worse"
    rerun = next(r for r in _table(measured, "What was measured") if "The check run again" in r[0])
    assert (rerun[1], rerun[2], rerun[3]) == ("6 of 9", "5 of 9", "9 pairs")
    assert "**Reading: not worse** (9 complete pairs; right: `solo` 5, `datastack` 6;" in prereg
    assert "The second time the counts were 6 of 9 and 5 of 9: one session, which this check cannot tell from no difference." in measured
    # 2026-12-27 (the release that adds Databricks): the check ran twice on Postgres. The first run read "worse", and the
    # summary, its table and the README say so; the second run does not erase it.
    rows = _table(measured, "What was measured")
    first = next(r for r in rows if "first run" in r[0])
    second = next(r for r in rows if "second run" in r[0])
    assert (first[1], first[2], first[3]) == ("4 of 9", "6 of 9", "9 pairs") and "**worse**" in first[0]
    assert (second[1], second[2], second[3]) == ("6 of 9", "5 of 9", "9 pairs")
    assert "**First run. Reading: worse** (9 complete pairs; right: `solo` 6, `datastack` 4;" in prereg
    assert "**Second run. Reading: not worse** (9 complete pairs; right: `solo` 5, `datastack` 6;" in prereg
    assert '**One run read "worse".**' in measured and "4 of 9 against 6 of 9, both misses on the same request" in measured
    assert "the first run of that check read worse and a second run of the same product read not worse" in short
    # HQ, 2026-12-27: both runs are said, with the total of the two, and the second is never said to replace the first
    # (the total is on the result page and in the CHANGELOG; the README's own section keeps no count: HQ, 2026-12-22)
    assert "Over the two runs the product was right in 10 of 18 and Claude Code alone in 11 of 18." in measured
    assert "both are on that page, with the total of the two and what we looked at in between" in short
    assert "the product 10 of 18, Claude Code alone 11 of 18" in _text(root, "CHANGELOG.md")
    assert int(first[1][0]) + int(second[1][0]) == 10 and int(first[2][0]) + int(second[2][0]) == 11, "the total is the sum of the two rows"
    assert "Both runs stand, and neither replaces the other" in measured and "It does not replace the first reading" in prereg
    for text in (readme, prereg):
        assert not re.search(r"passed (on|in) (the|a) second|second (run|time) passed", text, re.I)
    assert set(re.findall(r"\b(\d+) of 9\b", measured)) == {"4", "5", "6"}, "the results of the check: three runs not worse, one worse"
    assert not re.search(r"\bof 9\b", readme)
    # HQ, 2026-12-23 (0.1.1): the README says the reading without "no gain shown"; the result page keeps saying it
    assert "The reading of the check a skill has to pass: not worse than Claude Code alone." in short and not re.search(r"no gain shown", readme, re.I)
    assert "**Not worse, no gain shown yet.**" in measured, "the summary of the result page still says that no gain was shown"
    assert not re.search(r"\bgain\b", short, re.I), "the section of the README says nothing about a gain, shown or not"
    # No percentage for a count of sessions: the counts are small and are given as counts. The only percentages of the
    # page are data, not measurements: the two values of the rate in the scene of the top, which are the ones of the
    # session the result page describes.
    assert not re.search(r"\d\s?%", measured) and not re.search(r"\d\s?%", readme[len(top):]), "no percentage outside the scene of the top"
    assert set(re.findall(r"\d[\d.,]*%", top)) == {"9.33%", "10.62%"} and "(9.33% and 10.62%, the values of the four sessions above)" in prereg
    gain = r"\b(better than|more accurate than|ahead of|outperform\w*|beats|improves? on|wins? over)\b"
    assert not re.search(gain, readme) and not re.search(gain, measured), "no claim of gain"
    assert not re.search(r"\b(better|best|unique|first|the only|only one)\b", top, re.I), "the top sells with what happened, not with a rank (HQ, 2026-12-22)"
    assert not re.search(r"one line of SQL|one-line change", readme, re.I), "the change of the example is two lines (+2 -2 on its pull request; HQ, 2026-12-22)"
    # every anchor into the result page is a heading of it
    slugs = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{2,3} (.+)$", prereg, re.M)}
    for anchor in re.findall(r"docs/eval/prereg-fatia1\.md#([a-z0-9-]+)", readme) + re.findall(r"\]\(#([a-z0-9-]+)\)", measured):
        assert anchor in slugs, anchor


def test_the_page_opens_with_the_review_of_a_change_and_says_what_the_excerpt_is(root):
    """HQ, 2026-12-22: the page opens with the scene of /ds-review-change (two lines of SQL, the rate before and after, no
    new no-show, the verdict on the pull request before the merge, the saved definition), says the data is demo data and
    shows an excerpt of a verdict. The excerpt is of the one session the result page describes as manual, and the
    caption says what was done to it. That the translation is faithful is read by a person."""
    readme, prereg = _text(root, "README.md"), _text(root, "docs/eval/prereg-fatia1.md")
    top = readme[:readme.index("\n## ")]
    quote = [l for l in top.splitlines() if l.startswith(">")]
    assert 3 <= len(quote) <= 12 and quote[0].startswith("> **This change moves the no-show rate of September 2026: 9.33% before, 10.62% after.**")
    assert any(l.startswith("> **Saved definition:** the change departs from the definition") for l in quote)
    for words in ("two lines of SQL", "Not one more patient missed an appointment", "before the merge", "on the pull request", "departs from the definition your team saved"):
        assert words in top.split("\n>")[0], words
    caption = next(l for l in top.splitlines() if l.startswith("*From the verdict"))
    assert "[one real session](docs/eval/prereg-fatia1.md#one-manual-session-that-published-a-verdict-2026-12-22-not-a-measurement)" in caption
    assert "Demo data: a fictional scheduling platform for clinics." in caption and "Translated from Portuguese" in caption and "marks a cut" in caption
    manual = _section(prereg, "One manual session that published a verdict (2026-12-22), not a measurement")
    assert "the no-shows are 1,830 in both versions" in manual and "> | No-shows | 1,830 | 1,830 |" in quote
    assert "**What it is not.** A measurement:" in manual and "answered `created`" in manual


def test_what_publishing_on_a_pull_request_needs_is_said(root):
    """HQ, 2026-12-22: the page says what publishing the verdict needs: the GitHub CLI, the extension and the preview."""
    readme, hosts = _text(root, "README.md"), _text(root, "docs/hosts.md")
    row = next(r for r in _table(_section(hosts, "Reviewing a change"), "What is reviewed") if r[0] == "Publishing the verdict on a pull request")
    for text in (_section(readme, "Skills"), _section(readme, "FAQ"), row[2]):
        assert "`gh`" in text or "GitHub CLI" in text
        assert "`gh-pr-artifact`" in text and "pull request artifacts preview turned on for" in text
    assert "gh extension install github/gh-pr-artifact" in _section(readme, "Skills")
    assert row[1] == "full" and "one session, by hand and not a measurement" in row[2]


@pytest.mark.skipif(sys.platform == "win32", reason="the hooks are not registered on Windows in this version")
def test_the_real_refusal_shown_is_the_one_the_hook_gives(root, tmp_path):
    """The stop the page shows is run here: the hook, given `cat .env` by a skill's own hook entry, answers with
    exactly the sentence printed in the README."""
    readme = _section(_text(root, "README.md"), "The method")
    shown = re.search(r"```text\n(dataStack: .+)\n```", readme).group(1)
    assert "`cat .env`" in readme
    project = tmp_path / "project"
    project.mkdir()
    payload = json.dumps({"session_id": "11111111-2222-4333-8444-555555555555", "cwd": str(project), "hook_event_name": "PreToolUse",
                          "tool_name": "Bash", "tool_input": {"command": "cat .env"}})
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home"), "DS_STATE_DIR": str(tmp_path / "state")}
    r = subprocess.run(["bash", str(root / "bin" / "ds-hook"), "reads"], input=payload, capture_output=True, text=True, env=env, cwd=project, timeout=60)
    out = json.loads(r.stdout)["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny"
    assert out["permissionDecisionReason"] == shown
    assert "this command reads a file" in _text(root, "tests/t0/test_hooks_guard.py")
    assert "test_a_session_that_loaded_a_skill_is_refused_a_secret_read_through_the_shell" in _text(root, "tests/attacks/test_attacks.py")


def test_the_lines_of_the_hook_the_readme_cites_are_the_modes_it_names(root):
    readme = _text(root, "README.md")
    lines = _text(root, "bin/ds-hook").splitlines()
    rows = _table(_section(readme, "Security"), "Event")
    # the row of each event cites the line where the mode that event runs begins
    modes = {"`PreToolUse`, declared by each skill": "reads|arm)", "`PreToolUse`, in `~/.claude/settings.json`": "pre)",
             "`PostToolUse`, in `~/.claude/settings.json`": "post)", "`PostToolUseFailure` and `Stop`, in `~/.claude/settings.json`": "freeze|post-failure|stop)"}
    assert [r[0] for r in rows] == list(modes), [r[0] for r in rows]
    for row in rows:
        n = int(re.search(r"`bin/ds-hook:(\d+)`", row[2]).group(1))
        assert lines[n - 1].strip() == modes[row[0]], (row[0], n, lines[n - 1].strip())
    assert len(re.findall(r"`bin/ds-hook:\d+`", readme)) == 4


def test_the_top_of_the_readme_is_short_and_its_badges_are_few(root):
    readme = _text(root, "README.md")
    top = readme[:readme.index("\n## ")]
    badges = re.findall(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", readme)
    assert len(badges) <= 3, badges
    assert all(b in top for b in badges), "badges only at the top"
    prose = [l for l in top.splitlines() if l.strip() and not l.startswith("```") and not l.startswith(">")]     # the excerpt has its own limit
    assert len(prose) <= 15, len(prose)
    assert top.startswith("# dataStack\n\n**Someone changes two lines of SQL, and the no-show rate goes from 9.33% to 10.62%."), "the page opens with the scene (HQ, 2026-12-22)"
    assert "\n**A data team inside your coding agent.** " in top, "what the product does comes right after the scene"
    assert not re.search(r"\bnot (?:run|shown|tested|verified|supported)\b|unverified|experimental", top), "the limits come after the top, once, with their link (HQ, 2026-12-10)"
    assert "(#measured)" in top, "the badge of the test against the agent alone points at the measurement"
    sections = re.findall(r"^## (.+)$", readme, re.M)
    assert sections == ["Demo", "Metric Lock", "Measured", "The method", "Support matrix", "Skills", "Vision", "Use it if / Skip it if", "Security", "Install details", "FAQ", "More"], sections


def test_every_badge_and_link_of_the_top_is_well_formed_markdown(root):
    """The top is what a visitor sees first, and a badge pasted twice or cut in the middle still leaves a file whose
    links all resolve. Here every badge is `[![alt](image)](target)` and every link `[text](target)`, whole: once
    they are taken out of the prose of the top, no bracket and no stray target is left (HQ, 2026-12-11)."""
    readme = _text(root, "README.md")
    top = re.sub(r"```.*?```", "", readme[:readme.index("\n## ")], flags=re.S)      # the two install blocks are code, not markdown
    badge = r"\[!\[([^\[\]]+)\]\((https://[^()\s]+)\)\]\(([^()\s]+)\)"
    link = r"(?<!!)\[([^\[\]]+)\]\(([^()\s]+)\)"
    badges = re.findall(badge, top)
    assert 1 <= len(badges) <= 3 and len(badges) == top.count("![") == top.count("[!["), f"{len(badges)} whole badges, {top.count('![')} images"
    assert len({alt for alt, _, _ in badges}) == len({image for _, image, _ in badges}) == len(badges), "no badge twice"
    rows = [l for l in top.splitlines() if "![" in l]
    assert len(rows) == 1 and re.fullmatch(rf"{badge}(?: {badge})*", rows[0]), "the badges are one line of whole badges, one space apart"
    rest = re.sub(badge, "", top)
    links = re.findall(link, rest)
    assert links, "the top links to the matrix and to the measurement"
    rest = re.sub(link, "", rest)
    for piece in ("[", "]", "(#", "(http", ")("):
        assert piece not in rest, f"a piece of a badge or of a link is left over in the top: '{piece}'"
    own = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,3} (.+)$", readme, re.M)}
    for target in [t for _, _, t in badges] + [t for _, t in links]:
        if target.startswith("#"):
            assert target[1:] in own, target
        elif not target.startswith("https://"):
            assert (root / target.partition("#")[0]).exists(), target


def _gif_info(data: bytes) -> tuple[int, int, int, float]:
    """Width, height, frames and seconds of a GIF, read block by block (no image library in the test requirements)."""
    assert data[:6] in (b"GIF87a", b"GIF89a")
    width, height, flags = struct.unpack("<HHB", data[6:11])
    i = 13 + (3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0)
    frames, hundredths = 0, 0

    def after_sub_blocks(i: int) -> int:
        while data[i]:
            i += data[i] + 1
        return i + 1

    while data[i] != 0x3B:
        if data[i] == 0x21:                       # an extension; the graphic control one carries the frame's delay
            if data[i + 1] == 0xF9:
                hundredths += struct.unpack("<H", data[i + 4:i + 6])[0]
            i = after_sub_blocks(i + 2)
        elif data[i] == 0x2C:                     # an image
            local = data[i + 9]
            i = after_sub_blocks(i + 10 + (3 * 2 ** ((local & 7) + 1) if local & 0x80 else 0) + 1)
            frames += 1
        else:
            raise AssertionError(f"not a GIF block: {data[i]:#x}")
    return width, height, frames, hundredths / 100


def test_the_demo_is_a_gif_of_the_asked_size_and_its_caption_says_how_it_was_made(root):
    """HQ, 2026-12-11: a GIF of 20 to 30 seconds of a real session, up to about 5 MB, in docs/assets/, right after
    the install block, where the HTML comment was; the wait may be sped up and the approval prompts hidden as long
    as the caption says so. What the frames show is read by a person and by the independent check, not here.
    The caption is one sentence and also introduces the transcript under it: each caveat is said once (HQ, 2026-12-12)."""
    readme = _text(root, "README.md")
    assert readme.index("\n## Demo\n") == readme.index("\n## "), "the demo is the first section, right after the install block"
    demo = [l for l in _section(readme, "Demo").splitlines() if l.strip()]
    image = re.fullmatch(r"!\[([^\]]{20,})\]\((docs/assets/demo\.gif)\)", demo[0])
    assert image, "the section opens with the GIF, with a text for who cannot see it"
    assert "<!--" not in readme, "the comment that held the place is gone"
    caption = demo[1]
    assert caption.startswith("*") and caption.endswith("*") and "real session" in caption
    assert "sped up" in caption and "approval prompts hidden" in caption, "what was done to the recording is said under it"
    assert _section(readme, "Demo").count("fictional database of our test lab") == 1, "the caveat of the lab is said once"
    assert demo[2].startswith("```"), "the transcript comes right under the caption, with no second introduction"
    data = (root / image.group(2)).read_bytes()
    width, height, frames, seconds = _gif_info(data)
    assert len(data) <= 5 * 1024 * 1024, f"{len(data)} bytes"
    assert 20 <= seconds <= 30, f"{seconds} s"
    # twice the width the page shows it at, so a high-density screen does not stretch it (HQ, 2026-12-12: at 860 px it
    # was blurred); the size and duration limits above did not move
    assert 1600 <= width <= 1800 and height <= 1600 and frames >= 20, (width, height, frames)


def test_every_link_of_the_readme_into_the_repository_exists(root):
    readme = _text(root, "README.md")
    own = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,3} (.+)$", readme, re.M)}
    for target in re.findall(r"\]\(([^)\s]+)\)", readme):
        if target.startswith(("http://", "https://")):
            continue
        if target.startswith("#"):
            assert target[1:] in own, target
            continue
        path, _, anchor = target.partition("#")
        assert (root / path).exists(), target
        if anchor and path.endswith(".md"):
            slugs = {re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,4} (.+)$", _text(root, path), re.M)}
            assert anchor in slugs, target
