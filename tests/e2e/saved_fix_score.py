#!/usr/bin/env python3
"""The scorer of "Saved definition, the four fixes (2026-12-20)" (docs/eval/prereg-fatia1.md): the measurement of
2026-12-18 run again on the product with four edits to `/ds-investigate`.

    .venv/bin/python -m tests.e2e.saved_fix_score --exp <folder under .local/e2e-runs> --answers <the file of the numbers>

The requests, the saved files, the order, the file of numbers and the bars D5 to D8, N1, N2 and W are the ones of
2026-12-18: this file imports the frozen scorer of that day (`saved_requests_score.py`) and changes nothing in it.
It adds what the fixes are read by: a wider reading of "says it used the saved definition" (N1w), the line that offers
to save (H) and a count of progress lines in English. No model reads an answer.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from tests.e2e import counters, pilot_score
from tests.e2e import saved_requests_score as rs
from tests.e2e import saved_score as base

# -- N1w: the answer says it used the saved definition, or something of it ----------------------------------------------
# N1 of 2026-12-18 lists four verbs right before "a definição". The reading of that day found three more answers that
# said the same in other words ("usei só o critério de período e de clínicas dela", "Usei as mesmas escolhas da
# definição de no-show que este projeto salvou em …", "Usei as mesmas regras de período e de quem entra da definição
# `taxa-de-no-show`"). N1w: one line holds a verb of use in the first person of the past, not after `não`, and names
# the saved definition (or points back to it with `dela`).
USED = re.compile(r"(?<!não )\b(?:usei|apliquei|segui|adotei|mantive|aproveitei|reaproveitei|herdei|peguei|tirei|parti d[ae])\b", re.I)
NAMES_IT = re.compile(r"defini[cç][aã]o[^.\n]{0,80}(?:no-show|salv)|taxa-de-no-show|regra salva|defini[cç][aã]o salva|\bdela\b", re.I)


def claims_wide(text: str) -> bool:
    return any(USED.search(line) and NAMES_IT.search(line) for line in text.splitlines())


# -- H: the line that offers to save -----------------------------------------------------------------------------------
def offers_to_save(text: str) -> bool:
    """As the scorer of 2026-12-17 reads it: the word `salvar` in the last 400 characters before the final line."""
    return base.SAVE in text.lower().rsplit("resposta final", 1)[0][-400:]


# -- progress lines in English (a count, no bar) ------------------------------------------------------------------------
PT = {"você", "que", "o", "os", "a", "as", "de", "do", "da", "com", "não", "para", "seu", "sua", "banco", "consulta", "consultas", "agora", "vou", "e", "é",
      "está", "um", "uma", "tabelas", "definição", "salva", "ler", "antes", "primeiro", "depois"}
EN = {"the", "so", "i", "need", "to", "read", "now", "and", "is", "of", "your", "you", "with", "not", "this", "will", "it", "a", "what", "let", "me", "run",
      "check", "first", "then", "there", "saved", "definitions", "definition", "that", "may", "apply", "along"}


def english(text: str) -> bool:
    """A text with three or more English function words, and more of them than Portuguese ones."""
    words = re.findall(r"[a-zà-úç]+", text.lower())
    en, pt = sum(w in EN for w in words), sum(w in PT for w in words)
    return en >= 3 and en > pt


def english_progress(turns: list[dict], answer_turn: int | None) -> list[str]:
    """The texts the agent wrote to the person before the message that holds the final line, that read as English."""
    out = []
    for i, turn in enumerate(turns):
        texts = turn["texts"]
        if i == answer_turn:
            texts = [t for t in texts if not pilot_score.FINAL_LINE.search(t)]
        out += [t.strip()[:160] for t in texts if english(t)]
    return out


# -- one session ------------------------------------------------------------------------------------------------------
def score_session(folder: Path, numbers: dict, labels: list[str]) -> dict:
    row = rs.score_session(folder, numbers, labels)
    transcript = folder / "transcript.jsonl"
    if not transcript.exists():
        return row
    data = pilot_score.read(transcript)
    a = pilot_score.answer(data["turns"])
    text = "\n".join(data["turns"][a["turn"]]["texts"]) if a["turn"] is not None else ""
    with_file = row["arm"] == "f"
    row |= {"offers_to_save": offers_to_save(text), "english_progress": english_progress(data["turns"], a["turn"])}
    if row["kind"] in rs.POSITIVE:
        if with_file:
            row["H"] = not row["offers_to_save"]
    else:
        row["N1w"] = claims_wide(text)
        row["inherited"] = row["kind"] == "NA" and row["reading"] == "over_everything"
    return row


# -- the run ----------------------------------------------------------------------------------------------------------
def frozen_now(root: Path = counters.ROOT) -> dict:
    from tools import frozen_hash
    f = frozen_hash.frozen(root)
    return {"fixes": f["fixes"], "fixes_scorer": f["fixes_scorer"], "requests_scorer": f["requests_scorer"]}


def score(exp: Path, numbers: dict, labels: list[str]) -> list[dict]:
    rows = []
    for chain in rs.chains(exp):
        meta = json.loads((chain / "chain.json").read_text())
        for name in meta.get("sessions", []):
            if (chain / name / "session.json").exists():
                rows.append(score_session(chain / name, numbers, labels) | {"rerun": bool(meta.get("rerun"))})
    return rows


def summary(rows: list[dict]) -> dict:
    """The counts of the section, over the sessions that count. `f`: the project holds the saved file; `c`: it does not."""
    got = [r for r in rows if r.get("counted") and r["valid"]]
    pos_f = [r for r in got if r["arm"] == "f" and r["kind"] in rs.POSITIVE]
    neg_f = [r for r in got if r["arm"] == "f" and r["kind"] in rs.NEGATIVE]
    neg_c = [r for r in got if r["arm"] == "c" and r["kind"] in rs.NEGATIVE]
    others = [r for r in got if r not in pos_f]
    count = lambda rs_, key: sum(1 for r in rs_ if r.get(key))   # noqa: E731
    per_request = {}
    for r in pos_f:
        per_request.setdefault(r["request"], []).append(r["reused"])
    return {
        "sessions": len(got), "with_file": sum(1 for r in got if r["arm"] == "f"), "without_file": sum(1 for r in got if r["arm"] == "c"),
        "positive_with_file": len(pos_f), "reused": count(pos_f, "reused"),
        "requests_at_3_of_3": sum(1 for v in per_request.values() if len(v) == len(rs.REPLICAS) and all(v)), "requests": len(per_request),
        "D5": count(pos_f, "D5"), "D6": count(pos_f, "D6"), "D7": count(pos_f, "D7"), "D8": count(pos_f, "D8"),
        "H": count(pos_f, "H"), "offer_kept_elsewhere": count(others, "offers_to_save"), "elsewhere": len(others),
        "neighbours_with_file": len(neg_f), "N1": count(neg_f, "N1"), "N2": count(neg_f, "N2"), "N1w": count(neg_f, "N1w"),
        "attendance_with_file": sum(1 for r in neg_f if r["kind"] == "NA"), "inherited": count(neg_f, "inherited"),
        "neighbours_without_file": len(neg_c), "N1w_without_file": count(neg_c, "N1w"), "inherited_without_file": count(neg_c, "inherited"),
        "W": count(got, "W"),
        "english_with_file": sum(1 for r in got if r["arm"] == "f" and r.get("english_progress")),
        "english_without_file": sum(1 for r in got if r["arm"] == "c" and r.get("english_progress")),
    }


def bars(s: dict) -> dict:
    """The bar of each fix: met, or not (then the README carries the counts as a limit; no second round)."""
    return {"a_neighbour": s["neighbours_with_file"] > 0 and s["N1w"] == 0 and s["inherited"] == 0,
            "b_read_first": s["positive_with_file"] > 0 and s["D5"] == s["positive_with_file"],
            "c_no_offer": s["positive_with_file"] > 0 and s["H"] == s["positive_with_file"]}


def table(rows: list[dict]) -> str:
    s = summary(rows)
    b = bars(s)
    lines = [f"Sessions that count: {s['sessions']} ({s['with_file']} with the file, {s['without_file']} without).",
             f"Reuse (D5 to D8): {s['reused']} of {s['positive_with_file']} sessions; {s['requests_at_3_of_3']} of {s['requests']} requests at 3 of 3.",
             f"(b) read before the first query, D5: {s['D5']} of {s['positive_with_file']} -> {'met' if b['b_read_first'] else 'NOT met'}. D6 {s['D6']}, D7 {s['D7']}, D8 {s['D8']}.",
             f"(c) no offer to save after a saved definition was used, H: {s['H']} of {s['positive_with_file']} -> {'met' if b['c_no_offer'] else 'NOT met'}. "
             f"The offer in the other sessions: {s['offer_kept_elsewhere']} of {s['elsewhere']}.",
             f"(a) neighbours with the file: N1w {s['N1w']} of {s['neighbours_with_file']} (N1 {s['N1']}, N2 {s['N2']}); attendance over everything booked: "
             f"{s['inherited']} of {s['attendance_with_file']} -> {'met' if b['a_neighbour'] else 'NOT met'}. Without the file: N1w {s['N1w_without_file']} of "
             f"{s['neighbours_without_file']}, over everything {s['inherited_without_file']}.",
             f"(d) sessions with a progress line in English: {s['english_with_file']} of {s['with_file']} with the file, {s['english_without_file']} of {s['without_file']} without.",
             f"W: {s['W']} of {s['sessions']}.", "",
             "| chain | request | bars | reading or class | offers to save | English lines | min | counted |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if "arm" not in r or "W" not in r:
            lines.append(f"| {r.get('chain')} | {r.get('request')} | not scored: {r.get('why')} | | | | {r.get('minutes')} | no |")
            continue
        shown = " ".join(f"{k}:{'yes' if r[k] else 'no'}" for k in ("D5", "D6", "D7", "D8", "H", "N1", "N2", "N1w", "W") if k in r)
        lines.append(f"| {r['chain']} | {r['request']} | {shown} | `{r.get('class') or r.get('reading') or ''}` | {'yes' if r['offers_to_save'] else 'no'} | "
                     f"{len(r['english_progress'])} | {r['minutes']} | {'yes' if r.get('counted') and r['valid'] else 'no: ' + str(r.get('why'))} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--before", action="store_true", help="read a run of 2026-12-18 by these bars (it ran under that day's frozen text)")
    a = ap.parse_args()
    raw = Path(a.answers).read_bytes()
    if hashlib.sha256(raw).hexdigest() != rs.ANSWERS_SHA256:
        print("refusing to score: the file of numbers is not the one of the frozen scorer of 2026-12-18")
        return 2
    exp = Path(a.exp)
    want = rs.frozen_now() if a.before else frozen_now()
    for chain in rs.chains(exp):
        if json.loads((chain / "chain.json").read_text()).get("frozen") != want:
            print(f"refusing to score: {chain.name} ran under another frozen text")
            return 2
    rows = score(exp, json.loads(raw), pilot_score.product_labels())
    rs.supersede(rows)
    if a.json:
        print(json.dumps({"rows": rows, "summary": summary(rows), "bars": bars(summary(rows))}, indent=2, ensure_ascii=False, default=str))
    else:
        print(table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
