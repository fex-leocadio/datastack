"""The secret scanner's ignore file holds one line, and that line is the hash of a file.

`.gitleaksignore` takes findings out of the scan the export runs before a release. It exists for one line of the
frozen scorer `tests/e2e/saved_score.py`: the SHA-256 of the answer-key file, which the scanner reads as a key
because of the constant's name, and which cannot be renamed after the freeze. This test stops the file from
growing in silence: a second line, or that line landing on anything else, fails here.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IGNORED = "tests/e2e/saved_score.py:generic-api-key:29"


def test_the_ignore_file_holds_one_fingerprint_and_it_is_the_hash_of_the_key_file():
    lines = (ROOT / ".gitleaksignore").read_text(encoding="utf-8").splitlines()
    assert lines == [IGNORED], "one fingerprint and nothing else: no comment, no blank line, no second finding"

    path, _rule, number = IGNORED.split(":")
    line = (ROOT / path).read_text(encoding="utf-8").splitlines()[int(number) - 1]
    assert re.fullmatch(r'KEY_SHA256 = "[0-9a-f]{64}"', line), (
        "the ignored line is the SHA-256 of the answer-key file and only that; if the scorer's lines moved, "
        "the fingerprint points at something else and the scanner must see it again"
    )
