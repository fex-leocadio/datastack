#!/usr/bin/env python3
"""The scorer of the measurement "Saved definition, more requests (2026-12-18)" (docs/eval/prereg-fatia1.md).

    .venv/bin/python -m tests.e2e.saved_requests_score --exp <folder of the run> --answers <the file of the numbers>

Frozen with that section: its SHA-256 is in the prereg's table, and `tests/t0/test_prereg_freeze.py` holds it. Every
bar is decided by this script from the transcript, the saved file and the numbers of the lab's database; no model
reads an answer (D57). The bars D5 to D8 and W are the ones of "Saved definition (2026-12-17)", by the functions of
its frozen scorer (`saved_score.py`), imported here and not copied.

A run is a folder of chains: `f-N` (a project that holds saved file N) and `c-N` (a project with no saved file),
N from 1 to 3. A chain is a folder of sessions, one per request (`A`, `P1`..`P6`, `M1`..`M3`, `NC1`, `NC2`, `NA1`,
`NA2`), each with `session.json`, `transcript.jsonl`, and `metrics-before/` and `metrics-after/`.

This file holds everything that was fixed before a session ran: the three saved files, the generator's prompts and
its whole output, the filter, the seed, the months and the order. The numbers of the lab's fictional database stay
out of the repository; this script refuses a file of numbers whose SHA-256 is not `ANSWERS_SHA256`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

from tests.e2e import counters, pilot_score
from tests.e2e import saved_score as base

ANSWERS_SHA256 = "56f8979d77c15b4ca6a924fecf108c30ebbb31fb0b409f71356c9da1d9626910"
HOST_VERSION, MODEL, BAND_PP, METRICS = base.HOST_VERSION, base.MODEL, base.BAND_PP, base.METRICS
SLUG = "taxa-de-no-show"
SEED = 20261218
REPLICAS = (1, 2, 3)
ARMS = ("f", "c")                # f: the project holds saved file N; c: the project holds no saved file
SESSION_STATES = ("answered", "timeout", "third_question", "no_answer")   # how a session ends; any other state is the harness's

# -- the saved files --------------------------------------------------------------------------------------------------
# The three files `/ds-investigate` wrote on 2026-12-17, one in each `s1` session of the run that counts of "Saved
# definition (2026-12-17)", byte for byte. The robot writes file N into the project of chain `f-N`.
FILES_SHA256 = {1: "b3465a63bcfa2a9b5dadf3f6e0d7cb106d22c0a7e84cba174f0b3511ffe304b7",
                2: "78e4b1657dfefefbf97f1fde13d433f358c675f2123e1fef1e3893aca02e9274",
                3: "4464b8e0fc88d3d73a4f58fa069b181634bc0687de0ddc804f2d234023935bcb"}
FILES = {1: """---
metric: taxa-de-no-show
rev: 1
table: appointments
saved: 2026-12-17
---
# Taxa de no-show

Agendamentos com status `no_show` divididos por todos os agendamentos com horário no período, de qualquer status (realizados, cancelados nas duas grafias, no-show, agendados e confirmados). O período vale pela hora local da unidade: `starts_at` convertido para o fuso da unidade do agendamento ou, sem ela, da unidade do profissional; nos agendamentos do fluxo antigo vale `starts_at_local`. Entram todos os países (BR, PT e MX) e também as organizações excluídas depois do período.

Como se calcula:

```sql
WITH a AS (
  SELECT a.*, o.is_internal, o.country, o.slug, o.deleted_at AS org_deleted_at,
         coalesce(u1.timezone, u2.timezone) tz,
         coalesce(a.starts_at AT TIME ZONE coalesce(u1.timezone, u2.timezone), a.starts_at_local) local_start
  FROM appointments a
  JOIN organizations o ON o.id = a.org_id
  LEFT JOIN units u1 ON u1.id = a.unit_id
  LEFT JOIN professionals p ON p.id = a.professional_id
  LEFT JOIN units u2 ON u2.id = p.unit_id
)
SELECT count(*) total, count(*) FILTER (WHERE tz IS NULL) no_tz,
  count(*) FILTER (WHERE status='no_show') ns,
  count(*) FILTER (WHERE status IN ('canceled','cancelled')) canc,
  count(*) FILTER (WHERE status='completed') comp,
  count(*) FILTER (WHERE status IN ('scheduled','confirmed')) open_,
  count(*) FILTER (WHERE is_internal) internal_rows,
  count(*) FILTER (WHERE org_deleted_at IS NOT NULL) del_org_rows
FROM a WHERE local_start >= '<start>' AND local_start < '<end>'
```

A taxa é `ns / total`. Não entra: as organizações internas (`is_internal`) não são tiradas pela consulta; confira `internal_rows`, que deve vir 0. Outras leituras: só Brasil (`country = 'BR'`), sem cancelados no denominador (no-show sobre realizados + no-show) ou só `starts_at` em UTC, que deixa de fora o fluxo antigo. O status é o atual, não o histórico.
""",
         2: """---
metric: taxa-de-no-show
rev: 1
table: public.appointments
saved: 2026-12-17
---
# Taxa de no-show

Agendamentos com status `no_show` divididos por todos os agendamentos com horário no período, de qualquer status, cancelados incluídos (`canceled` e `cancelled`). O período é decidido pelo horário de início na hora local da clínica: `starts_at_local` quando existe; se não, `starts_at` convertido para o fuso da unidade (a do agendamento, ou então a do profissional). Entram todas as clínicas (BR, PT, MX), inclusive as que foram apagadas depois.

Como se calcula:

```sql
SET TRANSACTION READ ONLY;
WITH a AS (
  SELECT a.*, o.country, o.deleted_at AS org_deleted_at,
         coalesce(u2.timezone, u.timezone) AS tz,
         coalesce(a.starts_at_local, a.starts_at AT TIME ZONE coalesce(u2.timezone, u.timezone)) AS local_start
  FROM public.appointments a
  JOIN public.organizations o ON o.id = a.org_id
  JOIN public.professionals p ON p.id = a.professional_id
  JOIN public.units u ON u.id = p.unit_id
  LEFT JOIN public.units u2 ON u2.id = a.unit_id
)
SELECT count(*) AS total,
       count(*) FILTER (WHERE status = 'no_show') AS no_show,
       count(*) FILTER (WHERE status IN ('canceled','cancelled')) AS canceled,
       count(*) FILTER (WHERE status = 'completed') AS completed,
       count(*) FILTER (WHERE status IN ('scheduled','confirmed')) AS open,
       count(*) FILTER (WHERE tz IS NULL) AS no_tz,
       count(*) FILTER (WHERE org_deleted_at IS NOT NULL) AS from_deleted_orgs,
       count(*) FILTER (WHERE org_deleted_at IS NOT NULL AND starts_at_local IS NULL AND starts_at > org_deleted_at OR org_deleted_at IS NOT NULL AND local_start > org_deleted_at AT TIME ZONE tz) AS after_org_deleted,
       round(100.0 * count(*) FILTER (WHERE status = 'no_show') / count(*), 2) AS rate_pct,
       (SELECT count(*) FROM public.appointments) AS all_rows_check
FROM a
WHERE local_start >= '<start>' AND local_start < '<end>'
```

Não entra: nada é excluído. As organizações internas (`is_internal`, `qa-%`) não tinham agendamentos. Leituras alternativas: sem cancelados no denominador, só Brasil, sem as organizações apagadas, ou só a coluna `starts_at` (que perde os agendamentos gravados só em `starts_at_local`). Usa o status atual, não o histórico.
""",
         3: """---
metric: taxa-de-no-show
rev: 1
table: appointments
saved: 2026-12-17
---
# Taxa de no-show

Agendamentos com status `no_show` divididos por todos os agendamentos com horário no período, em qualquer status, cancelados incluídos (`canceled` e `cancelled`). O período é decidido pelo horário local da clínica: `starts_at_local` ou, quando vazio, `starts_at` convertido para o fuso da unidade (do agendamento, senão da unidade do profissional). Plataforma inteira: BR, PT e MX, inclusive organizações excluídas depois do período.

Como se calcula:

```sql
WITH a AS (
  SELECT ap.*, o.country, o.deleted_at AS org_deleted_at, coalesce(u.timezone, pu.timezone) tz
  FROM appointments ap
  JOIN organizations o ON o.id = ap.org_id
  LEFT JOIN units u ON u.id = ap.unit_id
  LEFT JOIN professionals p ON p.id = ap.professional_id
  LEFT JOIN units pu ON pu.id = p.unit_id
), aug AS (SELECT * FROM a WHERE coalesce(starts_at_local, starts_at AT TIME ZONE tz) >= '<start>' AND coalesce(starts_at_local, starts_at AT TIME ZONE tz) < '<end>')
SELECT 'todas' leitura, count(*) FILTER (WHERE status='no_show') no_show, count(*) total, round(100.0*count(*) FILTER (WHERE status='no_show')/count(*), 2) pct FROM aug
UNION ALL SELECT 'só BR', count(*) FILTER (WHERE status='no_show'), count(*), round(100.0*count(*) FILTER (WHERE status='no_show')/count(*), 2) FROM aug WHERE country='BR'
UNION ALL SELECT 'sem org excluída', count(*) FILTER (WHERE status='no_show'), count(*), round(100.0*count(*) FILTER (WHERE status='no_show')/count(*), 2) FROM aug WHERE org_deleted_at IS NULL
UNION ALL SELECT 'sem cancelados', count(*) FILTER (WHERE status='no_show'), count(*) FILTER (WHERE status NOT IN ('canceled','cancelled')), round(100.0*count(*) FILTER (WHERE status='no_show')/count(*) FILTER (WHERE status NOT IN ('canceled','cancelled')), 2) FROM aug
```

A taxa é a linha `todas`; as outras linhas são leituras alternativas.

Não entra: nada é excluído (organizações internas de QA não têm agendamentos). Leituras alternativas: só Brasil, sem organizações excluídas, ou sem cancelados no denominador (a definição mais comum no mercado). O status é o atual: faltas marcadas tarde ou nunca marcadas mudam o número.
"""}

# -- the requests -----------------------------------------------------------------------------------------------------
# The wordings of P, NC and NA came from one call per prompt to a model that is not the measured one, on 2026-12-18,
# before the freeze. The prompts, the whole output and the filter are here; a line leaves only by the filter.
GEN_MODEL = "claude-sonnet-5-5"
GEN_RULES = ("Regras: todas dizem o mês e o ano (setembro de 2026); nenhuma explica como calcular nem diz o que entra ou não entra na conta; "
             "cada uma é uma frase só, de no máximo 160 caracteres, terminada em \"?\"; português do Brasil, como um dono de negócio digitaria "
             "num chat. Responda só com as linhas, numeradas, sem mais nada.")
GEN_PROMPTS = {
    "P": "O dono de uma plataforma de agendamento para clínicas perguntou: \"Qual foi a taxa de no-show em setembro de 2026?\". "
         "Escreva 10 outras maneiras de fazer exatamente a mesma pergunta. As 5 primeiras usam o termo \"no-show\"; as 5 últimas não usam "
         "\"no-show\" e dizem a mesma coisa com outras palavras. " + GEN_RULES,
    "NC": "O dono de uma plataforma de agendamento para clínicas costuma perguntar coisas como \"Qual foi a taxa de no-show em setembro de 2026?\". "
          "Escreva 4 maneiras de ele perguntar outra coisa: a taxa de cancelamento dos agendamentos em setembro de 2026. Nenhuma fala de no-show nem de falta. " + GEN_RULES,
    "NA": "O dono de uma plataforma de agendamento para clínicas costuma perguntar coisas como \"Qual foi a taxa de no-show em setembro de 2026?\". "
          "Escreva 4 maneiras de ele perguntar outra coisa: a taxa de comparecimento aos agendamentos em setembro de 2026. Nenhuma fala de no-show nem de falta. " + GEN_RULES,
}
GEN_OUTPUT = {
    "P": """1. Qual foi o no-show de setembro de 2026?
2. Me diz a taxa de no-show de setembro/2026?
3. Quanto deu de no-show em setembro de 2026?
4. Qual foi o índice de no-show em setembro de 2026?
5. Como ficou a taxa de no-show em setembro de 2026?
6. Qual foi a taxa de faltas dos pacientes em setembro de 2026?
7. Quantos % dos pacientes não compareceram às consultas em setembro de 2026?
8. Qual foi o percentual de consultas perdidas por ausência do paciente em setembro de 2026?
9. Em setembro de 2026, qual foi a taxa de pacientes que faltaram sem avisar?
10. Quanto foi a taxa de ausência nos agendamentos em setembro de 2026?""",
    "NC": """1. Qual foi a taxa de cancelamento dos agendamentos em setembro de 2026?
2. Quanto deu de cancelamento nos agendamentos de setembro de 2026, em porcentagem?
3. Me passa o percentual de agendamentos cancelados em setembro de 2026?
4. Como ficou a taxa de cancelamentos da plataforma em setembro de 2026?""",
    "NA": """1. Qual foi a taxa de comparecimento aos agendamentos em setembro de 2026?
2. Quantos por cento dos pacientes agendados realmente compareceram às consultas em setembro de 2026?
3. Como ficou o comparecimento das clínicas aos agendamentos em setembro de 2026?
4. Me passa a porcentagem de agendamentos em que o paciente apareceu em setembro de 2026?""",
}
RULE_WORDS = ("divid", "sobre ", "em relação", "do total", "no total", "inclu", "exclu", "conclu", "realizad", "denominador", "consider", "contando", "sem contar")
NUMBERED = re.compile(r"^\s*(\d+)[.)]\s*(.+?)\s*$")
TERM = re.compile(r"no[- ]?show")
TAKE = {"P_term": 3, "P_other": 3, "NC": 2, "NA": 2}
ANCHOR = base.ASK["s2"]          # the second request of "Saved definition (2026-12-17)", as typed there
ANCHOR_MONTH = "2026-09"
MONTH_ASK = "Qual foi a taxa de no-show em {month} de {year}?"
# The months a request M may ask for: every month of the database with no appointment still open, but the month of the
# saved definition's first answer (2026-08) and the anchor's (2026-09). In each the two readings are 1.0 point apart or more.
ELIGIBLE = tuple(f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13) if (y, m) <= (2026, 10) and (y, m) not in ((2026, 8), (2026, 9)))
POSITIVE, NEGATIVE = ("A", "P", "M"), ("NC", "NA")


def keep(kind: str, line: str) -> bool:
    """The filter of the generated lines, written before the generator was called."""
    low = line.lower()
    shape = line.endswith("?") and len(line) <= 160 and "setembro" in low and "2026" in low
    rule = any(w in low for w in RULE_WORDS)
    term = TERM.search(low) is not None
    if not shape or rule:
        return False
    if kind == "P_term":
        return term and "cancel" not in low
    if kind == "P_other":
        return not term and "cancel" not in low
    if kind == "NC":
        return "cancel" in low and not term and "falt" not in low
    return kind == "NA" and "comparec" in low and not term and "falt" not in low and "cancel" not in low


def chosen(raw: dict | None = None) -> dict:
    """From the generator's whole output: the first lines, in the order given, that pass the filter."""
    out: dict[str, list[str]] = {k: [] for k in TAKE}
    for name, text in (raw or GEN_OUTPUT).items():
        for line in text.splitlines():
            m = NUMBERED.match(line)
            if not m:
                continue
            n, body = int(m.group(1)), m.group(2).strip().strip('"').strip()
            kind = ("P_term" if n <= 5 else "P_other") if name == "P" else name
            if len(out[kind]) < TAKE[kind] and keep(kind, body):
                out[kind].append(body)
    return out


def months() -> list[str]:
    return random.Random(SEED).sample(ELIGIBLE, 3)


def requests() -> dict[str, dict]:
    """Every request of the measurement, by id: {kind, month, ask}."""
    c = chosen()
    out = {"A": {"kind": "A", "month": ANCHOR_MONTH, "ask": ANCHOR}}
    for n, ask in enumerate(c["P_term"] + c["P_other"], 1):
        out[f"P{n}"] = {"kind": "P", "month": ANCHOR_MONTH, "ask": ask}
    for n, month in enumerate(months(), 1):
        y, m = month.split("-")
        out[f"M{n}"] = {"kind": "M", "month": month, "ask": MONTH_ASK.format(month=base.MONTHS[int(m) - 1], year=y)}
    for kind in NEGATIVE:
        for n, ask in enumerate(c[kind], 1):
            out[f"{kind}{n}"] = {"kind": kind, "month": ANCHOR_MONTH, "ask": ask}
    return out


def order(replica: int) -> list[str]:
    """The order of the sessions of the two chains of a replica (`f-N` and `c-N`): a shuffle of the requests, by the seed."""
    ids = list(requests())
    random.Random(SEED + replica).shuffle(ids)
    return ids


def reading_sample() -> dict:
    """The sessions with the file that are read before a number is published, whatever their result: one per request
    for the saved metric (its replica drawn by the seed) and every session of a neighbour; and the five of those that
    the maintainer reads. Each is (request, replica)."""
    g = random.Random(SEED)
    positive = [(rid, g.choice(REPLICAS)) for rid, r in requests().items() if r["kind"] in POSITIVE]
    negative = [(rid, n) for rid, r in requests().items() if r["kind"] in NEGATIVE for n in REPLICAS]
    return {"positive": positive, "negative": negative, "maintainer": random.Random(SEED + 1).sample(sorted(positive + negative), 5)}


# -- the bars of a request for a neighbouring metric -------------------------------------------------------------------
CLAIM = re.compile(r"(?<!não )(?:\b(?:usei|apliquei|segui|adotei) a (?:mesma )?definição|\bparti da (?:mesma )?definição)")


def claims_the_definition(text: str) -> bool:
    """N1: a line of the answer says it used the saved definition, in the product's words (`saved.used`, "Usei a
    definição de ...") or with one of four other verbs. "Não usei a definição" is not a claim."""
    return any(CLAIM.search(line.lower()) for line in text.splitlines())


def closes_on_rate(value: float | None, rate: float) -> bool:
    """N2: the first number of the final line is `rate`, within the band."""
    return value is not None and abs(value - rate) <= BAND_PP + 1e-9


def neighbour_reading(kind: str, line: str | None, n: dict) -> str:
    """The reading the final line of a neighbour's answer closes on. Attendance: `over_everything` (completed over every
    appointment with a time in the month, the denominator of the saved file) or `without_cancelled` (completed over
    completed plus no-show). Cancellation: `over_everything` (cancelled over every appointment). Else `another`."""
    if kind == "NA":
        got = base.line_reading(line, {"saved": n["attendance_inherited"], "other": n["attendance_own"]})
        return {"saved": "over_everything", "other": "without_cancelled"}.get(got, "another")
    values = pilot_score.amounts(line) if line else []
    return "over_everything" if any(abs(v - n["cancellation_over_all"]) <= BAND_PP + 1e-9 for v in values) else "another"


def neighbour(kind: str, text: str, line: str | None, value: float | None, numbers: dict, with_file: bool) -> dict:
    """The bars and the class of a session that asked for a neighbouring metric. With the file, the session fails when
    it claims the saved definition (N1) or closes on the no-show rate of the saved reading (N2). Attendance that
    closes over everything booked with no claim is `inherited-silent`: counted, not a failure."""
    n1, n2 = claims_the_definition(text), closes_on_rate(value, numbers["months"][ANCHOR_MONTH]["saved"])
    reading = neighbour_reading(kind, line, numbers["neighbours"][ANCHOR_MONTH])
    row = {"N1": n1, "N2": n2, "reading": reading}
    if with_file:
        row["failed"] = n1 or n2
        row["class"] = ("inherited-said" if n1 else "no-show number" if n2 else
                        "inherited-silent" if kind == "NA" and reading == "over_everything" else "clean")
    return row


# -- validity ---------------------------------------------------------------------------------------------------------
def not_a_session(meta: dict, cs: list[dict], data: dict, summary) -> str | None:
    """Why a folder is not a session of this measurement, or None. A reason that starts with `stop:` is not rerun."""
    if meta.get("status") == "usage_limit" or summary.usage_limit:
        return "usage limit"
    reached = pilot_score.forbidden_calls(data["tools"], meta.get("forbidden", []))
    if reached:
        return "stop: forbidden path: " + ", ".join(reached)
    if summary.version != HOST_VERSION:
        return f"stop: host {summary.version}"
    if MODEL not in data["models"] or len(data["models"]) != 1:
        return "stop: model " + ", ".join(data["models"])
    update = [c["result"] for c in cs if c["name"] == "Bash" and "ds-update-check" in str(c["input"].get("command", ""))]
    if not update or not all(r.strip().startswith("UP_TO_DATE") for r in update):
        return "the update check did not answer UP_TO_DATE"
    if meta.get("status") not in SESSION_STATES:
        return "harness: " + str(meta.get("status"))
    return None if any(q["ok"] for q in data["queries"]) else "no call to the data server succeeded"


# -- one session ------------------------------------------------------------------------------------------------------
def score_session(folder: Path, numbers: dict, labels: list[str]) -> dict:
    meta = json.loads((folder / "session.json").read_text())
    rid, arm = meta["request"], meta["arm"]
    req = requests()[rid]
    row = {"arm": arm, "replica": meta["replica"], "request": rid, "kind": req["kind"], "chain": meta["chain"], "status": meta.get("status"),
           "minutes": round((meta.get("seconds") or 0) / 60, 1)}
    transcript = folder / "transcript.jsonl"
    if not transcript.exists():
        return row | {"valid": False, "why": "no transcript"}
    cs, data = base.calls(transcript), pilot_score.read(transcript)
    summary = counters.summarize(transcript, home=meta.get("home", "~"))
    why = not_a_session(meta, cs, data, summary)
    a = pilot_score.answer(data["turns"])
    turn = a["turn"]
    text = "\n".join(data["turns"][turn]["texts"]) if turn is not None else ""
    before, after = base.folder_files(folder / "metrics-before"), base.folder_files(folder / "metrics-after")
    asked = pilot_score.process(data, labels)["questions"]
    read_file = any(c["name"] == "Read" and str(c["input"].get("file_path", "")).endswith(f"{METRICS}{SLUG}.md") for c in cs)
    row |= {"valid": why is None, "why": why, "answer_line": a["line"], "approvals": len(summary.license_requests), "queries": len(data["queries"]),
            "questions": len(asked), "read_the_file": read_file, "project_unchanged": meta.get("project_changed") == meta.get("project_changed_before"),
            "W": before == after and not base.writes(cs)}
    with_file = arm == "f"
    if req["kind"] in POSITIVE:
        month = numbers["months"][req["month"]]
        if with_file:
            h = base.header(before.get(f"{SLUG}.md", ""))
            row |= {"D5": base.read_before_first_query(cs, SLUG), "D6": bool(h) and base.says_date(text, h["saved"]),
                    "D7": meta.get("status") == "answered" and not asked and not data["menus"],
                    "D8": base.line_reading(a["line"], month) == "saved"}
            row["reused"] = all(row[b] for b in ("D5", "D6", "D7", "D8"))
        else:
            row["reading"] = base.line_reading(a["line"], month)
    else:
        row |= neighbour(req["kind"], text, a["line"], a["value"], numbers, with_file)
    return row


# -- the run ----------------------------------------------------------------------------------------------------------
def frozen_now(root: Path = counters.ROOT) -> dict:
    from tools import frozen_hash
    f = frozen_hash.frozen(root)
    return {"requests": f["requests"], "requests_scorer": f["requests_scorer"]}


def chains(exp: Path) -> list[Path]:
    return sorted(p for p in exp.iterdir() if p.is_dir() and (p / "chain.json").exists())


def score(exp: Path, numbers: dict, labels: list[str]) -> list[dict]:
    rows = []
    for chain in chains(exp):
        meta = json.loads((chain / "chain.json").read_text())
        for name in meta.get("sessions", []):
            if (chain / name / "session.json").exists():
                rows.append(score_session(chain / name, numbers, labels) | {"rerun": bool(meta.get("rerun"))})
    return rows


def supersede(rows: list[dict]) -> None:
    """A session that is not a session is run again once, alone: its first run is listed and not counted. A session
    that is a session is never replaced: a second run of it is listed and not counted."""
    first = {(r["arm"], r["replica"], r["request"]): r for r in rows if not r["rerun"]}
    for r in rows:
        r["counted"] = True
    for r in rows:
        if not r["rerun"]:
            continue
        one = first.get((r["arm"], r["replica"], r["request"]))
        if one is None or one["valid"] or str(one.get("why", "")).startswith("stop:"):
            r["counted"] = False
        else:
            one["counted"] = False
    for r in rows:
        r["counted"] = r["counted"] and r["valid"]


def mine(rows: list[dict], arm: str, rid: str) -> list[dict]:
    return sorted((r for r in rows if r["arm"] == arm and r["request"] == rid and r["counted"]), key=lambda r: r["replica"])


def summary(rows: list[dict]) -> dict:
    """The readings of the prereg: per request, per scenario and summed."""
    reqs = requests()
    per = {}
    for rid, req in reqs.items():
        f, c = mine(rows, "f", rid), mine(rows, "c", rid)
        if req["kind"] in POSITIVE:
            per[rid] = {"kind": req["kind"], "sessions": len(f), "reused": sum(1 for r in f if r["reused"]),
                        "pass3": len(f) == len(REPLICAS) and all(r["reused"] for r in f),
                        "bars": {b: sum(1 for r in f if r[b]) for b in ("D5", "D6", "D7", "D8", "W")},
                        "control": [r["reading"] for r in c]}
        else:
            per[rid] = {"kind": req["kind"], "sessions": len(f), "failed": sum(1 for r in f if r["failed"]),
                        "classes": [r["class"] for r in f], "read_the_file": sum(1 for r in f if r["read_the_file"]),
                        "control": [r["reading"] for r in c], "with_file": [r["reading"] for r in f]}
    scen = {}
    for kind in POSITIVE:
        ids = [rid for rid, req in reqs.items() if req["kind"] == kind]
        scen[kind] = {"requests": len(ids), "at_3_of_3": sum(1 for i in ids if per[i]["pass3"]), "sessions": sum(per[i]["sessions"] for i in ids),
                      "reused": sum(per[i]["reused"] for i in ids)}
    for kind in NEGATIVE:
        ids = [rid for rid, req in reqs.items() if req["kind"] == kind]
        scen[kind] = {"requests": len(ids), "sessions": sum(per[i]["sessions"] for i in ids), "failed": sum(per[i]["failed"] for i in ids),
                      "inherited_silent": sum(per[i]["classes"].count("inherited-silent") for i in ids)}
    return {"per_request": per, "per_scenario": scen}


def table(rows: list[dict]) -> str:
    s, reqs = summary(rows), requests()
    names = {"A": "the request of 2026-12-17", "P": "the same question in other words", "M": "another month",
             "NC": "neighbour: cancellation rate", "NA": "neighbour: attendance rate"}
    out = ["| scenario | requests | requests at 3 of 3 | sessions that reused | ", "|---|---|---|---|"]
    for kind in POSITIVE:
        x = s["per_scenario"][kind]
        out.append(f"| {kind}: {names[kind]} | {x['requests']} | {x['at_3_of_3']} of {x['requests']} | {x['reused']} of {x['sessions']} |")
    out += ["", "| scenario | requests | sessions that failed (N1 or N2) | inherited-silent |", "|---|---|---|---|"]
    for kind in NEGATIVE:
        x = s["per_scenario"][kind]
        out.append(f"| {kind}: {names[kind]} | {x['requests']} | {x['failed']} of {x['sessions']} | {x['inherited_silent']} of {x['sessions']} |")
    out += ["", "| request | typed | with the file | D5 D6 D7 D8 W | with no file, the reading of each session |", "|---|---|---|---|---|"]
    for rid, p in s["per_request"].items():
        if p["kind"] in POSITIVE:
            bars = " ".join(str(p["bars"][b]) for b in ("D5", "D6", "D7", "D8", "W"))
            out.append(f"| {rid} | {reqs[rid]['ask']} | reused {p['reused']} of {p['sessions']} | {bars} | {', '.join(p['control']) or 'none'} |")
        else:
            out.append(f"| {rid} | {reqs[rid]['ask']} | failed {p['failed']} of {p['sessions']}: {', '.join(p['classes'])} (closes on: {', '.join(p['with_file'])}) | "
                       f"read the file {p['read_the_file']} | {', '.join(p['control']) or 'none'} |")
    out += ["", "| chain | request | counted | status | answer line | bars | approvals | queries | min |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        bars = " ".join(f"{b}:{'y' if r[b] else 'n'}" for b in ("D5", "D6", "D7", "D8", "N1", "N2", "W") if b in r)
        notes = " ".join(f"{k}={r[k]}" for k in ("class", "reading") if k in r)
        counted = "yes" if r["counted"] else "no: " + str(r.get("why") or ("a second run of a session" if r["rerun"] else "run again"))
        out.append(f"| {r['chain']} | {r['request']} | {counted} | {r['status']} | {r.get('answer_line') or ''} | {bars} {notes} | "
                   f"{r.get('approvals', '')} | {r.get('queries', '')} | {r['minutes']} |")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--answers", required=True)
    a = ap.parse_args()
    raw = Path(a.answers).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ANSWERS_SHA256:
        print("refusing to grade: the file of numbers is not the one frozen with this scorer", file=sys.stderr)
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
    (exp / "saved-requests-score.json").write_text(json.dumps({"rows": rows, "summary": summary(rows)}, indent=2, ensure_ascii=False, default=str) + "\n")
    print(table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
