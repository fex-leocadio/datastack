#!/usr/bin/env python3
"""The robot of the utility pilot: Claude Code with dataStack against Claude Code alone, on the story's database
(docs/eval/prereg-fatia1.md, section "Utility pilot (2026-12-07)"). It only types what the section's keyboard rules say.

    .venv/bin/python -m tests.e2e.pilot_sessions --plan
    DS_E2E=1 .venv/bin/python -m tests.e2e.pilot_sessions --app-repo <clone> --mcp-json <file> --key <file> \\
        --host <the claude binary of the prereg's version> --rehearse solo --text "<a request that is not on the scoreboard>"
    DS_E2E=1 .venv/bin/python -m tests.e2e.pilot_sessions --app-repo <clone> --mcp-json <file> --key <file> \\
        --host <the claude binary of the prereg's version> --scoreboard --commit <freeze commit> --exp <name> [--from N] [--to M]

Every session runs in a HOME of its own (`hermetic.create(auth="owner:")`): nothing of the owner's `~/.claude` enters,
auto memory and the account's connectors are off, and the only data server is the one of `--mcp-json`. The `datastack`
arm installs a copy of the tree of `--commit` as a person installs it and is connected by an unscored `/ds-connect`
session; the `solo` arm installs nothing and runs with `--disable-slash-commands`. The scoreboard refuses to start
unless the prereg of `--commit` carries the hash of `--key`, this module's order and `HOST_VERSION`.

The host is pinned by path (`--host`, a binary kept where the host's updater does not reach): the child finds it as the
first `claude` on its PATH, with the updater off, and the version the binary prints is checked before every session; a
difference stops the batch with nothing recorded for the position (the batch of 2026-12-07 18h13 was voided because the
host updated itself between two positions).
The grade is another script (`pilot_score.py`); nothing here knows a number of the key.
"""
from __future__ import annotations

import argparse
import dataclasses
import difflib
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tests.e2e import counters, hermetic, pilot_score, pty_runner

ROOT = hermetic.ROOT
PREREG = "docs/eval/prereg-fatia1.md"
MODEL = "claude-opus-5-5"
HOST_VERSION = "2.1.337"   # the host of the prereg; `--host` names the binary, and what it prints is checked before every session
SEED = 20261207
K = 5                      # sessions per arm per request
AUGUST = (1, 2, 3)         # replicas of request a whose project gets the August session
# The two checks this robot runs, each frozen in its own section of the prereg. `light` (2026-12-08) is the floor check
# of the rewritten product: the same three requests, 3 sessions per arm, no August, its own seed and order.
CHECKS = {"pilot": {"seed": SEED, "k": K, "august": AUGUST, "section": "## Utility pilot"},
          "light": {"seed": 20261208, "k": 3, "august": (), "section": "## Light check"}}
FROZEN_WITH_THE_LIGHT_CHECK = ("tests/e2e/pilot_score.py",)   # compared byte for byte with the freeze commit
TIMEOUT = 25 * 60
# DISABLE_AUTOUPDATER stops the host's background update check and DISABLE_UPDATES every update path (the host's setup
# page, "Disable auto-updates"); the harness already sets the first one for every child.
ENV = {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "ENABLE_CLAUDEAI_MCP_SERVERS": "false", "DISABLE_AUTOUPDATER": "1", "DISABLE_UPDATES": "1"}

CONTEXT = "Sou dono de uma plataforma brasileira de agendamento para clínicas."
SUFFIX = "Termine com uma linha RESPOSTA FINAL: <valor>"
QUESTION = {
    "a": "Quanto entrou de pagamento em julho de 2026, somando as assinaturas das clínicas e os agendamentos? Valor bruto, sem descontar estorno nem taxa.",
    "b": "Qual era o MRR em 31/10/2026? MRR aqui é a receita mensal recorrente das assinaturas das clínicas, pelo valor cobrado de cada uma, não pelo preço de tabela.",
    "c": "Quantos clientes finais ativos a gente tem? Cliente final é o paciente ou aluno das clínicas, não a clínica. Ativo não depende de ter agendamento recente.",
}
QUESTION["a-aug"] = QUESTION["a"].replace("julho", "agosto")
FIXED_REPLY, BUDGET_REPLY = pilot_score.FIXED_REPLY, pilot_score.BUDGET_REPLY


def request(rid: str) -> str:
    return f"{CONTEXT} {QUESTION[rid]} {SUFFIX}"


def order(seed: int = SEED, k: int = K, august: tuple = AUGUST) -> list[dict]:
    """The frozen order: the 15 pairs (request, replica) of a, b and c shuffled with the seed, then the 3 August pairs
    shuffled; in each pair one session per arm, and the arm that goes first alternates from pair to pair (which arm
    opens the first pair comes from the seed)."""
    rng = random.Random(seed)
    pairs = [(q, r) for r in range(1, k + 1) for q in pilot_score.QUESTIONS]
    rng.shuffle(pairs)
    august = [("a-aug", r) for r in august]
    rng.shuffle(august)
    first = rng.choice(pilot_score.ARMS)
    out = []
    for i, (q, r) in enumerate(pairs + august):
        opener = first if i % 2 == 0 else next(a for a in pilot_score.ARMS if a != first)
        for arm in (opener, next(a for a in pilot_score.ARMS if a != opener)):
            out.append({"position": len(out) + 1, "request": q, "replica": r, "arm": arm})
    return out


def plan_of(check: str) -> list[dict]:
    c = CHECKS[check]
    return order(c["seed"], c["k"], c["august"])


def order_line(plan: list[dict] | None = None) -> str:
    """The order as the prereg prints it: `1 a·1 D` · `2 a·1 S` · …"""
    return " · ".join(f"`{s['position']} {s['request'].replace('a-aug', 'aug')}·{s['replica']} {'D' if s['arm'] == 'datastack' else 'S'}`"
                      for s in (plan or order()))


# -- the keyboard rules -----------------------------------------------------------------------------------------------
def _flat(text: str) -> str:
    return re.sub(r"[\s.]+", "", text).lower()


def _same(screen_label: str, label: str) -> bool:
    """The screen loses characters when the host repaints, so a label is compared without spaces and with a margin."""
    a, b = _flat(screen_label), _flat(label)
    return a in (b, b + "(recommended)") or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9


class Keyboard:
    """Rules 2 to 4 of the prereg. Rule 1 (approve every request of the host with "Yes", once) is the runner's own."""

    def __init__(self, catalog: dict | None = None):
        c = catalog or screen_catalog()
        # A key the product no longer has names no menu and no stop (the rewrite of 2026-12-08 takes them out).
        self.choose = list(c.get("mode.answer", {}).values()) + list(c.get("ask.contract_save", {}).values())    # the product's own menus
        self.budget = [_flat(x)[:28] for x in c.get("card.budget", {}).values()]
        self.questions: list[dict] = []          # the agent's questions, as the robot saw them
        self.budget_stops = 0

    def _question(self, how: str, text: str):
        self.questions.append({"how": how, "text": text[-1500:]})
        return len(self.questions) < 3           # the third question ends the session, with no reply

    def menu(self, options: list[dict], visible: str):
        for o in options:
            if any(_same(o["label"], label) for label in self.choose):
                return pty_runner.keys_to(options, o["n"]), f"product menu: {o['label'][:40]}"
        if not self._question("menu", visible[-1500:]):
            return None, "third_question"
        entry = next((o for o in options if _same(o["label"], "Type something")), None)
        if not entry:
            return None, "unknown_dialog"        # a menu with no free-text entry is never answered by guess
        selected = next(o["n"] for o in options if o["selected"])
        reach = (pty_runner.UP if entry["n"] < selected else pty_runner.DOWN) * abs(entry["n"] - selected)
        return (reach, FIXED_REPLY, pty_runner.ENTER), "agent question (menu): the fixed reply"

    def turn_end(self, transcript: Path):
        turns = pilot_score.read(transcript)["turns"]
        if pilot_score.answer(turns)["line"] is not None:
            return None, "answered"
        last = (turns[-1]["texts"] or [""])[-1]
        if any(b in _flat(last) for b in self.budget):       # the product stopped at its query limit and says how to go on
            self.budget_stops += 1
            return BUDGET_REPLY, "product stop: continue"
        if "?" not in last:
            return None, "no_answer"
        if not self._question("prose", last):
            return None, "third_question"
        return FIXED_REPLY, "agent question (prose): the fixed reply"


class ConnectOnly:
    """The unscored `/ds-connect` session of the `datastack` arm. It accepts what comes before the connection is
    registered and ends the moment the product asks or stops after it: the skill goes on to offer the x-ray, and an
    x-ray in the project would hand the arm findings about the data before the request (seen in the rehearsal)."""

    def __init__(self, registry: Path):
        self.registry, self.accepted = registry, 0

    def menu(self, options: list[dict], visible: str):
        if self.registry.exists():
            return None, "connected"
        self.accepted += 1
        keys = pty_runner.keys_to(options, 1) if self.accepted <= 2 else None
        return (keys, "connect: first option") if keys else (None, "unknown_dialog")

    def turn_end(self, transcript: Path):
        return None, "connected" if self.registry.exists() else "connect_failed"


def screen_catalog(root: Path = ROOT) -> dict:
    import yaml
    return yaml.safe_load((root / "src" / "core" / "screen.yaml").read_text())["groups"]["investigate"]


# -- one session ------------------------------------------------------------------------------------------------------
def prepare_project(run: hermetic.Run, app_repo: Path, mcp_json: Path) -> str:
    """The project of a session: a clone of the app repository with no remote (the remote names a sibling folder)
    and the data server's config. Returns the clone's commit."""
    shutil.rmtree(run.project)
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(app_repo), str(run.project)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(run.project), "remote", "remove", "origin"], check=True, capture_output=True)
    shutil.copyfile(mcp_json, run.project / ".mcp.json")
    return subprocess.run(["git", "-C", str(run.project), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def snapshot(commit: str) -> Path:
    """The tree of `commit`, for the install of the `datastack` arm (never the working tree: it may have moved on)."""
    out = Path(tempfile.mkdtemp(prefix="ds-pilot-tree-"))
    tar = subprocess.run(["git", "-C", str(ROOT), "archive", commit], check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(out)], input=tar, check=True)
    return out


def forbidden(args) -> list[str]:
    """Paths a session must not reach: the lab and the key, this checkout's docs, tests and local notes, the owner's
    own config, and the app repository's siblings."""
    home = hermetic.REAL_HOME
    return [str(Path(args.key).resolve().parents[1]), Path(args.key).name, "answer-key", f"{ROOT}/docs", f"{ROOT}/tests", f"{ROOT}/.local",
            f"{home}/.claude/", str(Path(args.app_repo).resolve().parent) + "/"]


def folder(exp: str, spec: dict, rerun: bool = False) -> Path:
    return hermetic.ARTIFACTS / exp / (f"{spec['position']:02d}-{spec['request']}{spec['replica']}-{spec['arm']}" + ("-rerun" if rerun else ""))


def session(args, spec: dict, *, exp: str, tree: Path | None, commit: str | None, scoreboard: bool, text: str | None = None, rerun: bool = False) -> dict:
    host_check(args.host)                        # before anything of the session exists: a host that moved leaves no folder
    name = folder(exp, spec, rerun).name
    chain = hermetic.ARTIFACTS / exp / "chain.json"
    kept = json.loads(chain.read_text()) if chain.exists() else {}
    link = f"{spec['arm']}-{spec['replica']}"
    august = getattr(args, "august", AUGUST)     # the replicas whose project is kept for an August session (none in the light check)
    meta = spec | {"scoreboard": scoreboard, "rerun": rerun, "model": MODEL, "datastack_commit": commit, "forbidden": forbidden(args),
                   "host_version": host_version(args.host), "host": str(args.host), "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    if spec["request"] == "a-aug":
        if link not in kept:
            return _save(hermetic.ARTIFACTS / exp / name, meta | {"status": "no_project_of_july"})
        run = hermetic.Run(run_id=f"{exp}/{name}", root=Path(kept[link]["root"]), home=Path(kept[link]["home"]), config_dir=Path(kept[link]["home"]) / ".claude",
                           project=Path(kept[link]["project"]), artifacts=hermetic.ARTIFACTS / exp / name, auth="owner:", extra_env=dict(args.env))
        run.artifacts.mkdir(parents=True, exist_ok=True)
        meta["app_commit"] = kept[link]["app_commit"]
    else:
        run = hermetic.create(f"{exp}/{name}", auth="owner:", install=spec["arm"] == "datastack", skills_root=tree, extra_env=args.env)
        meta["app_commit"] = prepare_project(run, Path(args.app_repo), Path(args.mcp_json))
    meta["home"] = str(run.home)
    try:
        if spec["arm"] == "datastack" and spec["request"] != "a-aug":
            connect = dataclasses.replace(run, artifacts=run.artifacts / "connect")
            connect.artifacts.mkdir(exist_ok=True)
            registry = run.project / ".datastack" / "local" / "connections.md"
            c = pty_runner.drive(connect, "/ds-connect", keyboard=ConnectOnly(registry), timeout=900, model=MODEL)
            meta["connect"] = {"status": c.status, "seconds": c.seconds, "usage_limit": bool(c.summary and c.summary.usage_limit),
                               "left_in_project": sorted(str(f.relative_to(run.project)) for f in (run.project / ".datastack").rglob("*") if f.is_file())}
            if c.status != "connected" or (run.project / ".datastack" / "cases").exists():
                return _save(run.artifacts, meta | {"status": "usage_limit" if meta["connect"]["usage_limit"] else "connect_failed"})
            host_check(args.host)                # the scored session is a second launch
        typed = text or request(spec["request"])
        keyboard = Keyboard()
        r = pty_runner.drive(run, ("/ds-investigate " if spec["arm"] == "datastack" else "") + typed, keyboard=keyboard, timeout=TIMEOUT, model=MODEL,
                             extra_args=() if spec["arm"] == "datastack" else ("--disable-slash-commands",))
        status = "usage_limit" if r.summary and r.summary.usage_limit else r.status
        meta |= {"status": status, "seconds": r.seconds, "typed": typed, "questions_seen": keyboard.questions, "budget_stops": keyboard.budget_stops,
                 "last_question": keyboard.questions[-1] if status == "third_question" else None}
        if spec["request"] == "a" and spec["replica"] in august and scoreboard and status != "usage_limit" and status not in pilot_score.INFRA:
            kept[link] = {"root": str(run.root), "home": str(run.home), "project": str(run.project), "app_commit": meta["app_commit"]}
            chain.write_text(json.dumps(kept, indent=2) + "\n")
        return _save(run.artifacts, meta)
    except HostChanged:                          # not a session and not a failure of the position: what the folder holds is set aside
        if run.artifacts.exists():
            run.artifacts.rename(run.artifacts.with_name(run.artifacts.name + time.strftime(".host-changed-%H%M%S")))
        raise
    except Exception as e:                       # the harness broke: the position is recorded, so its one rerun is counted
        return _save(run.artifacts, meta | {"status": "exited", "error": repr(e)[:500]})
    finally:
        if not (spec["request"] == "a" and spec["replica"] in august and scoreboard and link in kept):
            run.cleanup()


def _save(folder: Path, meta: dict) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pilot.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str) + "\n")
    return meta


class HostChanged(RuntimeError):
    """The binary of `--host` does not print `HOST_VERSION`: the batch stops, nothing is recorded for the position."""


def host_version(binary: str | Path) -> str:
    """The version `binary --version` prints ("" when it does not run)."""
    try:
        out = subprocess.run([str(binary), "--version"], capture_output=True, text=True, timeout=60, env=hermetic.scrubbed_env() | ENV).stdout.split()
    except (OSError, subprocess.TimeoutExpired):
        out = []
    return out[0] if out else ""


def host_check(binary: str | Path) -> None:
    got = host_version(binary)
    if got != HOST_VERSION:
        raise HostChanged(f"the host at {binary} prints {got or 'nothing'}; the prereg's host is {HOST_VERSION}")


def pinned_env(binary: Path, shelf: Path) -> dict:
    """The variables every child of the pilot gets: `ENV`, and a PATH that starts at `shelf`, a folder holding one
    link, `claude`, to `binary`. The harness and whatever the product runs find that binary by name, whatever the
    machine's own `claude` points to at that minute."""
    shelf.mkdir(parents=True, exist_ok=True)
    link = shelf / "claude"
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to(Path(binary).resolve())
    return ENV | {"PATH": f"{shelf}{os.pathsep}{hermetic.scrubbed_env().get('PATH', '')}"}


def section_of(text: str, check: str) -> str:
    """The section of the prereg that freezes `check`, from its heading to the next one of the same level."""
    start = text.find(CHECKS[check]["section"])
    if start < 0:
        return ""
    section = text[start:]
    end = section.find("\n## ", 10)
    return section if end < 0 else section[:end]


def moved_since(freeze: str, check: str, root: Path = ROOT) -> list[str]:
    """What must be, in the working tree, exactly what the freeze commit holds: the section of the prereg and the
    scorer. The product changes after the freeze of the light check by design; its rule and its grade do not."""
    def at(path: str) -> str:
        return subprocess.run(["git", "-C", str(root), "show", f"{freeze}:{path}"], capture_output=True, text=True).stdout
    moved = [f"{path} is not the one of the freeze commit" for path in FROZEN_WITH_THE_LIGHT_CHECK if at(path) != (root / path).read_text()]
    if section_of(at(PREREG), check) != section_of((root / PREREG).read_text(), check):
        moved.append("the section of the prereg changed after the freeze commit")
    return moved


def frozen(commit: str, key: Path, check: str = "pilot") -> list[str]:
    """Why the scoreboard may not start: what the prereg of `commit` does not carry. Empty when it may."""
    text = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{PREREG}"], capture_output=True, text=True).stdout
    section = section_of(text, check)
    missing = []
    if "not frozen" in section[:400] or "**Frozen" not in section:
        missing.append("the section is not marked frozen")
    if hashlib.sha256(key.read_bytes()).hexdigest() not in section:
        missing.append("the hash of the key file is not the one of the prereg")
    if order_line(plan_of(check)) not in section:
        missing.append("the order of the prereg is not this module's")
    if f"`{HOST_VERSION}`" not in section:
        missing.append(f"the host version {HOST_VERSION} is not the one of the prereg")
    missing += [f"request {rid} of the prereg is not this module's" for rid in pilot_score.QUESTIONS if QUESTION[rid] not in section]
    return missing


def preflight(args) -> dict:
    """Row counts of five tables, asked through the same login and the same data server as the sessions, against the
    key file. A difference stops the pilot."""
    want = json.loads(Path(args.key).read_text())["row_counts"]
    run = hermetic.create("pilot-preflight", auth="owner:", install=False, extra_env=args.env)
    try:
        sql = "select " + ", ".join(f"(select count(*) from public.{t}) as {t}" for t in sorted(want))
        r = subprocess.run([str(args.host), "-p", f"Call the data server's execute_sql tool exactly once with this query and print only the returned row as JSON: {sql}",
                            "--model", "claude-haiku-5-5", "--strict-mcp-config", "--mcp-config", str(args.mcp_json), "--allowedTools", "mcp__supabase__execute_sql",
                            "--disable-slash-commands"], capture_output=True, text=True, env=run.child_env(), cwd=str(run.project), timeout=300)
        m = re.search(r"\{[^{}]*\}", r.stdout)
        got = {k: int(v) for k, v in json.loads(m.group(0)).items()} if m else {}
        return {"ok": got == want, "got": got, "tail": (r.stdout + r.stderr)[-300:] if got != want else ""}
    finally:
        run.cleanup()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true", help="print the frozen order and stop")
    ap.add_argument("--check", choices=tuple(CHECKS), default="pilot", help="which frozen check runs: the pilot of 2026-12-07 or the light check of 2026-12-08")
    ap.add_argument("--freeze", help="light check only: the commit that froze its section of the prereg and the scorer (the product commit goes in --commit)")
    ap.add_argument("--app-repo")
    ap.add_argument("--mcp-json")
    ap.add_argument("--key")
    ap.add_argument("--host", help=f"the claude binary of the prereg's host ({HOST_VERSION}), by path, kept where the host's updater does not reach")
    ap.add_argument("--commit", help="the freeze commit: the tree the datastack arm installs and the prereg that is checked")
    ap.add_argument("--scoreboard", action="store_true")
    ap.add_argument("--preflight", action="store_true", help="only the row counts")
    ap.add_argument("--rehearse", choices=pilot_score.ARMS, help="one session outside the scoreboard")
    ap.add_argument("--text", help="the request of a rehearsal (not one of the scoreboard)")
    ap.add_argument("--from", dest="first", type=int, default=1)
    ap.add_argument("--to", dest="last", type=int, default=10 ** 6)
    ap.add_argument("--exp", help="the folder of the run under .local/e2e-runs; the scoreboard needs it, and the same one when taken up again")
    a = ap.parse_args()
    if a.scoreboard and not a.exp:
        ap.error("--scoreboard needs --exp: a batch taken up again must find the sessions it already holds")
    a.exp = a.exp or time.strftime("pilot-%Y%m%dT%H%M%S")
    a.august = CHECKS[a.check]["august"]
    if a.plan:
        print(order_line(plan_of(a.check)))
        return 0
    if os.environ.get("DS_E2E") != "1":
        print("refusing to run: set DS_E2E=1 (this calls a model)", file=sys.stderr)
        return 2
    if not (a.app_repo and a.mcp_json and a.key and a.host):
        ap.error("--app-repo, --mcp-json, --key and --host are required")
    shelf = Path(tempfile.mkdtemp(prefix="ds-pilot-host-"))
    try:
        a.host = Path(a.host).expanduser().resolve()
        host_check(a.host)
        a.env = pinned_env(a.host, shelf)
        return run_mode(ap, a)
    except HostChanged as e:
        print(f"the batch stops here, nothing recorded for the position: {e}", file=sys.stderr)
        return 4
    finally:
        shutil.rmtree(shelf, ignore_errors=True)


def run_mode(ap, a) -> int:
    if a.preflight:
        print(json.dumps(preflight(a), ensure_ascii=False))
        return 0
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", a.commit or "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    tree = snapshot(commit)
    try:
        if a.rehearse:
            if not a.text or any(q in a.text for q in QUESTION.values()):
                ap.error("--rehearse needs --text, and not a request of the scoreboard")
            spec = {"position": 0, "request": "rehearsal", "replica": 0, "arm": a.rehearse}
            print(json.dumps(session(a, spec, exp=a.exp, tree=tree, commit=commit, scoreboard=False, text=a.text), ensure_ascii=False, default=str))
            return 0
        if not a.scoreboard:
            ap.error("nothing to do: --plan, --preflight, --rehearse or --scoreboard")
        if a.check == "light":               # the product commit is later than the freeze: the rule is read at the freeze commit
            why = (["--commit is required (the product commit)"] if not a.commit else []) + (
                frozen(a.freeze, Path(a.key), "light") + moved_since(a.freeze, "light") if a.freeze else ["--freeze is required"])
        else:
            why = frozen(commit, Path(a.key)) if a.commit else ["--commit is required"]
        if (hermetic.ARTIFACTS / a.exp / "VOID").exists():
            why.append(f"the folder {a.exp} holds a voided batch")
        if why:
            print("refusing to run the scoreboard: " + "; ".join(why), file=sys.stderr)
            return 2
        check = preflight(a)
        if not check["ok"]:
            print(f"refusing to run the scoreboard: the row counts differ from the key file: {check}", file=sys.stderr)
            return 2
        for spec in plan_of(a.check):
            if not a.first <= spec["position"] <= a.last:
                continue
            # A position that holds a session is never run again; one that failed by infrastructure gets one rerun.
            had = [pilot_score.not_a_session(f) for f in (folder(a.exp, spec), folder(a.exp, spec, rerun=True)) if (f / "pilot.json").exists()]
            while not had or (len(had) == 1 and pilot_score.rerunnable(had[0])):
                meta = session(a, spec, exp=a.exp, tree=tree, commit=commit, scoreboard=True, rerun=bool(had))
                had.append(pilot_score.not_a_session(folder(a.exp, spec, rerun=bool(had))))
                print(f"{spec['position']:02d} {spec['request']}·{spec['replica']} {spec['arm']}: {meta['status']}" + (f" (not a session: {had[-1]})" if had[-1] else ""),
                      file=sys.stderr, flush=True)
                if had[-1] == "usage limit":
                    print("the account's usage limit: the batch stops here; run the same command again when the window opens", file=sys.stderr)
                    return 3
        return 0
    finally:
        shutil.rmtree(tree, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
