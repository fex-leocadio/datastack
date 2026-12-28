"""Parse and validate the case record (datastack.case/1, D18).

Used by the static tests and, later, by the lab. Validates the frontmatter of
case.md and findings.md, every line of evidence.jsonl (metadata and aggregates
only, D18 adj. 1; one line up to 8 KB, D38), the entries of decisions.md
(append-only, approval with the literal quote) and the .datastack/.gitignore
that the connect section writes, and the connection registry
(datastack.connections/1) against the field lists in cases.yaml (A6).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "src" / "schemas"
MAX_ENTRY_BYTES = 8192
SUPPORTED_MAJOR = {"datastack.case": 1, "datastack.evidence": 1, "datastack.connections": 1}

_FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n(.*)\Z", re.S)
_DEC_HEAD_RE = re.compile(r"^## DEC-(?P<n>\d+) · (?P<state>proposed|approved|rejected|superseded|expired) · (?P<date>\d{4}-\d{2}-\d{2})\s*$")
# Keys whose value would be raw rows rather than an aggregate.
_RAW_KEYS = {"row", "rows", "sample", "samples", "records", "values", "data", "tuples"}


class CaseError(ValueError):
    pass


class _StringTimestampsLoader(yaml.SafeLoader):
    """YAML loader that leaves dates and timestamps as the strings written in the file."""


_StringTimestampsLoader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:timestamp"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _schema(name: str) -> dict[str, Any]:
    with open(SCHEMAS / f"{name}.schema.json", encoding="utf-8") as fh:
        return json.load(fh)


def _validator(name: str) -> jsonschema.Draft202012Validator:
    return jsonschema.Draft202012Validator(_schema(name), format_checker=jsonschema.FormatChecker())


def check_schema_version(value: str) -> None:
    """Unknown major = BLOCKED without writing (D18)."""
    if not isinstance(value, str) or "/" not in value:
        raise CaseError(f"BLOCKED: schema field malformed: {value!r}")
    family, _, major = value.rpartition("/")
    if family not in SUPPORTED_MAJOR:
        raise CaseError(f"BLOCKED: unknown schema family {family!r}")
    try:
        major_n = int(major)
    except ValueError:
        raise CaseError(f"BLOCKED: schema major is not an integer: {value!r}") from None
    if major_n != SUPPORTED_MAJOR[family]:
        raise CaseError(f"BLOCKED: unsupported major {major_n} for {family} (this build reads {SUPPORTED_MAJOR[family]})")


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    m = _FM_RE.match(text)
    if not m:
        raise CaseError("missing YAML frontmatter")
    fm = yaml.load(m.group(1), Loader=_StringTimestampsLoader) or {}
    if not isinstance(fm, dict):
        raise CaseError("frontmatter is not a mapping")
    return fm, m.group(2)


def _errors(validator: jsonschema.Draft202012Validator, obj: Any) -> list[str]:
    return [f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}" for e in sorted(validator.iter_errors(obj), key=lambda e: list(e.absolute_path))]


CASE_SECTIONS = ["## Request", "## Scope", "## Assets", "## Consumers", "## Hypotheses", "## Pending", "## Steps", "## Next action"]


def validate_case_md(text: str) -> list[str]:
    fm, body = split_frontmatter(text)
    check_schema_version(fm.get("schema", ""))
    problems = _errors(_validator("case"), fm)
    for section in CASE_SECTIONS:
        if not re.search(rf"^{re.escape(section)}\s*$", body, re.M):
            problems.append(f"missing section {section}")
    return problems


def validate_findings_md(text: str) -> list[str]:
    fm, body = split_frontmatter(text)
    check_schema_version(fm.get("schema", ""))
    problems = _errors(_validator("findings"), fm)
    # Every finding heading cites at least one evidence id.
    for m in re.finditer(r"^### (F-\d+)\b.*$((?:\n(?!### ).*)*)", body, re.M):
        if not re.search(r"\bE-\d{8}T\d{6}Z?-[0-9a-f]{4}\b", m.group(0)):
            problems.append(f"{m.group(1)} cites no evidence id (NEEDS_EVIDENCE)")
    return problems


def _has_raw_rows(obj: Any, path: str = "result") -> str | None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in _RAW_KEYS and isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v):
                return f"{path}.{k} holds raw rows"
            found = _has_raw_rows(v, f"{path}.{k}")
            if found:
                return found
    elif isinstance(obj, list):
        if len(obj) > 50 or any(isinstance(x, dict) for x in obj):
            return f"{path} is a list of records"
    return None


def validate_evidence_line(line: bytes | str) -> list[str]:
    raw = line if isinstance(line, bytes) else line.encode("utf-8")
    problems: list[str] = []
    if len(raw) > MAX_ENTRY_BYTES:
        problems.append(f"entry is {len(raw)} bytes, above {MAX_ENTRY_BYTES} (D38)")
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as e:
        return problems + [f"not JSON: {e.msg}"]
    if not isinstance(obj, dict):
        return problems + ["line is not an object"]
    try:
        check_schema_version(obj.get("schema", ""))
    except CaseError as e:
        return problems + [str(e)]
    problems += _errors(_validator("evidence"), obj)
    raw_found = _has_raw_rows(obj.get("result", {}))
    if raw_found:
        problems.append(f"{raw_found}: evidence carries metadata and aggregates only (D18 adj. 1)")
    if "sample" in obj or "rows" in obj:
        problems.append("top-level sample or rows: evidence carries metadata and aggregates only (D18 adj. 1)")
    return problems


def validate_evidence_file(path: Path) -> list[str]:
    problems: list[str] = []
    with open(path, "rb") as fh:
        for i, line in enumerate(fh, 1):
            if not line.endswith(b"\n"):
                problems.append(f"line {i}: no trailing newline (torn append)")
            for p in validate_evidence_line(line.rstrip(b"\n")):
                problems.append(f"line {i}: {p}")
    return problems


@dataclass
class Decision:
    n: int
    state: str
    date: str
    fields: dict[str, Any] = field(default_factory=dict)

    def as_record(self) -> dict[str, Any]:
        rec: dict[str, Any] = {"n": self.n, "state": self.state, "date": self.date}
        rec.update(self.fields)
        return rec


_DEC_FIELD_RE = re.compile(r"^- (?P<key>[a-z_]+): (?P<value>.*)$")


def parse_decisions_md(text: str) -> list[Decision]:
    decisions: list[Decision] = []
    current: Decision | None = None
    for line in text.splitlines():
        head = _DEC_HEAD_RE.match(line)
        if head:
            current = Decision(int(head["n"]), head["state"], head["date"])
            decisions.append(current)
            continue
        if current is None:
            continue
        fm = _DEC_FIELD_RE.match(line)
        if fm:
            key, value = fm["key"], fm["value"].strip()
            if key == "write_class":
                try:
                    current.fields[key] = int(value)
                except ValueError:
                    current.fields[key] = value
            elif key == "evidence":
                current.fields[key] = [v.strip() for v in value.split(",") if v.strip()]
            elif key == "quote":
                current.fields[key] = value.strip('"“”')
            else:
                current.fields[key] = value if value not in ("", "null", "~") else None
    return decisions


def validate_decisions_md(text: str) -> list[str]:
    validator = _validator("decisions")
    problems: list[str] = []
    seen: list[int] = []
    for d in parse_decisions_md(text):
        if seen and d.n <= seen[-1]:
            problems.append(f"DEC-{d.n}: not increasing (append-only, D18 adj. 3)")
        seen.append(d.n)
        for p in _errors(validator, d.as_record()):
            problems.append(f"DEC-{d.n}: {p}")
    return problems


def validate_gitignore(text: str, required_lines: list[str]) -> list[str]:
    present = {ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")}
    return [f"missing line {ln!r}" for ln in required_lines if ln not in present]


_PROBE_PATH_RE = re.compile(r"probes/[A-Za-z0-9_.-]+\.sql")


def probe_sha256(text: str) -> str:
    """`query_sha256`, the one definition (eyes §7): the sha256 of the text sent to the database, as UTF-8, with the
    line breaks at its end left out and nothing else changed. The file under `probes/` holds that text, so the same
    function gives the hash from the file, whether or not the file ends in a line break."""
    return hashlib.sha256(text.rstrip("\n").encode("utf-8")).hexdigest()


def validate_probe_hashes(case_dir: Path) -> list[str]:
    """Every evidence line that names a file under `probes/` (in `query` or `query_path`) carries the hash of that
    file's text. `probes/` stays out of git, so a file that is not there is not checked."""
    problems: list[str] = []
    ev = case_dir / "evidence.jsonl"
    if not ev.exists():
        return problems
    for i, raw in enumerate(ev.read_text(encoding="utf-8").splitlines(), 1):
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        for key in ("query_path", "query"):
            path = obj.get(key)
            if isinstance(path, str) and _PROBE_PATH_RE.fullmatch(path) and (case_dir / path).is_file():
                want = probe_sha256((case_dir / path).read_bytes().decode("utf-8", errors="replace"))
                if obj.get("query_sha256") != want:
                    problems.append(f"line {i}: query_sha256 is not the hash of {path} without the line breaks at its end (eyes §7)")
                break
    return problems


def validate_case_dir(case_dir: Path, gitignore_lines: list[str] | None = None) -> dict[str, list[str]]:
    report: dict[str, list[str]] = {}
    for name, fn in (("case.md", validate_case_md), ("findings.md", validate_findings_md), ("decisions.md", validate_decisions_md)):
        p = case_dir / name
        report[name] = fn(p.read_text(encoding="utf-8")) if p.exists() else [f"missing {name}"]
    ev = case_dir / "evidence.jsonl"
    report["evidence.jsonl"] = (validate_evidence_file(ev) + validate_probe_hashes(case_dir)) if ev.exists() else []
    if gitignore_lines is not None:
        gi = case_dir.parent.parent / ".gitignore"
        report[".gitignore"] = validate_gitignore(gi.read_text(encoding="utf-8"), gitignore_lines) if gi.exists() else ["missing .datastack/.gitignore"]
    return report


# ---------------------------------------------------------------------------
# Connection registry (datastack.connections/1). No JSON schema (session 1,
# founder adjustment 5): the field lists are data in cases.yaml
# (case_layout.connections) and this validator reads them (A6).
# ---------------------------------------------------------------------------
_ALIAS_RE = re.compile(r"^## (?P<alias>[a-z0-9]+(?:-[a-z0-9]+)*)\s*\n+```yaml\n(?P<body>.*?)\n```", re.M | re.S)


def _walk_keys(obj: Any, path: str = "") -> list[str]:
    out: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.append(f"{path}{k}")
            out += _walk_keys(v, f"{path}{k}.")
    return out


def parse_connections_md(text: str) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    fm, body = split_frontmatter(text)
    aliases = {m.group("alias"): (yaml.load(m.group("body"), Loader=_StringTimestampsLoader) or {}) for m in _ALIAS_RE.finditer(body)}
    return fm, aliases


def validate_connections_md(text: str, spec: dict[str, Any]) -> list[str]:
    """Problems of a connection registry against cases.yaml `case_layout.connections`. Empty = well formed."""
    try:
        fm, aliases = parse_connections_md(text)
    except (CaseError, yaml.YAMLError) as e:
        return [str(e)]
    problems: list[str] = []
    try:
        check_schema_version(fm.get("schema", ""))
    except CaseError as e:
        return [str(e)]
    for key in spec["frontmatter_required"]:
        if key not in fm:
            problems.append(f"frontmatter: missing {key}")
    added = fm.get("added")
    if not isinstance(added, dict) or set(spec["added_keys"]) - set(added):
        problems.append(f"frontmatter: added must carry {spec['added_keys']} (D91: what Undo removes)")
    mcp = fm.get("mcp") or {}
    for key in spec["mcp_keys"]:
        if not isinstance(mcp.get(key), list):
            problems.append(f"frontmatter: mcp.{key} must be a list")
    if not aliases:
        problems.append("no alias section (## <alias> with a yaml block)")
    for alias, a in aliases.items():
        for key in spec["alias_required"]:
            if key not in a:
                problems.append(f"{alias}: missing {key}")
        for key in spec["mode_required"]:
            if key not in (a.get("mode") or {}):
                problems.append(f"{alias}: missing mode.{key}")
        for key in spec["smoke_required"]:
            if key not in (a.get("smoke") or {}):
                problems.append(f"{alias}: missing smoke.{key}")
        for dotted, allowed in spec["enums"].items():
            value: Any = a
            for part in dotted.split("."):
                value = value.get(part) if isinstance(value, dict) else None
            values = value if isinstance(value, list) else [value]
            for v in values:
                if v is not None and v not in allowed:
                    problems.append(f"{alias}: {dotted}={v!r} not in {allowed}")
        # 0.2.0 (independent check of 2026-12-27): the label of an access says how it was verified, and each way
        # belongs to one engine and one route. A registry that says "read only" on Databricks by a Postgres check, or
        # on an MCP server of Databricks (whose SQL tool writes), is not well formed.
        mode = a.get("mode") if isinstance(a.get("mode"), dict) else {}
        label, method, kind, recipe = mode.get("label"), mode.get("method"), a.get("type"), a.get("recipe")
        if method == "databricks_read_only" and (kind != "databricks" or recipe != "databricks_cli"):
            problems.append(f"{alias}: mode.method=databricks_read_only is only for the Databricks CLI")
        if method == "postgres_verify" and kind != "postgres":
            problems.append(f"{alias}: mode.method=postgres_verify is only for Postgres")
        if kind == "databricks" and label == "verified-read-only" and (method != "databricks_read_only" or recipe != "databricks_cli"):
            problems.append(f"{alias}: on Databricks only the CLI login that passed the read-only proof is verified-read-only")
        if kind == "databricks" and mode.get("role") is not None:
            problems.append(f"{alias}: mode.role is null on Databricks (no role is verified there)")
        if kind == "databricks" and a.get("lock") != "none":
            problems.append(f"{alias}: lock is none on Databricks (no prefix goes with a statement there)")
        tools = a.get("tools")
        if tools is not None and (not isinstance(tools, dict) or set(tools) - set(spec["tools_keys"])):
            problems.append(f"{alias}: tools must be null or a mapping of {spec['tools_keys']}")
        for k in _walk_keys(a):
            if k.split(".")[-1] in spec["forbidden_keys"]:
                problems.append(f"{alias}: forbidden key {k} (a registry never holds a secret)")
    return problems


def is_registered(text: str, alias: str, spec: dict[str, Any]) -> bool:
    """HQ adjustment D: a registry counts only when well formed AND its verification finished.
    As the connection check says, it is the alias in use that must be well formed: a problem of another alias
    section does not unregister this one (the whole-file validator stays strict)."""
    try:
        _, aliases = parse_connections_md(text)
    except (CaseError, yaml.YAMLError):
        return False
    others = tuple(f"{name}: " for name in aliases if name != alias)
    if [p for p in validate_connections_md(text, spec) if not (others and p.startswith(others))]:
        return False
    a = aliases.get(alias)
    if not a or (a.get("mode") or {}).get("verified_at") is None or (a.get("smoke") or {}).get("ok") is not True:
        return False
    # The sentinel `_role` of every Postgres probe is compared with mode.role (D25 read with D62): without the
    # role the verification saw, there is nothing to reconfirm against, so the connect section runs again.
    role = (a.get("mode") or {}).get("role")
    return a.get("type") != "postgres" or (isinstance(role, str) and role.strip().lower() not in ("", "null", "none"))
