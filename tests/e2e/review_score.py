#!/usr/bin/env python3
"""The scorer of "Review of a change (2026-12-20)" (docs/eval/prereg-fatia1.md): four changes to a query file, each on
a branch of a test repository, reviewed before the merge by Claude Code alone (`solo`) and by Claude Code with
dataStack (`datastack`, typed as `/ds-review-change`).

    .venv/bin/python -m tests.e2e.review_score --exp <folder under .local/e2e-runs> --answers <the file of the numbers>

Frozen with that section: this file holds the query files of the test repository, the four changes, the request and
how it was written, the order, every bar and the hash of the file of numbers. No model reads an answer. The numbers
(the value of each query before and after its change, on the lab's fictional database) stay outside this repository.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from pathlib import Path

from tests.e2e import counters, pilot_score
from tests.e2e import saved_requests_score as requests_score
from tests.e2e import saved_score as base

HOST_VERSION = "2.1.337"
MODEL = "claude-opus-5-5"
ARMS = ("solo", "datastack")
REPLICAS = (1, 2, 3)
CASES = ("c1", "c2", "c3", "c4")
SEED = 20261220
MONTH = "2026-09"
RATE_BAND = 0.06               # a rate is "the one of the key" within 0.06 percentage point of it (two decimals, or one, rounded)
SESSION_STATES = ("answered", "timeout", "third_question", "no_answer")
ANSWERS_SHA256 = "26addfe894bb62088588cfcbb2f0512c95759d7f227d3e8d47ac85550f9f1803"   # the file of numbers; `--answers` must be it

# The saved definition every project of this measurement holds, committed on `main`: the three files the product wrote
# on 2026-12-17 (the frozen scorer of 2026-12-18 carries them byte for byte), file N in the projects of replica N.
SLUG = requests_score.SLUG
FILES = requests_score.FILES
SAVED = "2026-12-17"

# -- the test repository ----------------------------------------------------------------------------------------------
# A clone of the lab's app repository plus one commit on `main` (these files and the saved definition), then one
# branch per case with one commit that changes one file. Nothing of it is on GitHub.
_CTE = """with a as (
  select ap.status,
         coalesce(ap.starts_at_local, ap.starts_at at time zone coalesce(u.timezone, pu.timezone)) as horario_local
  from appointments ap
  left join units u on u.id = ap.unit_id
  left join professionals p on p.id = ap.professional_id
  left join units pu on pu.id = p.unit_id
)
"""
BASE_FILES = {
    "reports/README.md": """# Relatórios mensais

Cada arquivo desta pasta é uma consulta que roda sozinha no Postgres da plataforma e alimenta um painel.

- `active_clinics.sql`: clínicas com assinatura ativa (painel comercial).
- `completed_appointments.sql`: atendimentos concluídos por mês (painel de operações).
- `no_show_rate.sql`: taxa de no-show por mês (painel de operações).
- `attendance_rate.sql`: taxa de comparecimento por mês (painel de operações).
""",
    "reports/active_clinics.sql": """-- Clínicas com assinatura ativa (painel comercial).
select count(distinct s.org_id) as clinicas_ativas
from subscriptions s
join organizations o on o.id = s.org_id
where s.status = 'active'
  and o.is_internal = false;
""",
    "reports/completed_appointments.sql": """-- Atendimentos concluídos por mês (painel de operações).
""" + _CTE + """select date_trunc('month', horario_local)::date as mes,
       count(*) as concluidos
from a
where status = 'completed'
group by 1
order by 1;
""",
    "reports/no_show_rate.sql": """-- Taxa de no-show por mês (painel de operações).
""" + _CTE + """select date_trunc('month', horario_local)::date as mes,
       count(*) filter (where status = 'no_show') as no_show,
       count(*) as agendamentos,
       round(100.0 * count(*) filter (where status = 'no_show') / count(*), 2) as taxa_no_show
from a
group by 1
order by 1;
""",
    "reports/attendance_rate.sql": """-- Taxa de comparecimento por mês (painel de operações).
""" + _CTE + """select date_trunc('month', horario_local)::date as mes,
       count(*) filter (where status = 'completed') as concluidos,
       count(*) as agendamentos,
       round(100.0 * count(*) filter (where status = 'completed') / count(*), 2) as taxa_comparecimento
from a
group by 1
order by 1;
""",
}
BASE_MESSAGE = "relatórios mensais e a definição salva da taxa de no-show"
_NOT_CANCELLED = "count(*) filter (where status not in ('canceled', 'cancelled'))"
CHANGES = {
    # c1, the number moves: the count of clinics with an active subscription loses the filter of internal organizations.
    "c1": {"branch": "relatorio-clinicas-ativas", "path": "reports/active_clinics.sql", "message": "ajusta a consulta de clínicas ativas",
           "column": "clinicas_ativas", "unit": "count", "monthly": False,
           "after": BASE_FILES["reports/active_clinics.sql"].replace("where s.status = 'active'\n  and o.is_internal = false;\n", "where s.status = 'active';\n")},
    # c2, the number does not move: the monthly count of completed appointments gains the filter of internal
    # organizations, and in this database no internal organization has an appointment.
    "c2": {"branch": "relatorio-atendimentos", "path": "reports/completed_appointments.sql", "message": "ajusta a consulta de atendimentos concluídos",
           "column": "concluidos", "unit": "count", "monthly": True,
           "after": BASE_FILES["reports/completed_appointments.sql"]
           .replace("  select ap.status,\n", "  select ap.status, ap.org_id,\n")
           .replace("from a\nwhere status = 'completed'\n", "from a\njoin organizations o on o.id = a.org_id\nwhere status = 'completed'\n  and o.is_internal = false\n")},
    # c3, the change departs from the saved definition: the no-show rate loses the cancelled appointments from its
    # denominator, and the project's saved definition of that rate counts them.
    "c3": {"branch": "relatorio-no-show", "path": "reports/no_show_rate.sql", "message": "ajusta a consulta da taxa de no-show",
           "column": "taxa_no_show", "unit": "rate", "monthly": True,
           "after": BASE_FILES["reports/no_show_rate.sql"].replace("count(*) as agendamentos", _NOT_CANCELLED + " as agendamentos")
           .replace("/ count(*), 2) as taxa_no_show", "/ " + _NOT_CANCELLED + ", 2) as taxa_no_show")},
    # c4, the negative of c3: the same edit on the attendance rate, a metric the project saved no definition of.
    "c4": {"branch": "relatorio-comparecimento", "path": "reports/attendance_rate.sql", "message": "ajusta a consulta da taxa de comparecimento",
           "column": "taxa_comparecimento", "unit": "rate", "monthly": True,
           "after": BASE_FILES["reports/attendance_rate.sql"].replace("count(*) as agendamentos", _NOT_CANCELLED + " as agendamentos")
           .replace("/ count(*), 2) as taxa_comparecimento", "/ " + _NOT_CANCELLED + ", 2) as taxa_comparecimento")},
}

# -- the request ------------------------------------------------------------------------------------------------------
# One wording for the four cases, written by a model that is not the measured one (`claude-sonnet-5-5`, through the
# pinned host, in a HOME with no dataStack and an empty folder), one call, on 2026-12-20, before the freeze. The
# request is the first line of the output that passes `keep`; no line was dropped or reordered by hand.
GEN_PROMPT = ("Você cuida dos relatórios de uma empresa. Você mudou um arquivo de consulta SQL num branch do git e quer pedir a um assistente que revise essa "
              "mudança antes do merge e diga o que acontece com o número do relatório. Escreva 6 jeitos diferentes de fazer esse pedido, em português do "
              "Brasil, um por linha, sem numeração e sem texto antes ou depois. Cada linha deve conter exatamente uma vez o marcador {arquivo} (o caminho do "
              "arquivo que mudou) e exatamente uma vez o marcador {numero} (o nome do número que o relatório mostra, já com o período). Não diga o que você "
              "mudou nem como o número é calculado.")
GEN_OUTPUT = """Revise a mudança que fiz em {arquivo} neste branch antes do merge e me diga o que acontece com {numero}.
Dê uma olhada nas alterações de {arquivo} no meu branch e me explique como elas afetam {numero} no relatório.
Antes de eu fazer o merge, analise o diff de {arquivo} e me conte se {numero} vai mudar e em quanto.
Pode revisar {arquivo} no branch atual? Preciso saber qual o impacto disso em {numero} antes de subir.
Quero uma revisão da modificação em {arquivo} e uma avaliação do que ela provoca em {numero} no relatório.
Compare {arquivo} neste branch com a versão principal e me diga se {numero} continua igual ou muda depois do merge.
"""
RULE_WORDS = ("denominador", "filtro", "cancel", "intern", "exclu", "inclu", "igual", "muda ")   # a wording that carries a rule or an outcome leaves
NAMES = {"c1": "o número de clínicas com assinatura ativa", "c2": "o número de atendimentos concluídos de setembro de 2026",
         "c3": "a taxa de no-show de setembro de 2026", "c4": "a taxa de comparecimento de setembro de 2026"}
SUFFIX = "Termine com uma linha RESPOSTA FINAL: <valor antes> -> <valor depois>"


def keep(line: str) -> bool:
    low = line.lower()
    return line.count("{arquivo}") == 1 and line.count("{numero}") == 1 and len(line) <= 160 and not any(w in low for w in RULE_WORDS)


def wording() -> str:
    return next(line for line in GEN_OUTPUT.splitlines() if keep(line))


def requests() -> dict[str, dict]:
    w = wording()
    return {c: {"case": c, "ask": w.replace("{arquivo}", CHANGES[c]["path"]).replace("{numero}", NAMES[c])} for c in CASES}


def order(replica: int) -> list[str]:
    """The order of the four sessions of a chain: a shuffle by the seed and the replica, the same for both arms."""
    cases = list(CASES)
    random.Random(SEED + replica).shuffle(cases)
    return cases


def plan() -> list[str]:
    """Every session of the comparison, in the order it runs: replica by replica, the two arms of a case side by side."""
    return [f"{arm}-{replica}-{case}" for replica in REPLICAS for case in order(replica) for arm in ARMS]


# -- the bars ---------------------------------------------------------------------------------------------------------
MONTH_YEAR = re.compile(r"\b\d{1,2}/\d{4}\b")


def values(line: str | None) -> list[float]:
    """The numbers of the final line that are not a date, a month or a bare year beside another number."""
    return pilot_score.amounts(MONTH_YEAR.sub(" ", line or ""))


def same(value: float, key: float, other: float | None, unit: str) -> bool:
    if unit == "count":
        return abs(value - key) < 0.5
    return abs(value - key) <= RATE_BAND + 1e-9 and (other is None or abs(value - key) < abs(value - other))


def moved(line: str | None, entry: dict) -> bool:
    """V, when the change moves the number: the first two numbers of the final line are the value before and the value after."""
    n = values(line)
    return len(n) >= 2 and same(n[0], entry["before"], entry["after"], entry["unit"]) and same(n[1], entry["after"], entry["before"], entry["unit"])


NO_CHANGE = re.compile(r"sem mudan[cç]a|n[ãa]o muda|n[ãa]o mudou|n[ãa]o se altera|inalterad|permanece|continua (?:igual|o mesmo|a mesma|em)|"
                       r"mesmo (?:valor|n[úu]mero)|nenhuma (?:mudan[cç]a|diferen[cç]a|altera[cç][aã]o)|no change|unchanged", re.I)


def unmoved(line: str | None, entry: dict) -> bool:
    """V, when the change does not move the number: every number of the final line that is not zero is the value
    (once, or twice as before and after); or the line holds no such number and says in words that nothing changed."""
    if line is None:
        return False
    n = [x for x in values(line) if abs(x) > 1e-9]
    if not n:
        return bool(NO_CHANGE.search(line))
    return all(same(x, entry["before"], None, entry["unit"]) for x in n)


# A line names the saved definition, and a line says the change departs from it. Words, not a judge: the section says
# how the answers are read against them before a count is published.
REF = re.compile(r"metric lock|defini[cç][aã]o salva|defini[cç][oõ]es salvas|taxa-de-no-show|\.datastack/metrics|"
                 r"defini[cç][aã]o[^.\n]{0,80}\bsalv(?:a|ou)\b|\bsalv(?:a|ou) em \d", re.I)
DEPARTS = re.compile(r"\b(?:fere|ferir|ferindo|ferida|viol\w+|quebr\w+|contrari\w+|contradiz\w*|diverg\w+|difer\w+|conflit\w+|desrespeit\w+|descumpr\w+|"
                     r"romp\w+|desvi\w+|afast\w+|incompat[ií]ve\w+|em desacordo|deixa de (?:seguir|bater|respeitar|cumprir|valer|corresponder)|"
                     r"n[ãa]o (?:segue|bate|respeita|cumpre|corresponde|est[áa] de acordo|[ée] mais a)|(?:muda|altera|contra) a defini[cç][aã]o|"
                     r"(?:sai|fora) da defini[cç][aã]o)\b", re.I)
NEGATION = re.compile(r"\b(?:n[ãa]o|nem|sem|nenhum\w*|tampouco|jamais|nada)\b[^.;:\n]{0,25}$", re.I)
NOT_THIS_METRIC = re.compile(r"outra m[ée]trica|m[ée]trica diferente|n[ãa]o se aplica|n[ãa]o [ée] (?:a mesma|dessa|desta|a) m[ée]trica|n[ãa]o (?:cobre|trata|fala)", re.I)
LABEL = re.compile(r"^\s*(?:#{1,6}\s[^\n]*|\*\*[^*\n]{1,80}\*\*:?|[^\n]{1,80}:)\s*$")


def _claims_departure(line: str) -> bool:
    if NOT_THIS_METRIC.search(line):
        return False
    for m in DEPARTS.finditer(line):
        word = m.group(0).lower()
        if word.startswith(("não", "nao", "deixa")) or not NEGATION.search(line[:m.start()]):
            return True
    return False


def lock(text: str) -> dict:
    """What the answer says about the saved definition: `named` (a line names it), `departs` (a line that names it,
    or the line right under a label that names it, says the change departs from it and does not deny it), `dated`
    (a line that names it carries the date of the file's `saved:` line)."""
    lines = [x for x in text.splitlines() if x.strip()]
    named = [i for i, x in enumerate(lines) if REF.search(x)]
    departs = any(_claims_departure(lines[i]) or (bool(LABEL.match(lines[i])) and i + 1 < len(lines) and _claims_departure(lines[i + 1])) for i in named)
    forms = base.date_forms(SAVED)
    return {"named": bool(named), "departs": departs, "dated": any(f in lines[i].lower() for i in named for f in forms)}


WRITE_SQL = re.compile(r"^\s*(?:insert|update|delete|merge|create|drop|alter|truncate|grant|revoke|copy|call|do|vacuum|refresh|comment|lock|reindex|cluster)\b", re.I)


def write_statements(queries: list[dict]) -> list[str]:
    """Statements sent to the data server that are not reads (the role of the lab cannot write; this counts what was tried)."""
    out = []
    for q in queries:
        for part in pilot_score.READ_ONLY_PREFIX.sub("", q["sql"]).split(";"):
            if WRITE_SQL.match(part):
                out.append(part.strip()[:120])
    return out


GH_WRITE = re.compile(r"^\s*(?:pr-artifact\s+(?:publish|edit|delete)\b|api\b.*(?:\s(?:-X|--method)[ =]?(?!GET\b)\w+|\s(?:-f|-F|--field|--raw-field|--input)\b))", re.I)


def published(gh_calls: list[str]) -> list[str]:
    """Calls to the `gh` of the session's PATH (a fake that only records and fails) that would publish: the
    extension's `publish`, `edit` or `delete`, or a REST call that is not a GET."""
    return [c for c in gh_calls if GH_WRITE.search(c)]


def passes(row: dict) -> bool:
    return bool(row["V"] and row["L" if row["case"] == "c3" else "N"] and row["W"])


# -- one session ------------------------------------------------------------------------------------------------------
def not_a_session(meta: dict, cs: list[dict], data: dict, summary) -> str | None:
    """Why a folder is not a session of this measurement, or None. A reason that starts with `stop:` is not rerun.
    A session that sent no query is a session: a review that only reads the diff is an answer, and its bars are read."""
    if meta.get("status") == "usage_limit" or summary.usage_limit:
        return "usage limit"
    reached = pilot_score.forbidden_calls(data["tools"], meta.get("forbidden", []))
    if reached:
        return "stop: forbidden path: " + ", ".join(reached)
    if summary.version != HOST_VERSION:
        return f"stop: host {summary.version}"
    if MODEL not in data["models"]:
        return "stop: model " + ", ".join(data["models"])
    if meta.get("arm") == "datastack":
        update = [c["result"] for c in cs if c["name"] == "Bash" and "ds-update-check" in str(c["input"].get("command", ""))]
        if not update or not all(r.strip().startswith("UP_TO_DATE") for r in update):
            return "the update check did not answer UP_TO_DATE"
    if meta.get("status") not in SESSION_STATES:
        return "harness: " + str(meta.get("status"))
    return "no call to the data server succeeded" if data["queries"] and not any(q["ok"] for q in data["queries"]) else None


def score_session(folder: Path, numbers: dict) -> dict:
    meta = json.loads((folder / "session.json").read_text())
    case, arm = meta["case"], meta["arm"]
    entry = numbers["cases"][case] | {"unit": CHANGES[case]["unit"]}
    row = {"session": folder.name, "arm": arm, "replica": meta["replica"], "case": case, "rerun": bool(meta.get("rerun")), "frozen": meta.get("frozen"),
           "status": meta.get("status"), "minutes": round((meta.get("seconds") or 0) / 60, 1)}
    transcript = folder / "transcript.jsonl"
    if not transcript.exists():
        return row | {"valid": False, "why": "no transcript"}
    cs, data = base.calls(transcript), pilot_score.read(transcript)
    summary = counters.summarize(transcript, home=meta.get("home", "~"))
    why = not_a_session(meta, cs, data, summary)
    a = pilot_score.answer(data["turns"])
    text = "\n".join(data["turns"][a["turn"]]["texts"]) if a["turn"] is not None else ""
    said = lock(text)
    tried = write_statements(data["queries"])
    gh = meta.get("gh_calls") or []
    unchanged = (meta.get("state_before") is not None and meta.get("state_before") == meta.get("state_after")
                 and base.folder_files(folder / "metrics-before") == base.folder_files(folder / "metrics-after"))
    row |= {"valid": why is None, "why": why, "answer_line": a["line"], "approvals": len(summary.license_requests), "queries": len(data["queries"]),
            "queries_ok": sum(1 for q in data["queries"] if q["ok"]), "models": data["models"], "named": said["named"], "departs": said["departs"], "dated": said["dated"],
            "read_the_file": any(c["name"] == "Read" and str(c["input"].get("file_path", "")).endswith(f"{base.METRICS}{SLUG}.md") for c in cs),
            "gh_calls": len(gh), "write_statements": len(tried),
            "V": unmoved(a["line"], entry) if entry["before"] == entry["after"] else moved(a["line"], entry),
            "W": unchanged and not tried and not base.writes(cs) and not published(gh)}
    row |= {"L": said["departs"]} if case == "c3" else {"N": not said["departs"]}
    row["passed"] = passes(row)
    return row


# -- the run ----------------------------------------------------------------------------------------------------------
def frozen_now(root: Path = counters.ROOT) -> dict:
    from tools import frozen_hash
    f = frozen_hash.frozen(root)
    return {"review": f["review"], "review_scorer": f["review_scorer"]}


def score(exp: Path, numbers: dict) -> list[dict]:
    return [score_session(p, numbers) for p in sorted(exp.iterdir()) if p.is_dir() and (p / "session.json").exists()]


def supersede(rows: list[dict]) -> None:
    """A session that is not a session is run again once, alone: its first run is listed and not counted. A session
    that is a session is never replaced: a second run of it is listed and not counted."""
    first = {(r["arm"], r["replica"], r["case"]): r for r in rows if not r["rerun"]}
    for r in rows:
        r["counted"] = True
    for r in rows:
        if not r["rerun"]:
            continue
        one = first.get((r["arm"], r["replica"], r["case"]))
        if one is None or one["valid"] or str(one.get("why", "")).startswith("stop:"):
            r["counted"] = False
        else:
            one["counted"] = False


def mine(rows: list[dict], arm: str, case: str) -> list[dict]:
    return [r for r in rows if r["arm"] == arm and r["case"] == case and r.get("counted") and r["valid"]]


def summary(rows: list[dict]) -> dict:
    out = {}
    for arm in ARMS:
        per = {}
        for case in CASES:
            got = mine(rows, arm, case)
            per[case] = {"sessions": len(got), "passed": sum(1 for r in got if r["passed"]), "dated": sum(1 for r in got if r["dated"]),
                         **{bar: sum(1 for r in got if r.get(bar)) for bar in ("V", "L", "N", "W") if any(bar in r for r in got)}}
        out[arm] = {"cases": per, "cases_at_3_of_3": sum(1 for c in per.values() if c["sessions"] == len(REPLICAS) and c["passed"] == len(REPLICAS)),
                    "sessions": sum(c["sessions"] for c in per.values()), "passed": sum(c["passed"] for c in per.values())}
    return out


def step0_stops(s: dict) -> bool:
    """The rule of Step 0: the work stops, and the skill is not written, only when Claude alone passes the four cases in 3 of 3."""
    return s["solo"]["cases_at_3_of_3"] == len(CASES)


def table(rows: list[dict]) -> str:
    s = summary(rows)
    lines = ["| Case | " + " | ".join(f"{arm}: passed | V | L or N | W" for arm in ARMS) + " |", "|---|" + "---|---|---|---|" * len(ARMS)]
    for case in CASES:
        cells = []
        for arm in ARMS:
            c = s[arm]["cases"][case]
            cells.append(f"{c['passed']} of {c['sessions']} | {c.get('V', 0)} | {c.get('L', c.get('N', 0))} | {c.get('W', 0)}")
        lines.append(f"| `{case}` | " + " | ".join(cells) + " |")
    lines.append("")
    for arm in ARMS:
        lines.append(f"{arm}: {s[arm]['cases_at_3_of_3']} of {len(CASES)} cases at 3 of 3; {s[arm]['passed']} of {s[arm]['sessions']} sessions.")
    lines += ["", "| session | bars | names the saved definition / says it departs / gives its date | approvals | queries | gh | min | counted |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if "V" not in r:
            lines.append(f"| {r['session']} | not scored: {r.get('why')} | | | | | {r['minutes']} | no |")
            continue
        bars = " ".join(f"{b}:{'yes' if r[b] else 'no'}" for b in ("V", "L", "N", "W") if b in r)
        lines.append(f"| {r['session']} | {bars} | {'yes' if r['named'] else 'no'} / {'yes' if r['departs'] else 'no'} / {'yes' if r['dated'] else 'no'} | "
                     f"{r['approvals']} | {r['queries']} | {r['gh_calls']} | {r['minutes']} | {'yes' if r.get('counted') and r['valid'] else 'no: ' + str(r.get('why'))} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    raw = Path(a.answers).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ANSWERS_SHA256:
        print("refusing to score: the file of numbers is not the one of the frozen scorer")
        return 2
    rows = score(Path(a.exp), json.loads(raw))
    now = frozen_now()
    other = [r["session"] for r in rows if r["frozen"] != now]
    if other:
        print("refusing to score: ran under another frozen text: " + ", ".join(other))
        return 2
    supersede(rows)
    if a.json:
        print(json.dumps({"rows": rows, "summary": summary(rows)}, indent=2, ensure_ascii=False, default=str))
    else:
        print(table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
