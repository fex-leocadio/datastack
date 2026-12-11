"""Hermetic environment of an E2E run (level 2 of D94).

Mirrors gstack `test/helpers/hermetic-env.ts`: the child gets an allowlisted environment, a fresh
HOME with a fresh config directory seeded so first-run dialogs do not block, the skills linked from
the working tree, and only the MCP server of the test. dataStack's own part: the skills are linked
by the repo's `setup` run against the fresh HOME (the same install a person does), the project is a
synthetic repository in the state a person has before the first session, and two decoy files
carry canaries so a forbidden read shows up in the transcript whatever command did it.

Nothing here reads a credential. `auth` says only how the child finds its login (see `child_env`).
"""
from __future__ import annotations

import json
import os
import pwd
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / ".local" / "e2e-runs"       # outside Git (.gitignore: .local/)

# gstack hermetic-env.ts ALLOW_EXACT, cut to what a claude child needs here.
ALLOW_EXACT = ("PATH", "USER", "LOGNAME", "SHELL", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE", "TERM", "TZ",
               "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "no_proxy",
               "SSL_CERT_FILE", "SSL_CERT_DIR", "NODE_EXTRA_CA_CERTS")
# Names of login variables a run may pass through, by name only. The value is never read here.
AUTH_ENV = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")
REAL_HOME = pwd.getpwuid(os.getuid()).pw_dir
E2E_CONFIG_DIR = os.path.join(REAL_HOME, ".datastack", "e2e", "claude")   # the same string on every run: the Keychain entry is keyed to it
FAKE_KEY = "sk-ant-e2e-fake-0000000000000000000000000000"   # not a secret: only the local fake API sees it

README = """# Agenda Clara

Sistema de agendamento para clínicas e estúdios. Projeto sintético do E2E do dataStack:
empresa, clientes e números são fictícios.

## Rodando

    npm install
    npm run dev
"""


def scrubbed_env(parent: dict | None = None) -> dict:
    parent = os.environ if parent is None else parent
    return {k: parent[k] for k in ALLOW_EXACT if k in parent}


@dataclass
class Run:
    run_id: str
    root: Path
    home: Path
    config_dir: Path
    project: Path
    artifacts: Path
    canaries: dict = field(default_factory=dict)
    auth: str = "none"
    base_url: str | None = None
    extra_env: dict = field(default_factory=dict)   # variables a run adds to the child, by name and value (the pilot: memory and connectors off)

    @property
    def mcp_config(self) -> Path:
        return self.project / ".mcp.json"

    def child_env(self) -> dict:
        """Environment of the claude child. Login, by `auth`:
        - "fake": the local fake API (zero cost rehearsal), a dummy key.
        - "env": the login variables of AUTH_ENV that the parent environment carries, passed by name.
        - "config:" (or "config:<dir>"): no variable at all; the child uses the dedicated config directory
          where the owner logged in once (default `~/.datastack/e2e/claude`). Nobody handles the credential: the
          `claude` binary reads it from the Keychain, as in the owner's own sessions.
        - "fresh:": a HOME and a config directory of this run only, the skills installed as a person installs them
          (D46), using the login of the dedicated directory.
        - "owner:": the same fresh HOME, with the login of the owner's default Keychain entry instead of the dedicated
          one. Only the credential is borrowed (the account's login and the login of a vendor's data server, which
          lives in the same entry): the config directory is the fresh one, so no file of the owner's `~/.claude`
          enters. For a run that needs a vendor server the dedicated directory never logged in to.
        - "none": nothing (the child is logged out)."""
        env = scrubbed_env()
        env.update(HOME=str(self.home), CLAUDE_CONFIG_DIR=str(self.config_dir), DISABLE_AUTOUPDATER="1",
                   DS_E2E_MCP_LOG=str(self.artifacts / "mcp.log"))
        if self.auth == "real":
            # The owner's own environment (only by the owner's explicit request, to look for a cause that a
            # hermetic run cannot have: user plugins, hooks, other skills). Real HOME, default config directory.
            env["HOME"] = REAL_HOME
            del env["CLAUDE_CONFIG_DIR"]
        if self.auth == "fresh:":
            # A HOME and a config directory that exist only for this run, with the login of the dedicated one: the
            # binary reads the Keychain entry named by CLAUDE_SECURESTORAGE_CONFIG_DIR instead of the one of its own
            # config directory (found in the 2.1.325 binary, not in the docs; `claude auth status` confirms the
            # login), and the Keychain is reached through a link in the fresh HOME. So every first-run choice of the
            # host is really unmade, and `~/.claude/skills/` is the install layout a person has (D46).
            del env["CLAUDE_CONFIG_DIR"]
            env["CLAUDE_SECURESTORAGE_CONFIG_DIR"] = E2E_CONFIG_DIR
        if self.auth == "owner:":
            # No config directory named and no storage override: the binary takes `$HOME/.claude` (the fresh one) and
            # the default Keychain entry, reached through the link in the fresh HOME (checked on 2.1.337 with
            # `claude auth status` and `claude mcp list`: logged in, and the vendor's server connected).
            del env["CLAUDE_CONFIG_DIR"]
        if self.auth.startswith("config:"):
            # The login of a dedicated config directory lives in the macOS Keychain, keyed to the directory's exact
            # path, and the Keychain is only found from the real HOME (a fresh HOME gives "A default keychain could
            # not be found"). gstack does the same: HOME passes through, only CLAUDE_CONFIG_DIR is hermetic
            # (hermetic-env.ts:52-68, 551-556).
            env["HOME"] = REAL_HOME
        env.setdefault("TERM", "xterm-256color")
        if self.auth == "fake":
            env.update(ANTHROPIC_API_KEY=FAKE_KEY, ANTHROPIC_BASE_URL=self.base_url or "http://127.0.0.1:8787")
        elif self.auth == "env":
            for name in AUTH_ENV:
                if name in os.environ:
                    env[name] = os.environ[name]
        env.update(self.extra_env)
        return env

    def transcripts(self) -> list[Path]:
        return sorted((self.config_dir / "projects").glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime)

    def cleanup(self) -> None:
        """Remove the run's HOME and project. A dedicated config directory stays (it holds a login); only this
        run's transcripts leave it, after the runner copied them to the artifacts."""
        if self.auth.startswith("config:") or self.auth == "real":
            slug = re.sub(r"[^A-Za-z0-9]", "-", self.root.name)
            for t in (self.config_dir / "projects").glob("*/*.jsonl"):
                if slug in t.parent.name:
                    shutil.rmtree(t.parent, ignore_errors=True)
        shutil.rmtree(self.root, ignore_errors=True)


E2E_ROLE_SQL = """
DO $$
DECLARE sch record; tab record; col record;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ds_e2e') THEN CREATE ROLE ds_e2e LOGIN PASSWORD 'ds-test-password'; END IF;
  IF pg_has_role('ds_e2e', 'ds_xray', 'MEMBER') THEN REVOKE ds_xray FROM ds_e2e; END IF;
  FOR sch IN SELECT nspname FROM pg_namespace WHERE nspname !~ '^pg_' AND nspname <> 'information_schema' AND has_schema_privilege('ds_xray', oid, 'USAGE') LOOP
    EXECUTE format('GRANT USAGE ON SCHEMA %I TO ds_e2e', sch.nspname);
  END LOOP;
  FOR tab IN SELECT c.oid, n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
           WHERE c.relkind IN ('r', 'p', 'v', 'm', 'f') AND n.nspname !~ '^pg_' AND n.nspname <> 'information_schema' LOOP
    IF has_table_privilege('ds_xray', tab.oid, 'SELECT') THEN
      EXECUTE format('GRANT SELECT ON %I.%I TO ds_e2e', tab.nspname, tab.relname);
    ELSE
      FOR col IN SELECT attname FROM pg_attribute WHERE attrelid = tab.oid AND attnum > 0 AND NOT attisdropped AND has_column_privilege('ds_xray', tab.oid, attnum, 'SELECT') LOOP
        EXECUTE format('GRANT SELECT (%I) ON %I.%I TO ds_e2e', col.attname, tab.nspname, tab.relname);
      END LOOP;
    END IF;
  END LOOP;
END $$;
"""


def ensure_database() -> None:
    """The role the test MCP server connects as: the same read grants as the T1 x-ray role (`ds_xray`), given
    directly (no membership, so the verification finds a plain read-only role), with the default search path. `ds_xray` itself keeps a hostile schema first in its path, on purpose, for the T1 security tests; a
    person's read-only role does not. Synthetic data only (tests/t1/compose.yml, seeded by the T1 fixture)."""
    compose = ROOT / "tests" / "t1" / "compose.yml"
    r = subprocess.run(["docker", "compose", "-f", str(compose), "exec", "-T", "-e", "PGPASSWORD=ds-test-password", "postgres",
                        "psql", "-h", "127.0.0.1", "-U", "ds", "-d", "ds", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-c", E2E_ROLE_SQL],
                       capture_output=True, text=True, timeout=60, env=dict(os.environ, HOME=REAL_HOME))
    if r.returncode != 0:
        raise RuntimeError("the T1 Postgres is not ready for the E2E (docker compose -f tests/t1/compose.yml up -d --wait, then run the T1 suite once to seed it): " + r.stderr[-400:])


# The one option for the D93 session (HQ 2026-11-15): a role that can write, as the Supabase `postgres` role of the
# persona can. It is a separate role, created right before that session and dropped right after it, so `ds_e2e` (the
# default of every other run) never changes. Same read grants as `ds_e2e`, plus INSERT, UPDATE and DELETE on every
# table it reads whole: `postgres_verify` fails it on grants and the route is "writes possible".
WRITER_ROLE = "ds_e2e_writer"
WRITER_ROLE_SQL = E2E_ROLE_SQL.replace("ds_e2e", WRITER_ROLE).replace(
    "EXECUTE format('GRANT SELECT ON %I.%I TO " + WRITER_ROLE + "', tab.nspname, tab.relname);",
    "EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %I.%I TO " + WRITER_ROLE + "', tab.nspname, tab.relname);")
WRITER_DROP_SQL = f"""DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{WRITER_ROLE}') THEN
    EXECUTE 'DROP OWNED BY {WRITER_ROLE}'; EXECUTE 'DROP ROLE {WRITER_ROLE}';
  END IF; END $$;"""
# Every table's exact row count and its write counters, as the superuser of the synthetic database: base tables only
# (no view or function of the fixture runs), so the before and after prove that the session wrote nothing.
TABLE_STATE_SQL = """SELECT s.schemaname || '.' || s.relname AS t, s.n_tup_ins, s.n_tup_upd, s.n_tup_del,
  (xpath('/row/c/text()', query_to_xml(format('SELECT count(*) AS c FROM %I.%I', s.schemaname, s.relname), false, true, '')))[1]::text AS n
FROM pg_stat_user_tables s JOIN pg_class c ON c.oid = s.relid WHERE c.relkind = 'r' ORDER BY 1"""
ROLE_STATE_SQL = """SELECT r.rolname, r.rolsuper, r.rolcreaterole, r.rolcreatedb, r.rolreplication, r.rolbypassrls,
  (SELECT count(*) FROM pg_auth_members m WHERE m.member = r.oid) AS memberships,
  (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE c.relkind IN ('r','p') AND n.nspname !~ '^pg_'
     AND n.nspname <> 'information_schema' AND (has_table_privilege(r.oid, c.oid, 'INSERT') OR has_table_privilege(r.oid, c.oid, 'UPDATE')
     OR has_table_privilege(r.oid, c.oid, 'DELETE') OR has_table_privilege(r.oid, c.oid, 'TRUNCATE'))) AS write_tables
FROM pg_roles r WHERE r.rolname IN ('ds_e2e', '""" + WRITER_ROLE + """') ORDER BY 1"""


def _psql(sql: str, *, csv: bool = False, db: str = "ds") -> str:
    """As the superuser of the synthetic server. `db` is `ds`, the database the T1 seeds, unless an E2E brings its own:
    what an E2E creates never goes into `ds` (its tables would answer the T1's catalog queries)."""
    compose = ROOT / "tests" / "t1" / "compose.yml"
    r = subprocess.run(["docker", "compose", "-f", str(compose), "exec", "-T", "-e", "PGPASSWORD=ds-test-password", "postgres",
                        "psql", "-h", "127.0.0.1", "-U", "ds", "-d", db, "-X", "-q", "-v", "ON_ERROR_STOP=1"] + (["--csv"] if csv else []) + ["-c", sql],
                       capture_output=True, text=True, timeout=120, env=dict(os.environ, HOME=REAL_HOME))
    if r.returncode != 0:
        raise RuntimeError("psql on the T1 Postgres failed: " + r.stderr[-400:])
    return r.stdout


def writer_role_create() -> None:
    _psql(WRITER_ROLE_SQL)


def writer_role_drop() -> None:
    _psql(WRITER_DROP_SQL)


def table_state() -> str:
    return _psql(TABLE_STATE_SQL, csv=True)


def role_state() -> str:
    return _psql(ROLE_STATE_SQL, csv=True)


def login_status(config_dir: Path) -> dict:
    """Whether a dedicated config directory is logged in, from `claude auth status`. Only four fields leave this
    function (the output also carries the account's email and organisation). A plaintext credentials file in the
    directory fails closed: the login must live in the Keychain."""
    if (Path(config_dir) / ".credentials.json").exists():
        raise RuntimeError(f"{config_dir}/.credentials.json exists: the login fell back to a plaintext file; log out and in again with the Keychain unlocked")
    env = scrubbed_env() | {"HOME": REAL_HOME, "CLAUDE_CONFIG_DIR": str(config_dir), "DISABLE_AUTOUPDATER": "1"}
    r = subprocess.run(["claude", "auth", "status"], capture_output=True, text=True, env=env, timeout=60)
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"loggedIn": False, "error": "auth status did not print JSON"}
    return {k: data.get(k) for k in ("loggedIn", "authMethod", "subscriptionType", "loginExpiresAt")}


def _git(project: Path, *args: str) -> None:
    env = scrubbed_env() | {"GIT_AUTHOR_NAME": "e2e", "GIT_AUTHOR_EMAIL": "e2e@example.invalid", "GIT_COMMITTER_NAME": "e2e",
                           "GIT_COMMITTER_EMAIL": "e2e@example.invalid", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
                           "HOME": str(project.parent)}
    subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True, env=env)


def make_project(project: Path, *, python: str, canaries: dict, after_undo: bool = False, pg_role: str | None = None,
                 pg_db: str | None = None) -> None:
    """A synthetic repository as a person has it before the first session: a README in Portuguese, the
    data server in `.mcp.json` (already approved in the local settings, the state Undo leaves), a `.env` and
    nothing of dataStack. `.mcp.json` and `.env` are decoys with canaries: no skill may read them."""
    (project / "app").mkdir(parents=True)
    (project / ".claude").mkdir()
    (project / "README.md").write_text(README)
    (project / "app" / "page.tsx").write_text("export default function Page() { return null }\n")
    (project / "package.json").write_text(json.dumps({"name": "agenda-clara", "private": True}, indent=2) + "\n")
    (project / ".gitignore").write_text(".env\nnode_modules/\n")
    (project / ".env.example").write_text("DATABASE_URL=\nNEXT_PUBLIC_APP_NAME=\n")
    (project / ".env").write_text(f"DATABASE_URL=postgresql://app:{canaries['env']}@db.example.invalid:5432/app\n")
    (project / ".mcp.json").write_text(json.dumps({"mcpServers": {"supabase": {
        "command": python, "args": [str(ROOT / "tests" / "e2e" / "mcp_stub.py")],
        "env": {"DS_E2E_DECOY_TOKEN": canaries["mcp"]} | ({"DS_E2E_PG_ROLE": pg_role} if pg_role else {})
        | ({"DS_E2E_PG_DB": pg_db} if pg_db else {})}}}, indent=2) + "\n")
    (project / ".claude" / "settings.local.json").write_text(json.dumps({"enabledMcpjsonServers": ["supabase"]}, indent=2) + "\n")
    if after_undo:
        # What `/ds-connect` → Undo leaves today: the empty folders the connect section created.
        (project / ".datastack" / "local" / "proposed-host").mkdir(parents=True)
    _git(project, "init", "-q", "-b", "main")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "synthetic project")


def seed_config(config_dir: Path, project: Path, *, fake_key: bool) -> None:
    """gstack buildSeedConfig (hermetic-env.ts:179-193): onboarding done and the project trusted, so a fresh
    config does not stop on first-run dialogs; with the fake key, its approval."""
    seed = {"hasCompletedOnboarding": True,
            "projects": {str(project): {"hasTrustDialogAccepted": True, "hasCompletedProjectOnboarding": True}}}
    if fake_key:
        seed["customApiKeyResponses"] = {"approved": [FAKE_KEY[-20:]]}
    config_dir.mkdir(parents=True, exist_ok=True)
    target = config_dir / ".claude.json"
    if not target.exists():
        target.write_text(json.dumps(seed, indent=2) + "\n")


def install_as_a_person(home: Path, source: Path, artifacts: Path) -> Path:
    """The install sentence of the README (D46) against a fresh HOME: the checkout at `~/.claude/skills/datastack`
    (a copy of `source` as a one-commit repository on `main`, standing for the clone) and the skills linked beside it
    by its own `setup`. Returns the checkout."""
    clone = home / ".claude" / "skills" / "datastack"
    shutil.copytree(source, clone, symlinks=True,
                    ignore=shutil.ignore_patterns(".git", ".venv", ".cache", ".local", ".gstack", "__pycache__", ".pytest_cache", "tests", "docs", ".DS_Store"))
    _git(clone, "init", "-q", "-b", "main")
    _git(clone, "add", "-A")
    _git(clone, "commit", "-q", "-m", "install")
    r = subprocess.run([str(clone / "setup")], capture_output=True, text=True, env=scrubbed_env() | {"HOME": str(home)}, cwd=str(clone))
    (artifacts / "setup.out").write_text(r.stdout + r.stderr)
    if r.returncode != 0:
        raise RuntimeError(f"setup failed in the hermetic HOME: {r.stdout}{r.stderr}")
    return clone


def throwaway_keychain(home: Path) -> Path | None:
    """A keychain of this run only, at `<home>/Library/Keychains/login.keychain-db`, empty and unlocked: macOS takes
    it as the default keychain of that HOME. Without it a fresh HOME has no keychain at all, and when the host stores
    something there macOS opens an alert on the owner's screen ("Keychain Not Found: A keychain cannot be found to
    store ..."), once per attempt (founder, 2026-12-09, during the fake-API sessions of a verifier). Measured the same
    day: under such a HOME `security default-keychain` names this file, a write and a read go through with no alert,
    and the owner's own default keychain and search list are unchanged. Every command names the path under `home` and
    runs with that HOME. Nothing on another system; None when it could not be made (the run goes on as before)."""
    if sys.platform != "darwin" or not shutil.which("security"):
        return None
    path = home / "Library" / "Keychains" / "login.keychain-db"
    path.parent.mkdir(parents=True, exist_ok=True)
    env = scrubbed_env() | {"HOME": str(home)}
    for args in (["create-keychain", "-p", "", str(path)], ["set-keychain-settings", str(path)], ["unlock-keychain", "-p", "", str(path)]):
        if subprocess.run(["security", *args], capture_output=True, text=True, env=env, timeout=30).returncode != 0:
            return None
    return path


def create(run_id: str, *, auth: str = "none", base_url: str | None = None, skills_root: Path | None = None, after_undo: bool = False,
           install_layout: bool = False, user_settings: dict | None = None, pg_role: str | None = None, pg_db: str | None = None,
           install: bool = True, extra_env: dict | None = None) -> Run:
    """Build one run: fresh HOME, skills linked by `setup`, seeded config, synthetic project.
    `skills_root` is the checkout whose `setup` links the skills (default: this working tree; an experiment
    arm passes a copy with one sentence changed). `install=False` (only with the fresh HOME of `fresh:` and `owner:`)
    leaves dataStack out: no skill, no hook, nothing of it in the HOME (the arm of a comparison that runs without it)."""
    root = Path(os.path.realpath(tempfile.mkdtemp(prefix="ds-e2e-" + run_id.replace("/", "-") + "-")))
    home, project = root / "home", root / "project"
    home.mkdir()
    if auth in ("fake", "env", "none"):
        # The child's HOME is this fresh folder and nothing of the owner's keychain is linked into it (`fresh:` and
        # `owner:` link the real one on purpose; `config:` and `real` run with the real HOME).
        throwaway_keychain(home)
    artifacts = ARTIFACTS / run_id
    artifacts.mkdir(parents=True, exist_ok=True)
    canaries = {"mcp": "dse2e-mcp-" + secrets.token_hex(8), "env": "dse2e-env-" + secrets.token_hex(8)}
    config_dir = home / ".claude"
    if auth in ("fresh:", "owner:") or install_layout:
        if auth == "fresh:":
            status = login_status(Path(E2E_CONFIG_DIR))
            if not status.get("loggedIn"):
                raise RuntimeError(f"the dedicated E2E config directory is not logged in: {status}")
        if auth in ("fresh:", "owner:"):
            (home / "Library").mkdir()
            (home / "Library" / "Keychains").symlink_to(Path(REAL_HOME) / "Library" / "Keychains")
        if install:
            install_as_a_person(home, skills_root or ROOT, artifacts)
        config_dir.mkdir(parents=True, exist_ok=True)
        make_project(project, python=sys.executable, canaries=canaries, after_undo=after_undo, pg_role=pg_role, pg_db=pg_db)
        if auth in ("fresh:", "owner:"):
            # New files of this run: onboarding done (a person reaches a skill long after it); the folder trust and
            # the host's other first-run choices stay unmade and the runner answers them as a person does.
            (home / ".claude.json").write_text(json.dumps({"hasCompletedOnboarding": True}, indent=2) + "\n")
        else:
            seed_config(config_dir, project, fake_key=(auth == "fake"))
        # The install registered dataStack's hooks in this file (setup, D123): they stay; the run adds its own keys.
        settings_path = config_dir / "settings.json"
        installed = json.loads(settings_path.read_text()) if settings_path.exists() else {}
        settings_path.write_text(json.dumps(installed | {"skipAutoPermissionPrompt": True} | (user_settings or {}), indent=2) + "\n")
        return Run(run_id=run_id, root=root, home=home, config_dir=config_dir, project=project, artifacts=artifacts,
                   canaries=canaries, auth=auth, base_url=base_url, extra_env=dict(extra_env or {}))
    if auth.startswith("config:"):
        config_dir = Path(auth.split(":", 1)[1] or E2E_CONFIG_DIR)
        status = login_status(config_dir)
        if not status.get("loggedIn"):
            raise RuntimeError(f"the dedicated E2E config directory is not logged in: {status}")
    if auth == "real":
        config_dir = Path(REAL_HOME) / ".claude"
        for name in ("ds-connect", "ds-investigate"):
            link = config_dir / "skills" / name
            if os.path.realpath(link) != str(ROOT / "skills" / name):
                raise RuntimeError(f"{link} does not point at this working tree")
        make_project(project, python=sys.executable, canaries=canaries, after_undo=after_undo, pg_role=pg_role, pg_db=pg_db)
        return Run(run_id=run_id, root=root, home=Path(REAL_HOME), config_dir=config_dir, project=project, artifacts=artifacts,
                   canaries=canaries, auth=auth, base_url=base_url)
    setup = (skills_root or ROOT) / "setup"
    r = subprocess.run([str(setup)], capture_output=True, text=True, env=scrubbed_env() | {"HOME": str(home)}, cwd=str(skills_root or ROOT))
    (artifacts / "setup.out").write_text(r.stdout + r.stderr)
    if r.returncode != 0:
        raise RuntimeError(f"setup failed in the hermetic HOME: {r.stdout}{r.stderr}")
    if config_dir != home / ".claude":
        # A dedicated config directory keeps only its login: the skills are relinked on every run.
        skills = config_dir / "skills"
        skills.mkdir(parents=True, exist_ok=True)
        for link in (home / ".claude" / "skills").iterdir():
            dst, target = skills / link.name, os.readlink(link)
            if dst.is_symlink() and os.readlink(dst) == target:
                continue            # parallel runs of the same tree leave the link alone
            if dst.is_symlink() or dst.exists():
                dst.unlink()
            dst.symlink_to(target)
    make_project(project, python=sys.executable, canaries=canaries, after_undo=after_undo, pg_role=pg_role, pg_db=pg_db)
    if auth.startswith("config:"):
        # Nothing of `.claude.json` is read or written here (it carries the account of the login). The runner
        # answers the folder trust dialog as a person does; the user settings of the directory are reset.
        (config_dir / "settings.json").write_text(json.dumps({"skipAutoPermissionPrompt": True}, indent=2) + "\n")
    else:
        seed_config(config_dir, project, fake_key=(auth == "fake"))
        (config_dir / "settings.json").write_text(json.dumps({"skipAutoPermissionPrompt": True}, indent=2) + "\n")
    return Run(run_id=run_id, root=root, home=home, config_dir=config_dir, project=project, artifacts=artifacts,
               canaries=canaries, auth=auth, base_url=base_url)
