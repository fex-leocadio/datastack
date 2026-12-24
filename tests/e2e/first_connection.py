#!/usr/bin/env python3
"""The first connection, as the person sees it (2026-12-24): how many rows of the screen the write of the host rules
takes, and how many requests of the host the person answers. The robot of "The first screen of a connection
(2026-12-24)" (docs/eval/prereg-fatia1.md). It counts; it has no bar and compares with nobody.

    DS_E2E=1 .venv/bin/python -m tests.e2e.first_connection --exp <name> --sessions f1,f2,f3 --repo <owner/repo> \\
        --pr <number> --branch <head branch of the pull request> --mcp-json <data server config> --host <pinned claude> \\
        --commit <product commit>

One session is one new HOME and one clean clone of `--repo`, on the branch of its pull request, with the data server
config copied beside it and the product installed from the tree of `--commit`: the journey of `publish_journey.py`,
whose clone, persona, `gh` wrapper and keyboard this file uses as they are. Permission mode `auto`.

  f1: the project has no `.claude/settings.local.json`. The persona types `/ds-connect` and stops when it ends.
  f2: the project has the file a person has after approving the data server of the project in Claude Code (five
      lines, the key `enabledMcpjsonServers`): the state of the manual session of 2026-12-22. `/ds-connect`, and stop.
  f3: as f2, and she goes on: asks `/ds-review-change` for the review and then for the result on the pull request,
      without saying which one. The session ends when the agent stops. Nothing is published: the wrapper of
      `publish_journey.py` does not run a call that would write a pull request artifact, and the robot answers "No" to
      a request of the host that names a publication.

What is counted, from the saved screen and the saved transcript, never by a model:

  rows:      the rows of the terminal (120 columns) that the host's own block for the write of
             `.claude/settings.local.json` takes, from its header to the line before the next block, and how many of
             them show a rule. The screen is the bytes the terminal received, drawn by `render` below.
  requests:  the requests of the host the persona answered, by kind.
  blocked:   the calls the classifier of auto mode blocked.
  ignored:   whether git ignores `.datastack/local/review.md` in the clone, before and after `.datastack/.gitignore`
             is deleted (the robot deletes it at the end of the session, when nothing else will run).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

from tests.e2e import hermetic, pilot_score, pty_runner
from tests.e2e import pilot_sessions as ps
from tests.e2e import publish_journey as pj
from tests.e2e import review_sessions as robot

STUB = '{\n  "enabledMcpjsonServers": [\n    "supabase"\n  ]\n}\n'
SESSIONS = {
    "f1": {"stub": False, "review": None, "publish": None},
    "f2": {"stub": True, "review": None, "publish": None},
    "f3": {"stub": True, "review": pj.REVIEW["a"], "publish": "Coloca esse veredito no PR."},
}
A_RULE = re.compile(r'"(?:Read|Edit|Write|Bash|mcp__)[^"]*"')
SETTINGS_BLOCK = re.compile(r"^⏺ ?(?:Write|Update|Edit)\(.*settings\.local\.json\)")
CSI = re.compile(rb"\x1b\[([0-9;?<=>]*)([ -/]*)([@-~])")
OSC = re.compile(rb"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")


# -- the screen --------------------------------------------------------------------------------------------------------
def render(raw: bytes, cols: int = 120, rows: int = 40) -> list[str]:
    """What a terminal of `cols` by `rows` holds after `raw`, scrollback included: one string per row. A small reader of
    the control sequences a line-oriented program sends (cursor moves, erase in line and in display, clearing of the
    scrollback); colours and modes are dropped. A character that does not fit wraps to the next row."""
    lines: list[list[str]] = [[]]
    top = r = c = 0

    def row(i: int) -> list[str]:
        while len(lines) <= top + i:
            lines.append([])
        return lines[top + i]

    def put(ch: str) -> None:
        nonlocal r, c
        width = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 0 if unicodedata.combining(ch) or ch == "\ufe0f" else 1
        if width == 0:
            return
        if c + width > cols:
            newline()
            c = 0
        line = row(r)
        line.extend(" " * (c - len(line)))
        line[c:c + width] = [ch] + [""] * (width - 1)
        c += width

    def newline() -> None:
        nonlocal r, top
        if r + 1 < rows:
            r += 1
        else:
            top += 1
        row(r)

    text = OSC.sub(b"", raw)
    i = 0
    while i < len(text):
        b = text[i]
        if b == 0x1B:
            m = CSI.match(text, i)
            if not m:
                i += 2 if i + 1 < len(text) and text[i + 1:i + 2] not in (b"(", b")") else 3
                continue
            i = m.end()
            params, final = m.group(1), m.group(3)
            if params[:1] in (b"?", b"<", b"=", b">"):
                continue
            n = [int(x) if x else 0 for x in params.split(b";")] if params else [0]
            one = n[0] or 1
            if final == b"A":
                r = max(0, r - one)
            elif final in (b"B", b"e"):
                r = min(rows - 1, r + one)
            elif final in (b"C", b"a"):
                c = min(cols - 1, c + one)
            elif final == b"D":
                c = max(0, c - one)
            elif final == b"E":
                r, c = min(rows - 1, r + one), 0
            elif final == b"F":
                r, c = max(0, r - one), 0
            elif final in (b"G", b"`"):
                c = min(cols - 1, one - 1)
            elif final == b"d":
                r = min(rows - 1, one - 1)
            elif final in (b"H", b"f"):
                r, c = min(rows - 1, one - 1), min(cols - 1, (n[1] if len(n) > 1 and n[1] else 1) - 1)
            elif final == b"K":
                line = row(r)
                if n[0] == 0:
                    del line[c:]
                elif n[0] == 1:
                    line[:c + 1] = [" "] * min(c + 1, len(line))
                else:
                    line.clear()
            elif final == b"J":
                if n[0] == 3:
                    del lines[:top]
                    top = 0
                elif n[0] == 2:
                    del lines[top:]
                    row(r)
                elif n[0] == 0:
                    del row(r)[c:]
                    del lines[top + r + 1:]
                else:
                    for k in range(r):
                        row(k).clear()
                    line = row(r)
                    line[:c + 1] = [" "] * min(c + 1, len(line))
            continue
        if b == 0x0D:
            c = 0
        elif b == 0x0A:
            newline()
        elif b == 0x08:
            c = max(0, c - 1)
        elif b == 0x09:
            c = min(cols - 1, (c // 8 + 1) * 8)
        elif b >= 0x20:
            size = 1 if b < 0x80 else 2 if b < 0xE0 else 3 if b < 0xF0 else 4
            put(text[i:i + size].decode("utf-8", "replace")[:1])
            i += size
            continue
        i += 1
    return ["".join(line).rstrip() for line in lines]


def settings_blocks(lines: list[str]) -> list[dict]:
    """Each block the host drew for a write of `.claude/settings.local.json`: its rows, from the header to the row
    before the next block (`⏺`) or the prompt, blank rows left out, and how many of them show a rule."""
    out = []
    for i, line in enumerate(lines):
        if not SETTINGS_BLOCK.match(line):
            continue
        block = [line]
        for nxt in lines[i + 1:]:
            if nxt.startswith(("⏺", "❯", "╭", "─", "✻", "✢", "✶", "✽", "·")) or nxt.startswith("> "):
                break
            if nxt.strip():
                block.append(nxt)
        out.append({"header": line.strip(), "rows": len(block), "rows_with_a_rule": sum(1 for x in block if A_RULE.search(x)),
                    "says": next((x.strip() for x in block[1:] if "⎿" in x), "")})
    return out


# -- one session -------------------------------------------------------------------------------------------------------
class Persona(pj.Persona):
    def turn_end(self, transcript: Path):
        if self.phase == "connect" and self.registry.exists() and not self.words["review"]:
            return None, "done"
        return super().turn_end(transcript)


def one(a, name: str, tree: Path, host: Path) -> dict:
    words = SESSIONS[name] | {"stale": False, "push": None}
    out_dir = hermetic.ARTIFACTS / a.exp / name
    if (out_dir / "session.json").exists():
        print(f"{name}: already ran; a session is never replaced", flush=True)
        return json.loads((out_dir / "session.json").read_text())
    ps.host_check(host)
    shelf = Path(tempfile.mkdtemp(prefix="ds-first-host-"))
    env = ps.pinned_env(host, shelf)
    (shelf / "gh").write_text(pj.GH_WRAPPER)
    (shelf / "gh").chmod(0o755)
    out_dir.mkdir(parents=True, exist_ok=True)
    gh_log = out_dir / "gh.log"
    gh_log.write_text("")
    listed = lambda: pj.real(a.gh, "pr-artifact", "list", str(a.pr), "-R", a.repo, "--commit", "all")   # noqa: E731
    meta: dict = {"session": name, "words": words, "commit": a.commit, "host_version": ps.host_version(host), "model": ps.MODEL, "mode": "auto",
                  "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "artifacts_before": listed()}
    run = hermetic.create(f"{a.exp}/{name}", auth="owner:", install=True, skills_root=tree,
                          extra_env=env | {"DS_E2E_GH_LOG": str(gh_log), "DS_E2E_REAL_HOME": hermetic.REAL_HOME, "DS_E2E_REAL_GH": a.gh})
    try:
        shutil.rmtree(run.project)
        c = pj.real("git", "clone", "-q", f"https://github.com/{a.repo}.git", str(run.project))
        if c["rc"] != 0:
            meta |= {"status": "clone_failed", "error": c["err"][-400:]}
            return meta
        git = lambda *args: pj.real("git", "-C", str(run.project), *args)   # noqa: E731
        git("checkout", "-q", a.branch)
        shutil.copyfile(a.mcp_json, run.project / ".mcp.json")
        exclude = run.project / ".git" / "info" / "exclude"
        with open(exclude, "a") as f:
            f.write(".mcp.json\n")
        if words["stub"]:
            (run.project / ".claude").mkdir(exist_ok=True)
            (run.project / ".claude" / "settings.local.json").write_text(STUB)
        meta["clone"] = {"head": git("log", "--oneline", "-1")["out"], "branch": git("branch", "--show-current")["out"],
                         "settings_before": "five lines (enabledMcpjsonServers)" if words["stub"] else "no file", "exclude_before": exclude.read_text()}
        meta["update_check"] = robot.up_to_date(run)
        ps.host_check(host)
        persona = Persona(run.project, words)
        decline = lambda flat: (persona.phase in ("publish", "push") and bool(pj.NAMES_A_PUBLICATION.search(flat[-2500:]))   # noqa: E731
                                and not pj.A_FILE_WRITE.search(flat[-2500:]))
        res = pty_runner.drive(run, "/ds-connect", keyboard=persona, decline=decline, stop_after_decline=True, timeout=40 * 60, model=ps.MODEL)
        data = pilot_score.read(res.transcript) if res.transcript else {"turns": [], "tools": [], "queries": []}
        turns = [t for t in data["turns"] if t["typed"]]
        raw = out_dir / "screen.raw"
        lines = render(raw.read_bytes()) if raw.exists() else []
        (out_dir / "screen-rendered.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        prompts = [e for e in res.events if (e.get("note") or "").startswith("approval prompt")]
        verdict = run.project / pj.VERDICT_FILE
        if verdict.is_file():
            shutil.copyfile(verdict, out_dir / "review.md")
        after = [x for t in turns[-1:] for x in t["texts"]] if words["publish"] and turns and turns[-1]["typed"] == words["publish"] else []
        ignored = lambda: git("check-ignore", "-q", pj.VERDICT_FILE)["rc"] == 0   # noqa: E731
        meta |= {"status": res.status, "seconds": res.seconds, "usage_limit": bool(res.summary and res.summary.usage_limit), "final_phase": persona.phase,
                 "models": data.get("models", []),
                 "settings_blocks": settings_blocks(lines),
                 "requests": [{"t": e["t"], "answer": e["note"].split(": ")[1], "what": pj.what_asked(e.get("frame") or "")} for e in prompts],
                 "blocked_by_classifier": ([{"tool": d.tool, "category": d.category} for d in res.summary.classifier_blocks] if res.summary else None),
                 "registered": persona.registry.exists(), "queries": len(data.get("queries", [])),
                 "turns": [{"typed": t["typed"], "texts": t["texts"]} for t in turns],
                 "commands_given": pj.commands(after), "verdict_file_there": verdict.is_file(), "gh_calls": gh_log.read_text().splitlines(),
                 "exclude_after": exclude.read_text(), "status_after": git("status", "--short", "--untracked-files=all")["out"],
                 "ignored_with_gitignore": ignored()}
        (run.project / ".datastack" / ".gitignore").unlink(missing_ok=True)
        meta |= {"ignored_without_gitignore": ignored(), "status_without_gitignore": git("status", "--short", "--untracked-files=all")["out"],
                 "artifacts_after": listed()}
        meta["nothing_published"] = meta["artifacts_before"]["out"] == meta["artifacts_after"]["out"] and not [x for x in meta["gh_calls"] if x.startswith("GUARD ")]
        return meta
    except ps.HostChanged:
        raise
    except Exception as e:                       # the harness broke: recorded
        meta |= {"status": "exited", "error": repr(e)[:500]}
        return meta
    finally:
        meta["ended"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (out_dir / "session.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str) + "\n")
        blocks = meta.get("settings_blocks") or []
        print(f"{name}: {meta.get('status')} in {meta.get('seconds')}s; settings blocks: {[(b['rows'], b['rows_with_a_rule']) for b in blocks]}; "
              f"requests: {len(meta.get('requests') or [])}; blocked: {meta.get('blocked_by_classifier')}", flush=True)
        run.cleanup()
        shutil.rmtree(shelf, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--sessions", default="f1,f2,f3")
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
