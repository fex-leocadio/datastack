"""T0 for the reader of the screen that `tests/e2e/first_connection.py` counts with (2026-12-24): synthetic bytes.

The sessions call a model and never run in the free tiers. What is free and must not drift is how the saved screen
becomes rows and how the rows of the host's block for the write of `.claude/settings.local.json` are counted: the
result page gives those counts. On the real screens of 2026-12-24 the reader agreed with an independent terminal
emulator row by row; that comparison is not repeated here (the emulator is not a dependency).
"""
import pytest

from tests.e2e import first_connection as fc

pytestmark = pytest.mark.t0


def test_a_row_drawn_again_counts_once():
    """The host redraws: it moves the cursor up, erases and writes again. The spinner must not become two rows."""
    raw = b"working 1\r\nfooter\r\n" + b"\x1b[2A\x1b[2K" + b"working 2\r\n\x1b[2Kfooter\r\n"
    assert fc.render(raw, cols=40, rows=10) == ["working 2", "footer", ""]


def test_a_long_line_wraps_at_the_width_and_a_wide_character_takes_two_columns():
    assert fc.render(b"a" * 25, cols=10, rows=5) == ["a" * 10, "a" * 10, "a" * 5]
    assert fc.render("ab\u8868c".encode(), cols=4, rows=5) == ["ab\u8868", "c"], "the wide character fills the row; the next one wraps"
    assert fc.render("abc\u8868".encode(), cols=4, rows=5) == ["abc", "\u8868"], "a wide character that does not fit goes to the next row"


def test_rows_that_scroll_off_the_window_are_kept_and_colours_are_dropped():
    raw = b"".join(b"\x1b[31mrow %d\x1b[0m\r\n" % i for i in range(8))
    assert fc.render(raw, cols=20, rows=3) == [f"row {i}" for i in range(8)] + [""]


def test_erase_to_the_end_of_the_row_and_absolute_moves():
    assert fc.render(b"hello world\r\x1b[6C\x1b[K", cols=40, rows=5) == ["hello"]
    assert fc.render(b"one\r\ntwo\r\nthree\x1b[1;1Hxxx\x1b[2;2H\x1b[K", cols=40, rows=5) == ["xxx", "t", "three"]


def test_clearing_the_screen_and_the_scrollback():
    raw = b"old 1\r\nold 2\r\nold 3\r\n\x1b[2J\x1b[3J\x1b[Hnew"
    assert fc.render(raw, cols=20, rows=2) == ["new", ""], "what was cleared, on the window and above it, is gone; the window keeps its two rows"


EDIT = """⏺ Update(.claude/settings.local.json)
  ⎿  Added 5 lines, removed 1 line
       1  {
       2 +  "permissions": {
       3 +    "deny": [
       4 +      "Read(.env)",
       5 +      "Bash(claude mcp *)"
       6 +    ],

       7 +    "ask": ["mcp__supabase__*"]
  ⎿  Allowed by auto mode

⏺ Bash(grep -c 'Read(.env)' .claude/settings.local.json)
  ⎿  1
""".split("\n")


def test_the_block_of_the_settings_write_is_counted_to_the_next_block_without_blank_rows():
    (block,) = fc.settings_blocks(EDIT)
    assert block == {"header": "⏺ Update(.claude/settings.local.json)", "rows": 10, "rows_with_a_rule": 3,
                     "says": "⎿  Added 5 lines, removed 1 line"}


def test_a_write_folded_by_the_host_and_another_file_or_a_command_that_names_the_file():
    lines = ["⏺ Write(.claude/settings.local.json)", "  ⎿  Wrote 69 lines to .claude/settings.local.json", '       4      "Read(.env)",',
             "     … +59 lines (ctrl+o to expand)", "❯ ", "⏺ Write(.datastack/local/connections.md)", "  ⎿  Wrote 9 lines",
             "⏺ Bash(grep -c x .claude/settings.local.json)", "  ⎿  1"]
    (block,) = fc.settings_blocks(lines)
    assert (block["header"], block["rows"], block["rows_with_a_rule"]) == ("⏺ Write(.claude/settings.local.json)", 4, 1)
    assert fc.settings_blocks(["no block here", '  "Read(.env)",']) == []
