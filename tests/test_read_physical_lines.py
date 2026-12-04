"""Read offsets must identify the same physical lines in every file size."""
from pathlib import Path

import pytest

import tools


@pytest.mark.parametrize("separator", ["\v", "\f", "\x85", "\u2028", "\u2029"])
def test_read_keeps_non_newline_separators_inside_their_line(tmp_path: Path, separator: str):
    target = tmp_path / "source.txt"
    target.write_text(f"first{separator}continued\nsecond\n", encoding="utf-8")

    result = tools._read(str(target), offset=1, limit=1)

    assert "Total lines: 2 | Reading: 2 to 2" in result
    assert result.endswith("     2\tsecond\n")


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_line_count_agrees_with_read_for_physical_newlines(tmp_path: Path, newline: str):
    target = tmp_path / "source.txt"
    target.write_bytes(f"first{newline}second{newline}last".encode("utf-8"))

    assert "Total lines: 3" in tools._read(str(target))
    assert tools._line_count(str(target)).endswith("Total lines: 3")


def test_read_preserves_mixed_newlines_and_undecodable_text(tmp_path: Path):
    target = tmp_path / "source.txt"
    target.write_bytes(b"first\r\nsecond\xff\nlast\r")

    result = tools._read(str(target), offset=1, limit=2)

    assert "Total lines: 3 | Reading: 2 to 3" in result
    assert result.endswith("     2\tsecond\ufffd\n     3\tlast\r")


def test_empty_file_has_zero_physical_lines(tmp_path: Path):
    target = tmp_path / "empty.txt"
    target.touch()

    assert tools._read(str(target)) == "(empty file)"
    assert tools._line_count(str(target)).endswith("Total lines: 0")
