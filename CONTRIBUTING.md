# Contributing

dataStack is experimental. Issues and pull requests are welcome; this page says how the repository works so nothing surprises you.

## How this repository works

- **It gets one commit per release.** dataStack is developed in a private repository, and each release is exported here as a single commit. A pull request is read here; what is accepted is applied in the development repository and arrives with the next release, with your name in the changelog entry. It is not merged on this side.
- **Ids such as `D62`, dated notes, "HQ" and "founder", and paths under `docs/design/` or `.local/`,** in comments, tests and skills, point at the maintainer's decision log and notes, which are private. The reason a rule exists is written next to it; the pointer is for the maintainer.
- **Security problems do not go in a public issue.** See [SECURITY.md](SECURITY.md).

## What gets in

- A skill, a step or a rule enters only when it does not make Claude alone worse and brings something Claude lacks, with evidence or with a cheap test planned before the work. Generic method in prose does not enter.
- **Safety is mechanism, not prose.** A protection that depends only on the agent obeying a sentence does not count as a protection: it goes down to a host rule, a check or a test, or it is declared as a limit in [SECURITY.md](SECURITY.md).
- Only synthetic data: no credential, no real data and no object name of a real database in an issue, a pull request or a test.
- No invented number: a number in the docs comes from a recorded run, and links to it when the record is in this repository. Nothing in the docs promises a gain over Claude alone.

## Run the tests

Python 3.12 or newer. The three tiers are free: none calls a model.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python tools/gen.py --check           # the generated skills match their templates
.venv/bin/python -m pytest -m t0 -q             # static: no network, no containers

docker compose -f tests/t1/compose.yml up -d --wait
tools/fetch-duckdb-cli.sh                       # pinned version, verified digest
.venv/bin/python -m pytest -m t1 -q             # against Postgres 16 and PgBouncer

.venv/bin/python -m pytest tests/attacks -q     # scripted attacks on the pinned Claude Code binary, fake model API
```

The attack suite needs a copy of Claude Code 2.1.337 at `~/.datastack/e2e/host/2.1.337/claude`, or its path in `DS_ATTACK_HOST`; without it the suite is skipped.

- **The skills are generated.** Edit `skills/<name>/SKILL.md.tmpl` or the shared text under `src/`, run `python tools/gen.py`, and commit the template and the output together.
- **A red test:** find the cause. Do not weaken the test.
- **The frozen text does not change.** `tests/t0/test_prereg_freeze.py` holds the frozen sections of [the preregistration](docs/eval/prereg-fatia1.md) and their scorers by their SHA-256. A new measurement is a new section.

## Versions

SemVer: MAJOR.MINOR.PATCH. While the version starts with `0.`, anything can change with no compatibility promise.

- **`0.0.X` and `0.X.Y` with Y above zero, a fix:** fixes or clarifies without a new capability (a bug, text, docs, a more precise lock).
- **`0.X.0`, a new capability:** the person can do something they could not before (a new database or a new skill).
- **`1.0.0`, the stability commitment:** the commands and the format of the connection record stable, and the "not worse" check passing.
- **After 1.0:** a change that breaks someone who already uses it (a renamed command, the format of the record) is `2.0.0`.

Every version gets a git tag and one entry in [CHANGELOG.md](CHANGELOG.md) with what changed and what was measured. A change to `ds-investigate` reruns the "not worse" check before the release; the maintainer runs it, because the lab's database and its answer key are not published.
