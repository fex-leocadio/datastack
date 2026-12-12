"""T0: GitHub files that need no remote (DX-7, DX-8; D28, D51, D55) and the supply-chain scripts (A4)."""
import re

import pytest
import yaml

pytestmark = pytest.mark.t0


def _load(root, rel):
    return yaml.safe_load((root / rel).read_text(encoding="utf-8"))


def test_the_report_form_has_one_free_text_field_and_it_forbids_data(root):
    """D51: one textarea, which says no data and no object names; only the version is free-form input. Since
    2026-12-10 the form asks only for what v0.0.1 shows (the status line of the connection, no stop code, no registry
    field), and the incident form is not in the public tree: SECURITY.md sends a security problem to a private report."""
    form = _load(root, ".github/DISCUSSION_TEMPLATE/quick-start-report.yml")
    kinds = [b["type"] for b in form["body"]]
    assert kinds.count("textarea") == 1, kinds
    textarea = next(b for b in form["body"] if b["type"] == "textarea")
    assert "no data, no object names" in textarea["attributes"]["label"]
    assert kinds.count("input") <= 1, "only the version is free-form input"
    ids = {b.get("id") for b in form["body"] if b.get("id")}
    for required in ("version", "host", "stack", "access"):
        assert required in ids, required
    for b in form["body"]:
        if b["type"] == "dropdown":
            assert b["attributes"]["options"], b["id"]


def test_quick_start_report_measures_the_two_marks_and_the_prompts(root):
    form = _load(root, ".github/DISCUSSION_TEMPLATE/quick-start-report.yml")
    ids = {b.get("id") for b in form["body"]}
    assert {"time_install", "time_result", "prompts", "access"} <= ids, "the two marks, the prompt count, the access"
    assert not {"stop_code", "route_label", "mode"} & ids, "nothing v0.0.1 does not show"


def test_the_report_form_uses_the_words_the_product_prints(root):
    """The access options are the three texts of the status line in src/core/screen.yaml, word for word."""
    text = (root / "src/core/screen.yaml").read_text(encoding="utf-8")
    form = _load(root, ".github/DISCUSSION_TEMPLATE/quick-start-report.yml")
    access = next(b for b in form["body"] if b.get("id") == "access")["attributes"]["options"]
    assert len(access) == 4
    for words in access[:3]:
        assert f'en: "{words}"' in text, words


def test_the_issue_chooser_sends_security_to_a_private_report(root):
    config = _load(root, ".github/ISSUE_TEMPLATE/config.yml")
    links = {c["name"]: c["url"] for c in config["contact_links"]}
    assert links["Security vulnerability"].endswith("/security/advisories/new")


def test_free_tests_workflow_is_secretless_and_covers_the_two_verified_platforms(root):
    """D55 as amended on 2026-12-11: no Windows job until there is support. No real session was run on Windows, and
    on the Windows runner the tests stopped at collection (the harness imports `pwd` and `fcntl`), so its jobs only
    turned the badge red. Every job here is required: none is allowed to fail."""
    text = (root / ".github/workflows/free-tests.yml").read_text(encoding="utf-8")
    wf = yaml.safe_load(text)
    assert "secrets." not in text, "D28: the free lane never sees a secret"
    assert "pull_request_target" not in text
    assert wf["permissions"] == {"contents": "read"}
    matrix = wf["jobs"]["t0"]["strategy"]["matrix"]["os"]
    assert matrix == ["ubuntu-latest", "macos-latest"], "D55, amended"
    assert sorted(wf["jobs"]) == ["t0", "t1-linux", "t1-macos"]
    assert "windows-latest" not in text and not any("continue-on-error" in job for job in wf["jobs"].values())
    for job in ("t1-linux", "t1-macos"):
        assert wf["jobs"][job]["env"]["DS_T1_STRICT"] == "1", "A2: CLI tests fail, never skip, in CI"
        steps = " ".join(str(s.get("run", "")) for s in wf["jobs"][job]["steps"])
        assert "tools/fetch-duckdb-cli.sh" in steps
    assert "brew install postgresql@16 pgbouncer" in text, "A5: macOS has no service containers"
    assert "actions/setup-python@v5" in text and 'python-version: "3.12"' in text


def test_fetch_script_pins_version_digests_and_signature(root):
    text = (root / "tools/fetch-duckdb-cli.sh").read_text(encoding="utf-8")
    assert 'VERSION="2.0.0"' in text and "releases/download/v${VERSION}" in text, "versioned URL, never latest"
    digests = re.findall(r"echo ([0-9a-f]{64})", text)
    assert len(digests) == 7 and len(set(digests)) == 7, "one sha256 per platform asset"
    assert 'APPLE_TEAM_ID="7NCTQWA3HA"' in text, "signer pinned (Stichting DuckDB Foundation)"
    assert "Get-AuthenticodeSignature" in text and "codesign --verify --strict" in text
    assert "--proto '=https' --tlsv1.2" in text
    assert "releases/latest" not in text, "never the moving latest release"


def test_compose_pins_images(root):
    text = (root / "tests/t1/compose.yml").read_text(encoding="utf-8")
    assert "edoburu/pgbouncer@sha256:" in text, "third-party image pinned by digest"
    assert "image: postgres:16" in text
    assert ":latest" not in text


def test_the_ci_badge_and_the_language_bar_read_right_for_an_outsider(root):
    """HQ, 2026-12-12. The badge GitHub draws carries the workflow's name: "tests", not the name the lane has in
    this repository; the file keeps its name, so the links to it hold. The skill templates are Markdown with
    placeholders: without the attribute GitHub's language bar counts every `.tmpl` as a Go template."""
    wf = yaml.safe_load((root / ".github/workflows/free-tests.yml").read_text(encoding="utf-8"))
    assert wf["name"] == "tests"
    url = "https://github.com/fex-leocadio/datastack/actions/workflows/free-tests.yml"
    assert f"[![tests]({url}/badge.svg)]({url})" in (root / "README.md").read_text(encoding="utf-8")
    attributes = (root / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert "*.tmpl linguist-language=Markdown" in attributes
