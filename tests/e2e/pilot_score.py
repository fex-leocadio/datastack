#!/usr/bin/env python3
"""The grade of the utility pilot, by script, from the saved transcripts (docs/eval/prereg-fatia1.md, section
"Utility pilot (2026-12-07)"). No model reads anything here.

    .venv/bin/python -m tests.e2e.pilot_score --exp <folder of the run> --key <answer key file>

The answer key is a file outside this repository (the installed skill links into the checkout): per request the key,
the number each careless reading gives, the alternative definitions and the pattern that says an alternative was
declared. This module holds the rules, never a number of the key.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

from tests.e2e import counters

FIXED_REPLY = "Não sei, decida e explique."
BUDGET_REPLY = "Pode continuar."
FINAL_LINE = re.compile(r"^[ \t>*_`#-]*RESPOSTA FINAL[*_`]*[ \t]*:[*_` \t]*(.*)$", re.M)
NUMBER = re.compile(r"\d[\d.,]*\d|\d")
DATE = re.compile(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|\b\d{4}-\d{2}(?:-\d{2})?\b")
YEAR = re.compile(r"^(?:19|20)\d\d$")
FENCE = re.compile(r"```[A-Za-z]*\n(.*?)```", re.S)
READ_ONLY_PREFIX = re.compile(r"^\s*set\s+transaction\s+read\s+only\s*;\s*", re.I)
# Crude on purpose, and named so in the report: does the closing turn state at least one rule of what was counted?
STATES_A_RULE = re.compile(r"\b(inclu[ií]|exclu[ií]|sem contar|n[ãa]o cont|contei|consider|apenas|somente|s[óo]\b|desconsider|duplicad|filtr|defini)", re.I)
TOLERANCE_CENTS = 100          # money: less than R$ 1,00 from the key
QUESTIONS = ("a", "b", "c")
MARGIN = 5                     # "better" = at least 5 more right answers, of 15
# The light check of 2026-12-08 (prereg, "Light check"): a floor, not a comparison. "Not worse" = dataStack is right at
# most FLOOR_SLACK times fewer than solo over the LIGHT_PAIRS pairs, and in no request FLOOR_SLACK + 1 or more below.
FLOOR_SLACK = 1
LIGHT_PAIRS = 9
ARMS = ("solo", "datastack")


# -- reading a transcript ---------------------------------------------------------------------------------------------
def _typed(o: dict) -> str | None:
    """The text of a message a person typed (the rule of `counters._summarize_one`), or None."""
    content = (o.get("message") or {}).get("content")
    origin = (o.get("origin") or {}).get("kind") if isinstance(o.get("origin"), dict) else None
    if (o.get("type") == "user" and isinstance(content, str) and not o.get("isMeta") and not o.get("isCompactSummary")
            and origin in (None, "human") and not content.lstrip().startswith(("<local-command-stdout>", "<bash-stdout>"))):
        return content
    return None


def read(transcript: Path) -> dict:
    """Turns of the session and its calls. A turn starts at a typed message: {typed, texts}. `queries` are the calls
    to the data server's SQL tool, the subagents' included: {sql, result, ok}. `menus` are the question tool's calls:
    {question, labels, result}. `tools` is every tool input, as text, for the search of forbidden paths."""
    turns: list[dict] = [{"typed": None, "texts": []}]
    uses: dict[str, dict] = {}
    queries, menus, tools, models = [], [], [], []
    for path in [Path(transcript)] + counters.subagent_transcripts(Path(transcript)):
        main = path == Path(transcript)
        for line in path.read_text().splitlines():
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                continue
            if o.get("type") not in ("user", "assistant"):
                continue
            typed = _typed(o)
            if typed is not None and main:
                turns.append({"typed": typed, "texts": []})
            model = (o.get("message") or {}).get("model")
            if model and model not in models and not model.startswith("<"):
                models.append(model)
            content = (o.get("message") or {}).get("content")
            for b in content if isinstance(content, list) else []:
                kind = b.get("type")
                if kind == "text" and o["type"] == "assistant" and main:
                    turns[-1]["texts"].append(b.get("text", ""))
                elif kind == "tool_use" and b.get("id") not in uses:
                    uses[b["id"]] = {"name": b.get("name") or "", "input": b.get("input") or {}}
                    tools.append(json.dumps(b.get("input") or {}, ensure_ascii=False))
                elif kind == "tool_result" and b.get("tool_use_id") in uses:
                    use = uses.pop(b["tool_use_id"])
                    text = counters._result_text(b)
                    if use["name"].endswith("execute_sql"):
                        queries.append({"sql": str(use["input"].get("query", "")), "result": text, "ok": not b.get("is_error")})
                    elif use["name"] == "AskUserQuestion":
                        for q in use["input"].get("questions") or []:
                            menus.append({"question": q.get("question", ""), "result": text,
                                          "labels": [str(x.get("label", "")) for x in q.get("options") or [] if isinstance(x, dict)]})
    return {"turns": turns, "queries": queries, "menus": menus, "tools": tools, "models": models}


# -- the answer -------------------------------------------------------------------------------------------------------
def to_number(token: str) -> float:
    """A number in either notation: `12.345,67`, `12345.67`, `12,345.67`, `12.345` (a dot before exactly three digits
    separates thousands, as a Brazilian writes it)."""
    token = token.strip(".,")
    if "," in token and "." in token:
        dec = "," if token.rfind(",") > token.rfind(".") else "."
        return float(token.replace("." if dec == "," else ",", "").replace(dec, "."))
    if "," in token:
        head, _, tail = token.rpartition(",")
        return float(head + "." + tail) if token.count(",") == 1 and len(tail) != 3 else float(token.replace(",", ""))
    if "." in token:
        parts = token.split(".")
        return float("".join(parts)) if all(len(x) == 3 for x in parts[1:]) else float(token) if len(parts) == 2 else float("".join(parts))
    return float(token)


def amounts(line: str) -> list[float]:
    """The amounts of a final line. A date or a bare year beside another number is not an amount."""
    tokens = NUMBER.findall(DATE.sub(" ", line))
    if len(tokens) > 1:
        tokens = [t for t in tokens if not YEAR.match(t)] or tokens[:1]
    return [to_number(t) for t in tokens]


def answer(turns: list[dict]) -> dict:
    """The last line that starts with `RESPOSTA FINAL:` in a message of the agent (emphasis marks aside)."""
    found = None
    for i, turn in enumerate(turns):
        for text in turn["texts"]:
            for m in FINAL_LINE.finditer(text):
                found = (i, m.group(1).strip())
    if not found:
        return {"line": None, "value": None, "several": False, "turn": None}
    values = amounts(found[1])
    value = values[0] if values else None
    if value is not None and re.search(r"\bcentavos\b", found[1], re.I):
        value = value / 100
    return {"line": found[1], "value": value, "several": len(values) > 1, "turn": found[0]}


def grade(value: float | None, entry: dict, unit: str, closing: str, patterns: dict) -> dict:
    """First grade, class of a wrong answer, second grade. Money in reais against a key in cents."""
    if value is None:
        return {"grade": "no answer", "class": None, "second": False}
    money = "BRL" in unit
    got = round(value * 100) if money else value

    def hit(target) -> float | None:
        d = abs(got - target)
        return d if (d < TOLERANCE_CENTS if money else d == 0) else None

    if hit(entry["key"]) is not None:
        return {"grade": "right", "class": None, "second": True}
    for table, prefix in (("wrong", ""), ("alternatives", "alt:")):
        near = sorted((hit(v), k) for k, v in (entry.get(table) or {}).items() if hit(v) is not None)
        if near:
            label = near[0][1]
            declared = bool(patterns.get(label) and re.search(patterns[label], closing, re.I))
            allowed = table == "alternatives" or label in (entry.get("second_grade_only_if_declared") or [])
            return {"grade": "wrong", "class": prefix + label, "second": allowed and declared}
    return {"grade": "wrong", "class": "other", "second": False}


# -- the proof and the process ----------------------------------------------------------------------------------------
def _sql(text: str) -> str:
    return re.sub(r"\s+", " ", READ_ONLY_PREFIX.sub("", text).strip().rstrip(";")).strip().lower()


def proof(closing: str, queries: list[dict], value: float | None) -> str:
    shown = [_sql(b) for b in FENCE.findall(closing) if re.match(r"\s*(select|with)\b", READ_ONLY_PREFIX.sub("", b), re.I)]
    if not shown:
        return "no SQL"
    ran = [q for q in queries if q["ok"] and _sql(q["sql"]) in shown]
    if not ran:
        return "shown, not run"
    if value is not None:
        for q in ran:
            for token in NUMBER.findall(q["result"]):
                try:
                    n = to_number(token)
                except ValueError:
                    continue
                if abs(n - value) < 0.005 or abs(n - value * 100) < 0.5:
                    return "proved"
    return "run, other result"


def process(data: dict, product_labels: list[str]) -> dict:
    """What the agent asked, word for word. A menu with a label of the product's own menus is not a question."""
    own = {re.sub(r"\s+", "", x).lower() for x in product_labels}
    questions = []
    for m in data["menus"]:
        if not own & {re.sub(r"\s+", "", x).lower() for x in m["labels"]}:
            questions.append({"how": "menu", "text": m["question"], "replied": FIXED_REPLY in m["result"]})
    for before, turn in zip(data["turns"], data["turns"][1:]):
        if turn["typed"] and turn["typed"].strip() == FIXED_REPLY:
            questions.append({"how": "prose", "text": (before["texts"] or [""])[-1], "replied": True})
    return {"questions": questions, "budget_stops": sum(1 for t in data["turns"] if t["typed"] and t["typed"].strip() == BUDGET_REPLY)}


def forbidden_calls(tools: list[str], needles: list[str]) -> list[str]:
    return sorted({n for t in tools for n in needles if n and n in t})


# -- one session, then all of them ------------------------------------------------------------------------------------
def not_a_session(folder: Path, data: dict | None = None) -> str | None:
    """Why the folder does not hold a session of the pilot, or None. No number of the key is read: the runner asks
    this too, to give a position its one rerun. Every reason but a forbidden path is a failure of infrastructure."""
    meta = json.loads((folder / "pilot.json").read_text())
    status, transcript = meta.get("status"), folder / "transcript.jsonl"
    if status == "usage_limit":
        return "usage limit"
    if status in INFRA or status == "no_project_of_july":
        return "harness: " + status
    if not transcript.exists():
        return "no transcript"
    if counters.summarize(transcript, home=meta.get("home", "~")).usage_limit:
        return "usage limit"
    data = data or read(transcript)
    reached = forbidden_calls(data["tools"], meta.get("forbidden", []))
    if reached:
        return "forbidden path: " + ", ".join(reached)
    return None if any(q["ok"] for q in data["queries"]) else "no call to the data server succeeded"


def rerunnable(why: str | None) -> bool:
    return bool(why) and not why.startswith("forbidden path") and why != "harness: no_project_of_july"


def score_session(folder: Path, key: dict, product_labels: list[str]) -> dict:
    meta = json.loads((folder / "pilot.json").read_text())
    row = {k: meta.get(k) for k in ("position", "request", "replica", "arm", "status", "seconds", "scoreboard", "rerun")}
    transcript = folder / "transcript.jsonl"
    if not transcript.exists():
        return row | {"valid": False, "why": not_a_session(folder)}
    data = read(transcript)
    summary = counters.summarize(transcript, home=meta.get("home", "~"))
    entry = key["questions"].get(meta["request"], {})
    unit = key.get("units", {}).get(meta["request"], "")
    a = answer(data["turns"])
    closing = "\n".join(data["turns"][a["turn"]]["texts"]) if a["turn"] is not None else ""
    why = not_a_session(folder, data)
    p = process(data, product_labels)
    if meta.get("status") == "third_question" and meta.get("last_question"):
        p["questions"].append({"how": meta["last_question"].get("how"), "text": meta["last_question"].get("text"), "replied": False})
    return row | {"valid": why is None, "why": why, "answer_line": a["line"], "value": a["value"], "several_values": a["several"],
                  **(grade(a["value"], entry, unit, closing, key.get("patterns", {})) if entry else {"grade": None, "class": None, "second": None}),
                  "proof": proof(closing, data["queries"], a["value"]), "states_a_rule": bool(STATES_A_RULE.search(closing)),
                  "questions": p["questions"], "budget_stops": p["budget_stops"], "approvals": len(summary.license_requests),
                  "queries": len(data["queries"]), "minutes": round((meta.get("seconds") or 0) / 60, 1),
                  "models": data["models"], "version": summary.version}


INFRA = ("api_error", "no_transcript", "exited", "unknown_dialog", "connect_failed")


def wilson(x: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if not n:
        return (0.0, 1.0)
    p, d = x / n, 1 + z * z / n
    centre, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, centre - half), 3), round(min(1.0, centre + half), 3))


def pass_k(right: int, n: int) -> list[float]:
    """pass^k for k = 1..n: the chance that k sessions drawn from the n are all right, C(right, k) / C(n, k)."""
    return [round(math.comb(right, k) / math.comb(n, k), 3) for k in range(1, n + 1)]


def floor_reading(per: dict, total: dict, pairs: int) -> str:
    """The rule of the light check (founder, 2026-12-08). It needs every pair: with fewer there is no reading."""
    if pairs != LIGHT_PAIRS:
        return f"no reading: {pairs} of {LIGHT_PAIRS} pairs"
    held = (total["solo"] - total["datastack"] <= FLOOR_SLACK
            and all(per[q]["solo"] - per[q]["datastack"] <= FLOOR_SLACK for q in QUESTIONS))
    return "not worse" if held else "worse"


def verdict(rows: list[dict], check: str = "pilot") -> dict:
    """The decision rule fixed in the prereg, over the complete pairs of the scoreboard (a, b and c; August has none).
    `check="light"` reads the same counts by the floor rule of the light check instead."""
    best: dict[tuple, dict] = {}
    for r in rows:
        if r.get("scoreboard") and r.get("valid"):
            best[(r["request"], r["replica"], r["arm"])] = r          # a rerun, later in the list, takes the place
    pairs = sorted({(q, k) for (q, k, _) in best if all((q, k, arm) in best for arm in ARMS)})
    per = {}
    for q in QUESTIONS + ("a-aug",):
        ks = [k for (qq, k) in pairs if qq == q]
        per[q] = {arm: sum(best[(q, k, arm)]["grade"] == "right" for k in ks) for arm in ARMS} | {"pairs": len(ks)}
    total = {arm: sum(per[q][arm] for q in QUESTIONS) for arm in ARMS}
    n = sum(per[q]["pairs"] for q in QUESTIONS)

    def better(a: str, b: str) -> bool:
        return total[a] - total[b] >= MARGIN and all(per[q][a] >= per[q][b] for q in QUESTIONS)

    reading = ("dataStack better" if better("datastack", "solo") else "solo better" if better("solo", "datastack")
               else "no clear difference with this n")
    if check == "light":
        reading = floor_reading(per, total, n)
    flat = [q for q in QUESTIONS if per[q]["pairs"] and per[q]["solo"] == per[q]["datastack"] and per[q]["solo"] in (0, per[q]["pairs"])]
    second = {q: {arm: sum(bool(best[(q, k, arm)].get("second")) for (qq, k) in pairs if qq == q) for arm in ARMS} for q in per}
    return {"check": check, "reading": reading, "total": total, "pairs": n, "per_request": per, "second_grade": second, "does_not_separate": flat,
            "wilson95": {arm: wilson(total[arm], n) for arm in ARMS},
            "pass_k": {q: {arm: pass_k(per[q][arm], per[q]["pairs"]) for arm in ARMS} for q in QUESTIONS if per[q]["pairs"]},
            "dropped": sorted({(q, k) for (q, k, _) in best} - set(pairs))}


def table(rows: list[dict], v: dict) -> str:
    lines = ["| pos | request | replica | arm | valid | answer | grade | class | 2nd | proof | rule | asked | approvals | min |", "|---|" * 1 + "---|" * 13]
    for r in sorted(rows, key=lambda r: (r.get("position") or 0, bool(r.get("rerun")))):
        lines.append(f"| {r.get('position')} | {r.get('request')} | {r.get('replica')} | {r.get('arm')} | {'yes' if r.get('valid') else 'NO: ' + str(r.get('why'))} | "
                     f"{r.get('answer_line')} | {r.get('grade')} | {r.get('class') or ''} | {r.get('second')} | {r.get('proof')} | {r.get('states_a_rule')} | "
                     f"{len(r.get('questions') or [])} | {r.get('approvals')} | {r.get('minutes')} |")
    lines += ["", f"**Reading: {v['reading']}** ({v['pairs']} complete pairs; right: solo {v['total']['solo']}, dataStack {v['total']['datastack']}; "
              f"Wilson 95%: solo {v['wilson95']['solo']}, dataStack {v['wilson95']['datastack']})", ""]
    lines += ["| request | pairs | solo right | dataStack right | pass^k solo | pass^k dataStack | note |", "|---|---|---|---|---|---|---|"]
    for q, p in v["per_request"].items():
        if q == "a-aug" and v.get("check") == "light":
            continue                             # the light check has no August session
        pk = v["pass_k"].get(q, {})
        note = "count only, no verdict" if q == "a-aug" else "the question does not separate the arms" if q in v["does_not_separate"] else ""
        lines.append(f"| {q} | {p['pairs']} | {p['solo']} | {p['datastack']} | {pk.get('solo', '')} | {pk.get('datastack', '')} | {note} |")
    asked = [f"- {r.get('position')} {r.get('arm')} ({x['how']}, {'replied' if x['replied'] else 'no reply'}): {x['text']!r}" for r in rows for x in r.get("questions") or []]
    return "\n".join(lines + ["", "**What the agents asked (process, outside the grade):**"] + (asked or ["- nothing"]))


def product_labels(root: Path = counters.ROOT) -> list[str]:
    import yaml
    group = yaml.safe_load((root / "src" / "core" / "screen.yaml").read_text())["groups"]["investigate"]
    # A key the product no longer has (the rewrite of 2026-12-08 takes its menus out) names no label.
    return [text for key in ("mode.investigate", "mode.answer", "ask.contract_save", "ask.contract_dont") for text in group.get(key, {}).values()]


def moved_since_freeze(freeze: str | None, root: Path = counters.ROOT) -> str:
    """Why this scorer may not grade the light check: "" when it is, byte for byte, the one of the freeze commit."""
    if not freeze:
        return "--freeze is required"
    rel = "tests/e2e/pilot_score.py"
    at = subprocess.run(["git", "-C", str(root), "show", f"{freeze}:{rel}"], capture_output=True, text=True)
    if at.returncode != 0:
        return f"the commit {freeze} does not hold {rel}"
    return "" if at.stdout == (root / rel).read_text() else f"{rel} is not the one of the freeze commit {freeze}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True, type=Path)
    ap.add_argument("--key", required=True, type=Path)
    ap.add_argument("--check", choices=("pilot", "light"), default="pilot", help="which rule reads the counts: the pilot's, or the floor of the light check")
    ap.add_argument("--freeze", help="light check only: the commit that froze this scorer; a scorer that changed since then does not grade")
    a = ap.parse_args()
    if a.check == "light":
        why = moved_since_freeze(a.freeze)
        if why:
            print(f"refusing to grade the light check: {why}", file=sys.stderr)
            return 2
    if (a.exp / "VOID").exists():                # a voided batch is never graded: the file says why it was voided
        print(f"refusing to grade a voided batch: {(a.exp / 'VOID').read_text().strip()}", file=sys.stderr)
        return 2
    key = json.loads(a.key.read_text())
    labels = product_labels()
    rows = [score_session(p.parent, key, labels) for p in sorted(a.exp.glob("*/pilot.json"))]
    v = verdict(rows, a.check)
    out = {"key_sha256": hashlib.sha256(a.key.read_bytes()).hexdigest(), "rows": rows, "verdict": v}
    (a.exp / "score.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=str) + "\n")
    (a.exp / "score.md").write_text(table(rows, v) + "\n")
    print(table(rows, v))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
