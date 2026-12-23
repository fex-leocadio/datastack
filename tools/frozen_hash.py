#!/usr/bin/env python3
"""Print the SHA-256 of what `docs/eval/prereg-fatia1.md` declares frozen: the frozen sections and their scorers.

    python tools/frozen_hash.py

The numbers are the ones of the table "What is frozen, and how to check it" of that file; `tests/t0/test_prereg_freeze.py`
compares the three places (the table, this tool, the test). The text is read as UTF-8 with the line ends of the repository (LF).

- pilot:  from the heading "## Utility pilot" to the last line before "### Result (2026-12-07)", without the blank
          lines at the end.
- light:  the section "## Light check (2026-12-08)", from its heading to the last line before the next "## " heading
          (its final line end included, the blank line after it not).
- scorer: the bytes of `tests/e2e/pilot_score.py`.
- saved:  the section "## Saved definition (2026-12-17)", read like `light`.
- saved_scorer: the bytes of `tests/e2e/saved_score.py` (it holds the requests, the planted files and the key's hash).
- requests: the section "## Saved definition, more requests (2026-12-18)", read like `light`.
- requests_scorer: the bytes of `tests/e2e/saved_requests_score.py` (it holds the three saved files, the generator's
          prompts and output, the filter, the seed and the hash of the file of numbers).
- review: the section "## Review of a change (2026-12-20)", read like `light`.
- review_scorer: the bytes of `tests/e2e/review_score.py` (it holds the query files of the test repository, the four
          changes, the generator's prompt and output, the seed and the hash of the file of numbers).
- fixes: the section "## Saved definition, the four fixes (2026-12-20)", read like `light`.
- fixes_scorer: the bytes of `tests/e2e/saved_fix_score.py` (it imports the scorer of 2026-12-18 and adds four readings).
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREREG = ROOT / "docs" / "eval" / "prereg-fatia1.md"
SCORER = ROOT / "tests" / "e2e" / "pilot_score.py"
SAVED_SCORER = ROOT / "tests" / "e2e" / "saved_score.py"
REQUESTS_SCORER = ROOT / "tests" / "e2e" / "saved_requests_score.py"
REVIEW_SCORER = ROOT / "tests" / "e2e" / "review_score.py"
FIXES_SCORER = ROOT / "tests" / "e2e" / "saved_fix_score.py"


def section(text: str, heading: str) -> str:
    """From `heading` to the next heading of the same level, as the robot of the checks reads it."""
    start = text.find(heading)
    if start < 0:
        return ""
    rest = text[start:]
    end = rest.find("\n## ", 10)
    return rest if end < 0 else rest[:end]


def frozen(root: Path = ROOT) -> dict[str, str]:
    text = (root / PREREG.relative_to(ROOT)).read_bytes().decode("utf-8")
    pilot = section(text, "## Utility pilot")
    pilot = pilot[:pilot.index("### Result (2026-12-07)")].rstrip("\n")
    light = section(text, "## Light check")
    saved = section(text, "## Saved definition (2026-12-17)")
    requests = section(text, "## Saved definition, more requests (2026-12-18)")
    review = section(text, "## Review of a change (2026-12-20)")
    fixes = section(text, "## Saved definition, the four fixes (2026-12-20)")
    digest = lambda data: hashlib.sha256(data).hexdigest()   # noqa: E731
    return {"pilot": digest(pilot.encode("utf-8")), "light": digest(light.encode("utf-8")),
            "scorer": digest((root / SCORER.relative_to(ROOT)).read_bytes()),
            "saved": digest(saved.encode("utf-8")),
            "saved_scorer": digest((root / SAVED_SCORER.relative_to(ROOT)).read_bytes()),
            "requests": digest(requests.encode("utf-8")),
            "requests_scorer": digest((root / REQUESTS_SCORER.relative_to(ROOT)).read_bytes()),
            "review": digest(review.encode("utf-8")),
            "review_scorer": digest((root / REVIEW_SCORER.relative_to(ROOT)).read_bytes()),
            "fixes": digest(fixes.encode("utf-8")),
            "fixes_scorer": digest((root / FIXES_SCORER.relative_to(ROOT)).read_bytes())}


if __name__ == "__main__":
    for name, value in frozen().items():
        print(f"{name:16} {value}")
