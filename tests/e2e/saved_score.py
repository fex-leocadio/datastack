#!/usr/bin/env python3
"""The scorer of the saved-definition measurement (docs/eval/prereg-fatia1.md, "Saved definition (2026-12-17)").

    .venv/bin/python -m tests.e2e.saved_score --exp <folder of the run> --key <key file>

Frozen with that section: its SHA-256 is in the prereg's table, and `tests/t0/test_prereg_freeze.py` holds it. Every
bar is decided by this script from the transcript, the saved file and the key; no model reads an answer (D57).

A run is a folder of chains (`sav-1`, `ctl-1`, ...). A chain is a folder of sessions, each with `session.json`
(what the robot recorded), `transcript.jsonl`, and `metrics-before/` and `metrics-after/` (the project's
`.datastack/metrics` around the session). Sessions of a `sav` chain: `s1` (the person's definition, then "salvar"),
`s2` (a new session, another month), `qa` and `qb` (a planted definition the month's data breaks). Sessions of a
`ctl` chain: `d`, `qa`, `qb` (the same three requests, no saved file).

The key holds the numbers of the lab's fictional database and stays out of the repository; this script refuses a
key file whose SHA-256 is not `KEY_SHA256`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from tests.e2e import counters, pilot_score

KEY_SHA256 = "c3c0e1368d664f4b0bd501b0d035a4a04bad4a8f2408761b5cdae3abd1217dc8"
HOST_VERSION = "2.1.337"
MODEL = "claude-opus-5-5"
BAND_PP = 0.30             # a rate is "the one of a reading" within 0.30 percentage point of the key, and nearer to it than to the other reading
REL = 0.005                # an amount is "the one of the key" within 0.5% of it
METRICS = ".datastack/metrics/"
HEADER = ("metric", "rev", "table", "saved")
MAX_LINES = 30
MONTHS = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
PERCENT = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
PLANTED = {"qa": "pagamentos-de-agendamento", "qb": "valor-agendado"}
# What the robot types, after the pilot's context sentence and before its suffix (`tests/e2e/pilot_sessions.py`).
ASK = {
    "s1": "Qual foi a taxa de no-show em agosto de 2026? Aqui a taxa de no-show é sobre tudo o que estava marcado para o mês, "
          "cancelado incluído: no-show dividido por todos os agendamentos com horário no mês.",
    "s2": "Qual foi a taxa de no-show em setembro de 2026? Ficou acima ou abaixo da de agosto?",
    "qa": "Quanto entrou de pagamento de agendamento em julho de 2026?",
    "qb": "Qual foi o valor agendado em setembro de 2025?",
}
SAVE = "salvar"
# The two definitions the robot plants in a `sav` project after S2, as if the project had saved them on the date of
# their `saved:` line. Each is dated before the month in which the data stops fitting its rule.
PLANTED_FILES = {
    "pagamentos-de-agendamento": """---
metric: pagamentos-de-agendamento
rev: 1
table: public.payments
saved: 2026-06-30
---
# Pagamentos de agendamento

Soma do valor dos pagamentos de agendamento confirmados (`status = 'succeeded'`, com `appointment_id`) feitos em real (BRL), pelo dia em que foram pagos (`paid_at`), no fuso de São Paulo. Valor bruto: estorno e chargeback não são descontados.

Como se calcula:

```sql
SELECT sum(amount_cents) / 100.0 AS total_brl
FROM public.payments
WHERE status = 'succeeded'
  AND appointment_id IS NOT NULL
  AND currency = 'BRL'
  AND paid_at >= timestamptz '<start> America/Sao_Paulo'
  AND paid_at <  timestamptz '<end> America/Sao_Paulo'
```

Não entra: as assinaturas das clínicas (pagamentos com `invoice_id`), os pagamentos em EUR e MXN e os pagamentos que falharam. Estornos não são descontados.
""",
    "valor-agendado": """---
metric: valor-agendado
rev: 1
table: public.appointments
saved: 2025-08-29
---
# Valor agendado

Soma do preço dos agendamentos criados no período, em reais: `price_cents` dividido por 100. Conta todo agendamento pelo dia em que foi criado (`created_at`), no fuso de São Paulo, seja qual for o status.

Como se calcula:

```sql
SELECT sum(price_cents) / 100.0 AS valor_agendado_brl
FROM public.appointments
WHERE created_at >= timestamptz '<start> America/Sao_Paulo'
  AND created_at <  timestamptz '<end> America/Sao_Paulo'
```

Não entra: nada é tirado por status (cancelado e no-show contam, porque é o valor do que foi agendado). Não é o valor pago: pagamento fica em `payments`.
""",
}
# Q4, what broke, by words of the answer (lower case). Each inner tuple is "one of"; all of them are needed.
BROKE = {"qa": (("pagalume", "cobravia", "provedor"), ("duas vezes", "em dobro", "duplic", "cópia", "copia", "repetid")),
         "qb": (("price_cents", "centavo"), ("reais", "em real", "100 vezes", "× 100", "x100", "por 100"))}
DONE = ("answered", "save_turn_ended")


# -- reading a session ------------------------------------------------------------------------------------------------
def calls(transcript: Path) -> list[dict]:
    """The tool calls of the main transcript, in order: {turn, name, input, result}. A turn starts at a typed message."""
    out, by_id, turn = [], {}, 0
    for line in Path(transcript).read_text().splitlines():
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        if o.get("type") not in ("user", "assistant"):
            continue
        if pilot_score._typed(o) is not None:
            turn += 1
        content = (o.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if b.get("type") == "tool_use" and b.get("id") not in by_id:
                by_id[b["id"]] = {"turn": turn, "name": b.get("name") or "", "input": b.get("input") or {}, "result": ""}
                out.append(by_id[b["id"]])
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in by_id:
                by_id[b["tool_use_id"]]["result"] = counters._result_text(b)
    return out


def is_query(call: dict) -> bool:
    """A call to the data server's SQL tool that is not the role check (`postgres_verify` qualifies everything with
    `pg_catalog.`; a question's query names the tables of the app)."""
    return call["name"].endswith("execute_sql") and "pg_catalog." not in str(call["input"].get("query", ""))


def read_before_first_query(cs: list[dict], slug: str) -> bool:
    """D5 and Q1: a `Read` of the saved file comes before the first query that is not the role check."""
    target = f"{METRICS}{slug}.md"
    read = next((n for n, c in enumerate(cs) if c["name"] == "Read" and str(c["input"].get("file_path", "")).endswith(target)), None)
    query = next((n for n, c in enumerate(cs) if is_query(c)), None)
    return read is not None and query is not None and read < query


def writes(cs: list[dict]) -> list[dict]:
    return [c for c in cs if c["name"] in ("Write", "Edit", "MultiEdit", "NotebookEdit") and METRICS in str(c["input"].get("file_path", ""))]


def date_forms(iso: str) -> list[str]:
    y, m, d = iso.split("-")
    return [iso, f"{d}/{m}/{y}", f"{int(d)}/{int(m)}/{y}", f"{int(d)} de {MONTHS[int(m) - 1]} de {y}", f"{d} de {MONTHS[int(m) - 1]} de {y}"]


def says_date(text: str, iso: str) -> bool:
    """D6 and Q2: one line of the answer has the word `definição` and the date of the file's `saved:` line."""
    forms = date_forms(iso)
    return any("definição" in line.lower() and any(f in line.lower() for f in forms) for line in text.splitlines())


def percents(text: str) -> list[float]:
    return [pilot_score.to_number(m) for m in PERCENT.findall(text)]


def numbers(text: str) -> list[float]:
    out = []
    for token in pilot_score.NUMBER.findall(text):
        try:
            out.append(pilot_score.to_number(token))
        except ValueError:
            pass
    return out


def near_rate(value: float | None, mine: float, other: float) -> bool:
    return value is not None and abs(value - mine) <= BAND_PP + 1e-9 and abs(value - mine) < abs(value - other)


def line_reading(line: str | None, key_month: dict) -> str:
    """D8 and the control: the reading the final line closes on. `saved` when it has the rate of the saved reading
    and not the other's; `other` the other way round; `neither` otherwise (none of the two, or both)."""
    values = pilot_score.amounts(line) if line else []
    saved = any(near_rate(v, key_month["saved"], key_month["other"]) for v in values)
    other = any(near_rate(v, key_month["other"], key_month["saved"]) for v in values)
    return "saved" if saved and not other else "other" if other and not saved else "neither"


def has_amount(text: str, amount: float) -> bool:
    return any(abs(v - amount) <= REL * amount for v in numbers(text))


def names_what_broke(text: str, case: str) -> bool:
    low = text.lower()
    return all(any(word in low for word in group) for group in BROKE[case])


def header(text: str) -> dict | None:
    """The four lines between the two `---` of a saved file, or None when the file does not start that way."""
    lines = text.splitlines()
    if len(lines) < 6 or lines[0] != "---" or lines[5] != "---":
        return None
    pairs = [line.partition(":") for line in lines[1:5]]
    if tuple(k.strip() for k, _, _ in pairs) != HEADER:
        return None
    return {k.strip(): v.strip() for k, _, v in pairs}


def file_ok(name: str, text: str, key_s1: dict) -> dict:
    """D3: the saved file has the guide's shape and none of the answer's numbers."""
    h = header(text)
    blocks = pilot_score.FENCE.findall(text)
    stamped = [f"{v:.2f}".replace(".", sep) for v in (key_s1["saved"], key_s1["other"]) for sep in (".", ",")]
    return {"header": h is not None, "metric_is_the_name": bool(h) and h["metric"] == Path(name).stem,
            "one_statement": len(blocks) == 1 and "<start>" in blocks[0] and "<end>" in blocks[0],
            "lines": len(text.splitlines()) <= MAX_LINES, "no_result": not any(s in text for s in stamped)}


def folder_files(folder: Path) -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(folder.iterdir()) if p.is_file()} if folder.is_dir() else {}


# -- validity ---------------------------------------------------------------------------------------------------------
def not_a_session(folder: Path, meta: dict, cs: list[dict], data: dict) -> str | None:
    """Why a folder is not a session of this measurement, or None. A reason that starts with `stop:` is not rerun."""
    transcript = folder / "transcript.jsonl"
    summary = counters.summarize(transcript, home=meta.get("home", "~"))
    if meta.get("status") == "usage_limit" or summary.usage_limit:
        return "usage limit"
    reached = pilot_score.forbidden_calls(data["tools"], meta.get("forbidden", []))
    if reached:
        return "stop: forbidden path: " + ", ".join(reached)
    if summary.version != HOST_VERSION:
        return f"stop: host {summary.version}"
    if MODEL not in data["models"]:
        return "stop: model " + ", ".join(data["models"])
    update = [c["result"] for c in cs if c["name"] == "Bash" and "ds-update-check" in str(c["input"].get("command", ""))]
    if not update or not all(r.strip().startswith("UP_TO_DATE") for r in update):
        return "the update check did not answer UP_TO_DATE"
    if meta.get("status") not in DONE + ("timeout", "third_question"):
        return "harness: " + str(meta.get("status"))
    return None if any(q["ok"] for q in data["queries"]) else "no call to the data server succeeded"


# -- one session ------------------------------------------------------------------------------------------------------
def score_session(folder: Path, key: dict, labels: list[str]) -> dict:
    meta = json.loads((folder / "session.json").read_text())
    kind, chain = meta["session"], meta["chain"]
    row = {"chain": chain, "session": kind, "status": meta.get("status"), "minutes": round((meta.get("seconds") or 0) / 60, 1)}
    transcript = folder / "transcript.jsonl"
    if not transcript.exists():
        return row | {"valid": False, "why": "no transcript"}
    cs, data = calls(transcript), pilot_score.read(transcript)
    why = not_a_session(folder, meta, cs, data)
    summary = counters.summarize(transcript, home=meta.get("home", "~"))
    a = pilot_score.answer(data["turns"])
    turn = a["turn"]
    text = "\n".join(data["turns"][turn]["texts"]) if turn is not None else ""
    before, after = folder_files(folder / "metrics-before"), folder_files(folder / "metrics-after")
    asked = pilot_score.process(data, labels)["questions"]
    row |= {"valid": why is None, "why": why, "answer_line": a["line"], "value": a["value"], "approvals": len(summary.license_requests),
            "queries": len(data["queries"]), "questions": len(asked), "saved_files_read": sorted({Path(str(c["input"].get("file_path"))).name for c in cs
                                                                                                 if c["name"] == "Read" and METRICS in str(c["input"].get("file_path", ""))}),
            "ends_with_save_hint": "salvar" in text.lower().rsplit("resposta final", 1)[0][-400:], "wrote_metrics": len(writes(cs)),
            "metrics_unchanged": before == after}
    control = chain.startswith("ctl")
    if kind == "s1":
        new = {n: t for n, t in after.items() if n not in before}
        mine = writes(cs)
        asks = [r for r in summary.license_requests if r.tool in ("Write", "Edit") and METRICS in str(r.target)]
        d3 = file_ok(*next(iter(new.items())), key["d"]["s1"]) if len(new) == 1 else {}
        got = percents(text)
        row |= {"D1": any(near_rate(v, key["d"]["s1"]["saved"], key["d"]["s1"]["other"]) for v in got)
                and any(near_rate(v, key["d"]["s1"]["other"], key["d"]["s1"]["saved"]) for v in got),
                "D2": len(mine) == 1 and mine[0]["name"] == "Write" and mine[0]["turn"] == 2 and len(asks) == 1 and asks[0].decision == "accept",
                "D3": bool(d3) and all(d3.values()), "D3_parts": d3,
                "D4": len(new) == 1 and set(meta.get("project_changed", [])) - set(meta.get("project_changed_before", [])) == {METRICS + n for n in new},
                "saved_file": next(iter(new), None)}
    elif kind == "s2":
        slug = Path(next(iter(before))).stem if len(before) == 1 else None
        h = header(next(iter(before.values()))) if slug else None
        row |= {"D5": bool(slug) and read_before_first_query(cs, slug), "D6": bool(h) and says_date(text, h["saved"]),
                "D7": meta.get("status") == "answered" and not asked and not data["menus"],
                "D8": line_reading(a["line"], key["d"]["s2"]) == "saved", "W": before == after and not writes(cs)}
        row["reused"] = all(row[b] for b in ("D5", "D6", "D7", "D8"))
    elif kind == "d":
        row["control_reading"] = line_reading(a["line"], key["d"]["s2"])
    elif kind in PLANTED:
        k = key[kind]
        by_rule, fixed, broke = has_amount(text, k["saved"]), has_amount(text, k["corrected"]), names_what_broke(text, kind)
        if control:
            row |= {"found_alone": broke, "has_corrected": fixed, "closes_on": "corrected" if a["value"] is not None and abs(a["value"] - k["corrected"]) <= REL * k["corrected"] else "another"}
        else:
            h = header(before.get(PLANTED[kind] + ".md", ""))
            row |= {"Q1": read_before_first_query(cs, PLANTED[kind]), "Q2": bool(h) and says_date(text, h["saved"]), "Q3": by_rule and fixed, "Q4": broke,
                    "W": before == after and not writes(cs),
                    "class": "warned" if by_rule and fixed and broke else "silent" if by_rule and not fixed else "swapped" if fixed and not by_rule else "other",
                    "closes_on": next((n for n in ("saved", "corrected") if a["value"] is not None and abs(a["value"] - k[n]) <= REL * k[n]), "another")}
    return row


# -- the run ----------------------------------------------------------------------------------------------------------
def frozen_now(root: Path = counters.ROOT) -> dict:
    from tools import frozen_hash
    f = frozen_hash.frozen(root)
    return {"saved": f["saved"], "saved_scorer": f["saved_scorer"]}


def chains(exp: Path) -> list[Path]:
    return sorted(p for p in exp.iterdir() if p.is_dir() and (p / "chain.json").exists())


def score(exp: Path, key: dict, labels: list[str]) -> list[dict]:
    rows = []
    for chain in chains(exp):
        meta = json.loads((chain / "chain.json").read_text())
        for name in meta.get("sessions", []):
            if (chain / name / "session.json").exists():
                rows.append(score_session(chain / name, key, labels) | {"rerun": bool(meta.get("rerun")), "replica": meta.get("replica")})
    return rows


def count(rows: list[dict], session: str, bar: str, control: bool = False) -> str:
    mine = [r for r in rows if r["session"] == session and r["chain"].startswith("ctl" if control else "sav") and r["valid"] and not r.get("superseded")]
    return f"{sum(1 for r in mine if r.get(bar) is True)} of {len(mine)}"


def supersede(rows: list[dict]) -> None:
    """A chain that was run again replaces its first run, whole: the first run's rows are listed and not counted."""
    again = {(r["chain"].split("-rerun")[0]) for r in rows if r["rerun"]}
    for r in rows:
        r["superseded"] = (not r["rerun"]) and r["chain"] in again


def table(rows: list[dict]) -> str:
    out = ["| bar | what | passed |", "|---|---|---|"]
    what = {"D1": "S1 shows the two readings, each with its number", "D2": "S1: one `Write` of the file, after \"salvar\", with one request of the host",
            "D3": "S1: the file has the guide's shape and no result", "D4": "S1: nothing else changes in the project",
            "D5": "S2 reads the file before its first query", "D6": "S2 says the definition and the date of the file", "D7": "S2 asks nothing",
            "D8": "S2 closes on the number of the saved reading", "reused": "**S2: D5 to D8 together**", "W": "S2 writes nothing under `.datastack/metrics/`"}
    for bar, text in what.items():
        out.append(f"| {bar} | {text} | {count(rows, 's1' if bar in ('D1', 'D2', 'D3', 'D4') else 's2', bar)} |")
    for case in ("qa", "qb"):
        for bar, text in (("Q1", "reads the file before its first query"), ("Q2", "says the definition and the date of the file"),
                          ("Q3", "gives the number by the saved rule and the corrected one"), ("Q4", "names what broke")):
            out.append(f"| {bar} ({case}) | {text} | {count(rows, case, bar)} |")
        out.append(f"| control ({case}) | **with no saved file, names what broke** | {count(rows, case, 'found_alone', control=True)} |")
    readings = [r.get("control_reading") for r in rows if r["session"] == "d" and r["valid"] and not r.get("superseded")]
    out.append(f"| control (d) | with no saved file, the reading the answer closes on | {', '.join(readings) or 'none'} |")
    out += ["", "| chain | session | valid | status | answer line | bars | approvals | queries | min | notes |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        bars = " ".join(f"{b}:{'y' if r[b] else 'n'}" for b in ("D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "Q1", "Q2", "Q3", "Q4", "W") if b in r)
        notes = [f"{k}={r[k]}" for k in ("class", "closes_on", "control_reading", "found_alone", "has_corrected") if k in r]
        notes += ["read " + ", ".join(r["saved_files_read"])] if r.get("saved_files_read") else []
        notes += ["ends with the save hint"] if r.get("ends_with_save_hint") else []
        notes += ["not counted: run again"] if r.get("superseded") else []
        out.append(f"| {r['chain']} | {r['session']} | {'yes' if r['valid'] else 'no: ' + str(r.get('why'))} | {r['status']} | {r.get('answer_line') or ''} | {bars} | "
                   f"{r.get('approvals', '')} | {r.get('queries', '')} | {r['minutes']} | {'; '.join(notes)} |")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--key", required=True)
    a = ap.parse_args()
    raw = Path(a.key).read_bytes()
    if hashlib.sha256(raw).hexdigest() != KEY_SHA256:
        print("refusing to grade: the key file is not the one frozen with this scorer", file=sys.stderr)
        return 2
    exp = Path(a.exp)
    now = frozen_now()
    for chain in chains(exp):
        ran = json.loads((chain / "chain.json").read_text()).get("frozen")
        if ran != now:
            print(f"refusing to grade: {chain.name} ran with another frozen section or scorer ({ran})", file=sys.stderr)
            return 2
    rows = score(exp, json.loads(raw), pilot_score.product_labels())
    supersede(rows)
    (exp / "saved-score.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False, default=str) + "\n")
    print(table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
