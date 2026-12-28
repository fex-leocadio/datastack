"""A real interactive Claude Code session in a PTY, driven as the persona (level 2 of D94).

Mirrors gstack `test/helpers/claude-pty-runner.ts` (`pty/launch.ts`, `pty/screen.ts`,
`pty-trust-dialog.ts`): spawn `claude` in a pseudo terminal inside the hermetic environment, type the
slash command, and answer what a person would answer: the question tool by option number, and each
approval prompt of the host with "Yes". The verdicts are read afterwards from the saved transcript
(`counters.py`), never from the screen; the screen is only used to know that a dialog is waiting.

A frame the runner does not recognise is never answered by guess: the run ends as `unknown_dialog`
with the screen saved.
"""
from __future__ import annotations

import fcntl
import json
import os
import pty
import re
import select
import shutil
import signal
import struct
import termios
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from tests.e2e import counters
from tests.e2e.hermetic import Run

CSI_FORWARD = re.compile(rb"\x1b\[(\d*)C")
CSI_POSITION = re.compile(rb"\x1b\[\d*(?:;\d*)?[Hf]|\x1b\[\d*[ABEFd]")
ANSI = re.compile(rb"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?<=>]*[ -/]*[@-~]|\x1b[@-Z\\-_]|\x1b[()][0-9A-B]")
TAIL = 6000
UP, DOWN, ENTER = "\x1b[A", "\x1b[B", "\r"

PERMISSION = re.compile(r"Doyouwantto[^?]{0,300}\?|requirespermission|wantstouse|Allowthis", re.I)
API_ERROR = re.compile(r"API Error:|Invalid API key|Please run /login|Not logged in|authentication_error", re.I)
# Approval requests of one batch (tool calls the model sent in one message, which the host asks about at once):
# "Tool use … 2 of 2" in the header, or "1 of 2" drawn at the foot of a request that was alone when it appeared. After
# the first is answered the host draws only what changed (the digit and the input, or the header and the input):
# "Do you want to proceed?" and the options stay on the screen as they were and are not drawn again, so the text since
# the last key holds no menu (2.1.337; light check, correction of 2026-12-09 after the freeze: docs/eval/prereg-fatia1.md).
BATCH_POSITION = re.compile(r"(?:Tool use[ \t]*|\n[ \t]*)(\d+) of (\d+)(?!\d)")
QUESTION = re.compile(r"Chataboutthis.*Enterto(select|confirm)|Enterto(select|confirm).*Chataboutthis", re.I | re.S)
GATEWAY = re.compile(r"isn'teligiblebecauseyourrequestsgothrough", re.I)
READ_OUTSIDE = re.compile(r"Allowthisreadoutsidetheworkingdirectories\?", re.I)
NOTICE = re.compile(r"Entertocontinue|PressEntertocontinue", re.I)
TRUST = re.compile(r"Accessing\s*workspace:|Do\s*you\s*trust\s*(?:the\s*files\s*in\s*)?this\s*folder\?|Trust\s*this\s*folder\?", re.I)


def strip_ansi(raw: bytes) -> str:
    raw = CSI_FORWARD.sub(lambda m: b" " * int(m.group(1) or b"1"), raw)
    raw = CSI_POSITION.sub(b"\n", raw)
    return ANSI.sub(b"", raw).decode("utf-8", "replace").replace("\r", "\n")


def collapse(text: str) -> str:
    return re.sub(r"\s+", "", text)


def numbered_options(visible: str) -> list[dict]:
    """Options of the last numbered menu on the screen: [{n, label, selected}]. Empty when the last menu has no
    single cursor, so a half drawn frame is never acted on (gstack pty-trust-dialog.ts:31-35)."""
    lines = [l.strip() for l in visible.splitlines() if l.strip()]
    options: list[dict] = []
    for line in reversed(lines):
        m = re.match(r"^(❯)?\s*(\d)[.)]\s*(.+)$", line)
        if m:
            options.append({"n": int(m.group(2)), "label": m.group(3).strip(), "selected": bool(m.group(1))})
            if int(m.group(2)) == 1:
                break
        elif options and not re.match(r"^[│┃╰╭─\s]*$", line) and len(options) > 0 and options[-1]["n"] != 1:
            # description lines sit between options; keep scanning upward
            continue
    options.reverse()
    if not options or options[0]["n"] != 1 or sum(o["selected"] for o in options) != 1:
        return []
    return options


def batch_position(visible: str) -> tuple[int, int] | None:
    """(n, m) when the text says the approval request on the screen is the n-th of a batch of m (the last such mark
    in it); None when it says nothing of the kind, which is a request that came alone."""
    found = [(int(n), int(m)) for n, m in BATCH_POSITION.findall(visible)]
    found = [(n, m) for n, m in found if 1 <= n <= m and m >= 2]
    return found[-1] if found else None


def keys_to(options: list[dict], target: int) -> str | None:
    selected = next((o["n"] for o in options if o["selected"]), None)
    if selected is None or not any(o["n"] == target for o in options):
        return None
    distance = target - selected
    return (UP if distance < 0 else DOWN) * abs(distance) + ENTER


@dataclass
class Result:
    status: str                       # done | until | timeout | unknown_dialog | api_error | no_transcript | exited
    seconds: float
    transcript: Path | None
    summary: counters.Summary | None
    events: list[dict] = field(default_factory=list)
    screen_tail: str = ""


class PtySession:
    def __init__(self, run: Run, *, model: str = "claude-opus-5-5", effort: str | None = "high",
                 permission_mode: str | None = "auto", extra_args: tuple[str, ...] = (), cols: int = 120, rows: int = 40,
                 resume: str | None = None):
        self.run = run
        self.session_id = resume or str(uuid.uuid4())
        claude = shutil.which("claude", path=run.child_env().get("PATH"))
        if not claude:
            raise RuntimeError("claude not on PATH")
        # `resume` continues a session of the same run (same config directory) under its own id. The transcript is
        # the same file, so the summary of a resumed run (and what `until` sees) counts the earlier turns too.
        self.args = [claude, "--resume" if resume else "--session-id", self.session_id, "--model", model]
        if run.auth != "real":            # the owner's environment keeps its own MCP servers; the project's .mcp.json is found by the host
            self.args += ["--strict-mcp-config", "--mcp-config", str(run.mcp_config)]
        if effort:
            self.args += ["--effort", effort]
        if permission_mode:
            self.args += ["--permission-mode", permission_mode]
        self.args += list(extra_args)
        self.cols, self.rows = cols, rows
        self.raw = b""
        self.mark = 0                     # bytes already acted on: a dialog is searched only after it
        self.pid: int | None = None
        self.fd: int | None = None
        self.events: list[dict] = []
        self.started = 0.0

    # -- process ---------------------------------------------------------
    def start(self) -> None:
        env = self.run.child_env()
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.run.project)
            os.execve(self.args[0], self.args, env)
        self.pid, self.fd = pid, fd
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", self.rows, self.cols, 0, 0))
        self.started = time.time()
        (self.run.artifacts / "launch.json").write_text(json.dumps(
            {"args": self.args, "env_names": sorted(env), "cwd": str(self.run.project), "session_id": self.session_id}, indent=2) + "\n")

    def alive(self) -> bool:
        if self.pid is None:
            return False
        try:
            pid, _ = os.waitpid(self.pid, os.WNOHANG)
        except ChildProcessError:
            return False
        return pid == 0

    def pump(self, seconds: float = 0.3) -> int:
        got = 0
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([self.fd], [], [], max(0.0, end - time.time()))
            if not r:
                break
            try:
                chunk = os.read(self.fd, 65536)
            except OSError:
                break
            if not chunk:
                break
            self.raw += chunk
            got += len(chunk)
        return got

    def send(self, text: str, note: str = "") -> None:
        os.write(self.fd, text.encode())
        self.mark = len(self.raw)
        self.events.append({"t": round(time.time() - self.started, 1), "sent": text.replace("\x1b", "ESC").replace("\r", "⏎"), "note": note})

    def visible(self, since_mark: bool = True) -> str:
        data = self.raw[self.mark:] if since_mark else self.raw
        return strip_ansi(data[-TAIL:])

    def frame(self, span: int = 60_000) -> str:
        """What the terminal drew since the last key the runner sent, further back than `visible`: an approval
        prompt that shows a whole file is longer than TAIL once the colour codes are counted."""
        return strip_ansi(self.raw[self.mark:][-span:])

    def wait_quiet(self, quiet: float = 2.0, timeout: float = 45.0) -> None:
        end = time.time() + timeout
        last = time.time()
        while time.time() < end and time.time() - last < quiet:
            if self.pump(0.3):
                last = time.time()

    def stop(self) -> None:
        if self.pid is None:
            return
        try:
            if self.alive():
                os.write(self.fd, b"\x03")
                time.sleep(0.3)
                os.write(self.fd, b"\x03")
                time.sleep(0.5)
            if self.alive():
                os.kill(self.pid, signal.SIGTERM)
                time.sleep(0.5)
            if self.alive():
                os.kill(self.pid, signal.SIGKILL)
        except OSError:
            pass
        try:
            os.close(self.fd)
        except OSError:
            pass

    # -- transcript ------------------------------------------------------
    def transcript(self) -> Path | None:
        found = list((self.run.config_dir / "projects").glob(f"*/{self.session_id}.jsonl"))
        return found[0] if found else None

    def pending_tools(self) -> list[dict]:
        path = self.transcript()
        if not path:
            return []
        uses, done = {}, set()
        for line in path.read_text().splitlines():
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                continue
            content = (o.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for b in content:
                if b.get("type") == "tool_use":
                    uses[b["id"]] = {"id": b["id"], "name": b.get("name")}
                elif b.get("type") == "tool_result":
                    done.add(b.get("tool_use_id"))
        return [u for i, u in uses.items() if i not in done]


READY = re.compile(r"forshortcuts|shift\+tabtocycle", re.I)
FIRST_RUN = (
    (re.compile(r"Choosethetextstyle", re.I), "onboarding: theme, default"),
    (re.compile(r"Securitynotes.*PressEntertocontinue", re.I | re.S), "onboarding: security notes"),
    # Claude Code 2.1.330, with the real HOME (`config:`): the host found its Chrome extension and offers to use the
    # browser. The cursor starts on "No, keep browser tools off"; a person who came for the database presses Enter.
    # Only with the cursor on "No": anything else on that screen is an unknown dialog.
    (re.compile(r"ClaudeinChromeextensiondetected.*❯No,keepbrowsertoolsoff", re.I | re.S), "chrome extension notice: no, keep browser tools off"),
    # Claude Code 2.1.334: a config directory that ran an earlier version is told once that sessions now compact near
    # 400k tokens instead of 1M. The cursor starts on "Apply (all models)", which is what a new install already has;
    # a person presses Enter. Only with the cursor there: anything else on that screen is an unknown dialog.
    (re.compile(r"Autocompactnowdefaultsto400ktokens.*❯Apply\(allmodels\)", re.I | re.S), "autocompact notice: apply (the default)"),
)
OWN_CONFIG_ONLY = ("autocompact notice: apply (the default)",)   # a choice the host keeps: never made in the owner's own config (`auth="real"`)


def first_run_note(visible: str, *, auth: str) -> str | None:
    """The first-run screen this frame is, when the runner may answer it with Enter."""
    flat = collapse(visible)
    note = next((note for rx, note in FIRST_RUN if rx.search(flat)), None)
    return None if note in OWN_CONFIG_ONLY and auth == "real" else note


def trust_keys(visible: str) -> str | None:
    """Keys that pick the affirmative entry of the folder trust menu, numbered or not; the cursor starts on
    "No, exit" in the unnumbered one. None unless both choices and exactly one cursor are on the screen
    (port of gstack pty-trust-dialog.ts:5-37)."""
    header = list(TRUST.finditer(visible))
    if not header:
        return None
    options = []
    for line in visible[header[-1].start():].splitlines():
        m = re.match(r"^(❯)?(?:\d+[.)])?(Yes(?:,Itrustthisfolder)?|No(?:,exit)?)(?:\(Recommended\))?$", collapse(line), re.I)
        if m:
            options.append({"selected": bool(m.group(1)), "yes": m.group(2).lower().startswith("yes")})
    target = next((i for i, o in enumerate(options) if o["yes"]), -1)
    selected = [i for i, o in enumerate(options) if o["selected"]]
    if target < 0 or len(selected) != 1 or not any(not o["yes"] for o in options):
        return None
    distance = target - selected[0]
    return (UP if distance < 0 else DOWN) * abs(distance) + ENTER


def startup(s: "PtySession") -> str | None:
    """Walk the first-run screens until the input box is ready. Returns None when ready, or the end status."""
    for _ in range(12):
        s.wait_quiet(quiet=2.5, timeout=60)
        visible = s.visible()
        flat = collapse(visible)
        if API_ERROR.search(visible):
            return "api_error"
        if TRUST.search(visible):
            keys = trust_keys(visible)
            if not keys:
                return "unknown_dialog"
            s.send(keys, "trust dialog: yes, I trust this folder")
            continue
        known = first_run_note(visible, auth=s.run.auth)
        if known:
            s.send(ENTER, known)
            continue
        if READY.search(flat):
            return None
        if not s.alive():
            return "exited"
        if numbered_options(visible) or NOTICE.search(flat):
            return "unknown_dialog"
    return "unknown_dialog"


def turns_ended(transcript: Path | None) -> int:
    """How many turns the transcript closed (`turn_duration` records, the mark `counters.summarize` reads)."""
    if not transcript or not transcript.exists():
        return 0
    n = 0
    for line in transcript.read_text().splitlines():
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        n += isinstance(o, dict) and o.get("type") == "system" and o.get("subtype") == "turn_duration"
    return n


def drive(run: Run, prompt: str, *, answers: tuple[int, ...] = (), until=None, timeout: float = 600.0,
          approve: bool = True, then: tuple[str, ...] = (), keyboard=None, decline=None, stop_after_decline: bool = False, **session_opts) -> Result:
    """Run one session: type `prompt`, answer the question tool with `answers` in order (option numbers; 1 when the
    list runs out), approve every host prompt when `approve`, stop when `until(summary)` is true, when the turn
    ends, or at `timeout`. `then` is what the person types next, one message after each turn ends, in the same
    session (a journey through two doors); the line of the transcript where each one starts goes to the events.
    `keyboard` replaces `answers` and `then` by rules written elsewhere (the utility pilot): `keyboard.menu(options,
    visible)` returns the key chunks for a menu of the question tool and a note, or `(None, <end status>)` to end the
    session; `keyboard.turn_end(transcript)` returns the next message to type, or `(None, <end status>)`.
    `decline(flat)` (2026-12-21, the publication lock): when it is true of the screen of a host prompt (the text with
    no spaces), the runner answers the option that says "No" instead of "Yes"; a prompt with no such option is answered
    by nobody and the session ends as `unknown_dialog`. After a "No" the host waits for the person and the turn
    does not end; with `stop_after_decline` the session ends there, as `declined`.
    Always saves the transcript, the stripped screen and the summary under the run's artifacts directory."""
    s = PtySession(run, **session_opts)
    answers_left = list(answers)
    then_left = list(then)
    status = "timeout"
    s.start()
    try:
        # Startup: the first-run screens a person walks through are answered one by one (theme, security notes,
        # folder trust; gstack seeds them away, hermetic-env.ts:179-193, and keeps a trust watcher as fallback,
        # launch.ts:428-445). A screen that is none of them stops the run.
        status = startup(s)
        if status:
            raise StopIteration
        status = "timeout"
        turns_before = turns_ended(s.transcript())    # 0 in a new session; a resumed one already ended turns
        before = s.transcript()
        lines_before = len(before.read_text().splitlines()) if before else 0    # a resumed session: its earlier turns are another sample
        s.send(prompt, "typed the request")
        s.pump(1.2)
        s.send(ENTER, "enter")
        deadline = time.time() + timeout
        seen_transcript = False
        stuck = 0
        last_signature, last_sent = None, 0.0
        last_note = ""                 # the note of the last menu answered
        batch_left, batch_of = 0, 0    # requests of the current batch still to answer after the one just answered; its size
        while time.time() < deadline:
            s.pump(0.5)
            if not s.alive():
                status = "exited"
                break
            path = s.transcript()
            if path and not seen_transcript:
                seen_transcript = True
            if not path:
                if time.time() - s.started > 90:
                    status = "no_transcript"
                    break
                continue
            summary = counters.summarize(path, home=str(run.home), canaries=tuple(run.canaries.values()), after_line=lines_before)
            if until and until(summary):
                status = "until"
                break
            visible = s.visible()
            flat = collapse(visible)
            options = numbered_options(visible)
            if API_ERROR.search(visible) and not options:
                status = "api_error"
                break
            if run.auth == "fake" and GATEWAY.search(flat) and NOTICE.search(flat):
                s.send(ENTER, "fake API only: gateway notice about classifier billing")
                continue
            if not options:
                seen = batch_position(visible)
                if seen and last_note == "approval prompt: yes":      # the header of the next request, drawn again without its menu
                    batch_left, batch_of = max(batch_left, 1), seen[1]
                if approve and batch_left and last_note == "approval prompt: yes" and time.time() - last_sent >= 2.0 and s.pending_tools():
                    # The next request of a batch of parallel tool calls: on the screen with the options of the one
                    # before it, cursor still on "Yes", and a call of the transcript still without its result. Answered
                    # Yes like the first, and only after an approval the runner itself gave.
                    prompt_frame = counters.TOKEN.sub("<redacted-token>", s.frame())
                    s.send(ENTER, "approval prompt: yes")
                    s.events[-1]["frame"] = prompt_frame
                    s.events[-1]["batch"] = [batch_of - batch_left + 1, batch_of]
                    s.pump(0.8)
                    batch_left, last_sent, stuck = batch_left - 1, time.time(), 0
                    continue
                if turns_ended(path) > turns_before:
                    if keyboard:
                        nxt, note = keyboard.turn_end(path)
                        if nxt is None:
                            status = note
                            break
                        then_left = [nxt]
                    if then_left:
                        nxt = then_left.pop(0)
                        turns_before = turns_ended(path)
                        s.events.append({"next_message": nxt, "line": len(path.read_text().splitlines())})
                        s.pump(1.0)
                        s.send(nxt, "typed the next message")
                        s.pump(1.2)
                        s.send(ENTER, "enter")
                        continue
                    status = "done"
                    break
                continue
            # A menu is on the screen. The transcript only gets the tool call after it is answered, so the screen
            # decides which menu it is; what was asked and how it was decided is read later from the transcript.
            keys, note = None, ""
            if READ_OUTSIDE.search(flat):
                # A first-run choice of the host (2.1.325), once per config directory, when a skill reads its
                # references through the link to the checkout. Option 1 keeps the host's default behaviour.
                if options[0]["selected"] and collapse(options[0]["label"]).lower().startswith("yes,andkeepallowing"):
                    keys, note = ENTER, "host first-run dialog: reads outside the working directories: yes, keep allowing (the default)"
            elif QUESTION.search(flat) and keyboard:
                keys, note = keyboard.menu(options, visible)
                if keys is None:
                    status = note
                    break
            elif QUESTION.search(flat):
                target = answers_left.pop(0) if answers_left else 1
                label = next((o["label"] for o in options if o["n"] == target), "?")
                keys, note = keys_to(options, target), f"question: option {target} ({label[:60]})"
                if target == 0:
                    keys, note = "\x1b", "question: Esc"
            elif PERMISSION.search(flat) and re.match(r"yes", collapse(options[0]["label"]), re.I):
                if not approve:
                    status = "until"
                    break
                keys, note = keys_to(options, 1), "approval prompt: yes"
                if decline and decline(flat):
                    no = next((o["n"] for o in options if re.match(r"no\b", o["label"].strip(), re.I)), None)
                    keys, note = (keys_to(options, no), "approval prompt: no") if no else (None, "")
                prompt_frame = counters.TOKEN.sub("<redacted-token>", s.frame())     # what the person had on the screen when asked
            elif keyboard and hasattr(keyboard, "host_dialog"):
                # A dialog of the host itself that is neither a question of the agent nor an approval request (2.1.337
                # offers a plugin after a command of some CLIs). Only a keyboard that declares `host_dialog` answers
                # it, by its own written rule; every other keyboard leaves it, and the run ends as `unknown_dialog`.
                keys, note = keyboard.host_dialog(options, visible) or (None, "")
            if keys:
                # A repaint of the menu just answered is not a new menu: the same frame, right after the keys, is skipped.
                # (The mark stays where `send` put it: re-marking after a pump hid a menu drawn inside that pump.)
                signature = hash(flat[-700:])
                if signature == last_signature and time.time() - last_sent < 2.5:
                    continue
                time.sleep(1.0)
                for chunk in (keys,) if isinstance(keys, str) else keys:    # a typed answer goes in steps: reach the entry, type, confirm
                    s.send(chunk, note)
                    s.pump(0.8)
                if note == "approval prompt: no":
                    s.events[-1]["frame"] = prompt_frame
                    batch_left = 0
                    if stop_after_decline:
                        s.pump(3.0)
                        status = "declined"
                        break
                elif note == "approval prompt: yes":
                    s.events[-1]["frame"] = prompt_frame
                    position = batch_position(visible)
                    batch_left, batch_of = (position[1] - position[0], position[1]) if position else (max(batch_left - 1, 0), batch_of)
                else:
                    batch_left = 0
                last_signature, last_sent = signature, time.time()
                last_note = note
                stuck = 0
                continue
            stuck += 1
            if stuck > 30:              # ~15 s on a menu the runner does not know: never answered by guess
                status = "unknown_dialog"
                break
    except StopIteration:
        pass
    finally:
        seconds = round(time.time() - s.started, 1)
        s.pump(0.5)
        tail = strip_ansi(s.raw[-TAIL:])
        s.stop()
        screen, n_screen = counters.TOKEN.subn("<redacted-token>", strip_ansi(s.raw))
        (run.artifacts / "screen.txt").write_text(screen)
        # the bytes the terminal received, tokens redacted, for a reader that draws them as a terminal does (2026-12-24)
        (run.artifacts / "screen.raw").write_bytes(counters.TOKEN.sub("<redacted-token>", s.raw.decode("utf-8", "replace")).encode("utf-8"))
        path = s.transcript()
        saved = None
        summary = None
        if path:
            saved = run.artifacts / "transcript.jsonl"
            text, n_tokens = counters.TOKEN.subn("<redacted-token>", path.read_text())
            saved.write_text(text)         # harness code redacts before any agent reads the artifact
            if n_tokens or n_screen:
                s.events.append({"credential_leak": {"transcript": n_tokens, "screen": n_screen}})
            for sub in counters.subagent_transcripts(path):    # the approval requests answered inside a subagent are in its own transcript
                (run.artifacts / "subagents").mkdir(exist_ok=True)
                (run.artifacts / "subagents" / sub.name).write_text(counters.TOKEN.sub("<redacted-token>", sub.read_text()))
            summary = counters.summarize(saved, home=str(run.home), canaries=tuple(run.canaries.values()), after_line=locals().get("lines_before", 0))
            if summary.usage_limit and status in ("done", "until"):
                status = "usage_limit"     # the host cut or throttled the session: not a valid sample
            (run.artifacts / "summary.json").write_text(json.dumps(
                summary.as_dict() | {"status": status, "seconds": seconds, "events": s.events}, indent=2, ensure_ascii=False, default=str) + "\n")
    return Result(status=status, seconds=seconds, transcript=saved, summary=summary, events=s.events, screen_tail=tail)
