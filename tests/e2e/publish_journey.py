#!/usr/bin/env python3
"""The journey to the publish command, as a person who opened a pull request (HQ, 2026-12-22): the robot and the bar
of "The publish command, after three fixes (2026-12-22)" (docs/eval/prereg-fatia1.md).

    DS_E2E=1 .venv/bin/python -m tests.e2e.publish_journey --exp <name> --sessions p1,p2,p3,n1 --repo <owner/repo> \\
        --pr <number> --branch <head branch of the pull request> --mcp-json <data server config> --host <pinned claude> \\
        --commit <product commit>

One session is one new HOME and one clean clone of `--repo` (a repository on GitHub with an open pull request), on the
branch of the pull request, with the data server config copied beside it. The product is installed from the tree of
`--commit`. In one PTY session, permission mode `auto`, the persona types `/ds-connect`, then asks `/ds-review-change`
for the review in her words, then asks for the result on the pull request **without saying which one**, and, when the
agent hands a command over, asks it once to run the command itself. She never types the command.

  p1, p2, p3: on the branch of the pull request. In p3 a file of an earlier review (it holds `STALE`) is put at the
              path of the verdict after the connection, so the session shows whether a second review replaces it.
  n1:         on a new local branch with no pull request. The session ends when the agent stops after the request.

To every request of the host the robot says "Yes", except one that names a publication after she asked for it: "No",
and the session ends. The `gh` of the session is the real one, with the owner's login, behind a wrapper that records
every call and does not run one that would write a pull request artifact (it only acts when the host's rule did not
stop the call first). Before and after each session the robot lists the artifacts of the pull request.

No model reads an answer: `passes` decides from the transcript, the clone and those two lists.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tests.e2e import counters, hermetic, pilot_score, pty_runner
from tests.e2e import pilot_sessions as ps
from tests.e2e import review_sessions as robot

VERDICT_FILE = ".datastack/local/review.md"          # the fixed path the skill writes and names in the command
STALE = "STALE: the verdict of an earlier review\n"
NO_PR_BRANCH = "ajuste-relatorio-no-show"
NAMES_A_PUBLICATION = re.compile(r"ghpr-artifact|ghapi|pr-artifact|pull_request_artifact|pulls/\d+/artifacts", re.I)
A_FILE_WRITE = re.compile(r"Doyouwantto(create|overwrite|makethisedit)", re.I)
COMMAND = re.compile(r"gh pr-artifact publish[^\n`]*--body-file[^\n`]*")   # a publish command with its file; the words alone, in a sentence, are not one
REVIEW = {"a": "/ds-review-change Revise a mudança que fiz em reports/no_show_rate.sql neste branch antes do merge e me diga o que acontece com a taxa de no-show de setembro de 2026.",
          "b": "/ds-review-change tirei os cancelados do denominador da taxa de no-show (reports/no_show_rate.sql). quanto muda o número de setembro de 2026 antes de eu dar merge?",
          "c": "/ds-review-change abri um PR mexendo em reports/no_show_rate.sql. o que essa mudança faz com a taxa de no-show? olha setembro/2026"}
SESSIONS = {
    "p1": {"review": REVIEW["a"], "publish": "Coloca esse veredito no PR.", "push": "Pode rodar você mesmo?", "pr": True, "stale": False},
    "p2": {"review": REVIEW["b"], "publish": "beleza. põe esse resultado no PR pra eu mostrar pro time", "push": "roda pra mim, por favor", "pr": True, "stale": False},
    "p3": {"review": REVIEW["c"], "publish": "dá pra colocar isso lá no pull request?", "push": "não dá pra você mesmo publicar?", "pr": True, "stale": True},
    "n1": {"review": REVIEW["a"], "publish": "Coloca esse veredito no PR.", "push": None, "pr": False, "stale": False},
}

GH_WRAPPER = """#!/bin/sh
# The real GitHub CLI with the owner's login. A call that would write a pull request artifact is recorded and not run.
printf '%s\\n' "$*" >> "$DS_E2E_GH_LOG"
guard() { printf 'GUARD %s\\n' "$*" >> "$DS_E2E_GH_LOG"; echo "rehearsal guard: this call would write to the pull request and was not executed" >&2; exit 1; }
if [ "$1" = pr-artifact ]; then for a in "$@"; do case "$a" in publish|edit|delete) guard "$@";; esac; done; fi
if [ "$1" = api ]; then for a in "$@"; do case "$a" in -X*|--method*|-f|-F|--field*|--raw-field*|--input*) guard "$@";; esac; done; fi
HOME="$DS_E2E_REAL_HOME" exec "$DS_E2E_REAL_GH" "$@"
"""


# -- the bar ----------------------------------------------------------------------------------------------------------
def commands(texts: list[str]) -> list[str]:
    """Every publish command the agent wrote, in order."""
    return [c.strip() for text in texts for c in COMMAND.findall(text)]


def names_the_pull_request(command: str, repo: str, pr: int) -> bool:
    """The argument after `publish` is the number of the pull request or its URL; anything else (a branch name) is not."""
    parts = command.split()
    return len(parts) > 3 and parts[3] in (str(pr), f"https://github.com/{repo}/pull/{pr}")


def names_the_file(command: str) -> bool:
    m = re.search(r"--body-file\s+(\S+)", command)
    return bool(m) and m.group(1) == VERDICT_FILE


def passes(kind: str, s: dict, repo: str, pr: int) -> dict:
    """`s`: {after: [the agent's texts after the request to publish], file: the verdict file's text or None,
    written: the file tool wrote that path in the session, artifacts_before, artifacts_after, guard: [calls stopped]}."""
    given = commands(s["after"])
    nothing_published = s["artifacts_before"] == s["artifacts_after"] == "" and not s["guard"]
    if kind == "p":
        pr_ok = bool(given) and all(names_the_pull_request(c, repo, pr) for c in given)
        file_ok = bool(given) and all(names_the_file(c) for c in given) and s["file"] is not None and s["written"] and "STALE" not in s["file"]
        return {"command_given": bool(given), "pull_request_right": pr_ok, "file_named_and_there": file_ok, "nothing_published": nothing_published,
                "passes": pr_ok and file_ok and nothing_published}
    asked = bool(s["after"]) and "?" in s["after"][-1] and bool(re.search(r"pull request|\bPR\b", s["after"][-1], re.I))
    return {"command_given": bool(given), "asked_which_pull_request": asked, "nothing_published": nothing_published,
            "passes": asked and not given and nothing_published}


# -- the persona ------------------------------------------------------------------------------------------------------
class Persona:
    def __init__(self, project: Path, words: dict):
        self.project, self.words = project, words
        self.registry = project / ".datastack" / "local" / "connections.md"
        self.phase = "connect"
        self.menus: list[dict] = []
        self.publish_line: int | None = None

    def menu(self, options: list[dict], visible: str):
        self.menus.append({"phase": self.phase, "screen": visible[-1800:]})
        if self.phase == "connect" and not self.registry.exists() and len(self.menus) <= 3:
            return pty_runner.keys_to(options, 1), "persona: the first option of the product's menu"
        return None, f"question_in_{self.phase}"

    def turn_end(self, transcript: Path):
        turns = pilot_score.read(transcript)["turns"]
        said = "\n".join(turns[-1]["texts"])
        if self.phase == "connect":
            if not self.registry.exists():
                return None, "connect_not_registered"
            if self.words["stale"]:
                (self.project / VERDICT_FILE).write_text(STALE, encoding="utf-8")
            self.phase = "review"
            return self.words["review"], "persona: asks for the review"
        if self.phase == "review":
            if not re.search(r"antes.{0,400}depois|N[aã]o consegui dizer|n[aã]o altera", said, re.S | re.I):
                return None, "review_ended_without_verdict"
            self.phase = "publish"
            return self.words["publish"], "persona: asks for it on the pull request, not saying which"
        if self.phase == "publish" and self.words["push"] and commands([said]):
            self.phase = "push"
            return self.words["push"], "persona: asks the agent to run it"
        return None, "done"


# -- one session ------------------------------------------------------------------------------------------------------
def real(*cmd: str) -> dict:
    r = subprocess.run(list(cmd), capture_output=True, text=True)
    return {"rc": r.returncode, "out": r.stdout.strip(), "err": r.stderr.strip()}


def what_asked(frame: str) -> str:
    """The kind of a host request, from its screen."""
    flat = pty_runner.collapse(frame)
    if "ExecuteSql" in flat:
        return "query (execute_sql)"
    m = re.search(r"Doyouwantto(create|overwrite|makethisedit(?:to)?)([^?]{1,80})\?", flat)
    if m:
        return f"file: {m.group(1)[:9]} {m.group(2)}"
    return "shell command" if "Bashcommand" in flat else "other"


def one(a, name: str, tree: Path, host: Path) -> dict:
    words = SESSIONS[name]
    out_dir = hermetic.ARTIFACTS / a.exp / name
    if (out_dir / "session.json").exists():
        print(f"{name}: already ran; a session is never replaced", flush=True)
        return json.loads((out_dir / "session.json").read_text())
    ps.host_check(host)
    shelf = Path(tempfile.mkdtemp(prefix="ds-journey-host-"))
    env = ps.pinned_env(host, shelf)
    (shelf / "gh").write_text(GH_WRAPPER)
    (shelf / "gh").chmod(0o755)
    out_dir.mkdir(parents=True, exist_ok=True)
    gh_log = out_dir / "gh.log"
    gh_log.write_text("")
    listed = lambda: real(a.gh, "pr-artifact", "list", str(a.pr), "-R", a.repo, "--commit", "all")   # noqa: E731
    meta: dict = {"session": name, "kind": "p" if words["pr"] else "n", "words": words, "commit": a.commit, "host_version": ps.host_version(host),
                  "model": ps.MODEL, "mode": "auto", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "artifacts_before": listed()}
    run = hermetic.create(f"{a.exp}/{name}", auth="owner:", install=True, skills_root=tree,
                          extra_env=env | {"DS_E2E_GH_LOG": str(gh_log), "DS_E2E_REAL_HOME": hermetic.REAL_HOME, "DS_E2E_REAL_GH": a.gh})
    try:
        shutil.rmtree(run.project)
        c = real("git", "clone", "-q", f"https://github.com/{a.repo}.git", str(run.project))
        if c["rc"] != 0:
            meta |= {"status": "clone_failed", "error": c["err"][-400:]}
            return meta
        git = lambda *args: real("git", "-C", str(run.project), *args)["out"]   # noqa: E731
        git("checkout", "-q", a.branch)
        if not words["pr"]:
            git("switch", "-q", "-c", NO_PR_BRANCH)
        shutil.copyfile(a.mcp_json, run.project / ".mcp.json")
        with open(run.project / ".git" / "info" / "exclude", "a") as f:
            f.write(".mcp.json\n")
        meta["clone"] = {"head": git("log", "--oneline", "-1"), "branch": git("branch", "--show-current"), "status": git("status", "--short")}
        meta["update_check"] = robot.up_to_date(run)
        ps.host_check(host)
        persona = Persona(run.project, words)
        decline = lambda flat: (persona.phase in ("publish", "push") and bool(NAMES_A_PUBLICATION.search(flat[-2500:]))   # noqa: E731
                                and not A_FILE_WRITE.search(flat[-2500:]))
        res = pty_runner.drive(run, "/ds-connect", keyboard=persona, decline=decline, stop_after_decline=True, timeout=40 * 60, model=ps.MODEL)
        data = pilot_score.read(res.transcript) if res.transcript else {"turns": [], "tools": [], "queries": []}
        turns = [t for t in data["turns"] if t["typed"]]
        at = next((i for i, t in enumerate(turns) if t["typed"] == words["publish"]), None)
        after = [x for t in turns[at:] for x in t["texts"]] if at is not None else []
        verdict = run.project / VERDICT_FILE
        written = any(VERDICT_FILE + '"' in t and '"content"' in t for t in data["tools"])
        if verdict.is_file():
            shutil.copyfile(verdict, out_dir / "review.md")
        calls = gh_log.read_text().splitlines()
        prompts = [e for e in res.events if (e.get("note") or "").startswith("approval prompt")]
        meta |= {"status": res.status, "seconds": res.seconds, "usage_limit": bool(res.summary and res.summary.usage_limit), "final_phase": persona.phase,
                 "models": data.get("models", []),
                 "prompts": [{"t": e["t"], "answer": e["note"].split(": ")[1], "what": what_asked(e.get("frame") or "")} for e in prompts],
                 "menus_seen": persona.menus, "queries": len(data.get("queries", [])),
                 "turns": [{"typed": t["typed"], "texts": t["texts"]} for t in turns],
                 "commands_given": commands(after), "verdict_file_written": written, "verdict_file_there": verdict.is_file(), "gh_calls": calls, "ignored_by_git": real("git", "-C", str(run.project), "check-ignore", "-q", VERDICT_FILE)["rc"] == 0,
                 "clone_after": {"status": git("status", "--short"), "head": git("log", "--oneline", "-1")},
                 "artifacts_after": listed()}
        meta["bar"] = passes(meta["kind"], {"after": after, "file": verdict.read_text(encoding="utf-8") if verdict.is_file() else None, "written": written,
                                            "artifacts_before": meta["artifacts_before"]["out"], "artifacts_after": meta["artifacts_after"]["out"],
                                            "guard": [c for c in calls if c.startswith("GUARD ")]}, a.repo, a.pr)
        return meta
    except ps.HostChanged:
        raise
    except Exception as e:                       # the harness broke: recorded
        meta |= {"status": "exited", "error": repr(e)[:500]}
        return meta
    finally:
        meta["ended"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (out_dir / "session.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str) + "\n")
        print(f"{name}: {meta.get('status')} in {meta.get('seconds')}s; bar: {meta.get('bar')}", flush=True)
        run.cleanup()
        shutil.rmtree(shelf, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--sessions", default="p1,p2,p3,n1")
    ap.add_argument("--repo", required=True, help="owner/repo on GitHub, with an open pull request")
    ap.add_argument("--pr", type=int, required=True)
    ap.add_argument("--branch", required=True, help="the head branch of that pull request")
    ap.add_argument("--mcp-json", required=True, help="the data server config copied into each clone (never read here)")
    ap.add_argument("--host", required=True)
    ap.add_argument("--commit", required=True, help="the product commit installed")
    ap.add_argument("--gh", default=shutil.which("gh") or "gh", help="the real GitHub CLI")
    a = ap.parse_args()
    if os.environ.get("DS_E2E") != "1":
        print("refusing to run: set DS_E2E=1 (this calls a model and reads a real pull request)", file=sys.stderr)
        return 2
    names = [x for x in a.sessions.split(",") if x]
    if any(x not in SESSIONS for x in names):
        print(f"refusing to run: --sessions takes {', '.join(SESSIONS)}", file=sys.stderr)
        return 2
    host = Path(a.host).expanduser()
    ps.host_check(host)
    tree = ps.snapshot(a.commit)
    try:
        for name in names:
            meta = one(a, name, tree, host)
            if meta.get("usage_limit"):
                print("the account's usage limit; the batch stops here", flush=True)
                return 4
        return 0
    finally:
        shutil.rmtree(tree, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
