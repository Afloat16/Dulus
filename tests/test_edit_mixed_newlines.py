"""An edit must not rewrite line endings outside the requested match."""
from pathlib import Path

import pytest

import tools


@pytest.mark.parametrize("replace_all", [False, True])
def test_edit_keeps_untouched_mixed_endings_and_legacy_bytes(tmp_path: Path, replace_all: bool):
    target = tmp_path / "mixed.txt"
    before = b"Se\xf1or\r\nchange = 1\nunchanged\r\n"
    target.write_bytes(before)

    result = tools._edit(str(target), "change = 1", "change = 2", replace_all=replace_all)

    assert result.startswith("Changes applied"), result
    assert target.read_bytes() == before.replace(b"change = 1", b"change = 2")


def test_multiline_lf_match_can_find_crlf_without_rewriting_other_lines(tmp_path: Path):
    target = tmp_path / "mixed.txt"
    target.write_bytes(b"outside\r\nstart\r\nend\r\nlast\n")

    result = tools._edit(str(target), "start\nend", "replacement")

    assert result.startswith("Changes applied"), result
    assert target.read_bytes() == b"outside\r\nreplacement\r\nlast\n"


def test_replace_all_keeps_each_unmatched_line_ending(tmp_path: Path):
    target = tmp_path / "mixed.txt"
    target.write_bytes(b"old\r\nold\nold\r\n")

    result = tools._edit(str(target), "old", "new", replace_all=True)

    assert result.startswith("Changes applied"), result
    assert target.read_bytes() == b"new\r\nnew\nnew\r\n"


def test_pure_crlf_file_keeps_crlf_for_inserted_lines(tmp_path: Path):
    target = tmp_path / "windows.txt"
    target.write_bytes(b"one\r\ntwo\r\n")

    result = tools._edit(str(target), "one\ntwo", "a\nb\nc")

    assert result.startswith("Changes applied"), result
    assert target.read_bytes() == b"a\r\nb\r\nc\r\n"


def test_multiline_matching_treats_regular_expression_characters_literally(tmp_path: Path):
    target = tmp_path / "mixed.txt"
    target.write_bytes(b"keep\r\n[a-z].*\r\nvalue = r'\\1'\n")

    result = tools._edit(str(target), "[a-z].*\nvalue = r'\\1'", "literal \\1")

    assert result.startswith("Changes applied"), result
    assert target.read_bytes() == b"keep\r\nliteral \\1\n"


def test_ambiguous_multiline_match_leaves_the_file_unchanged(tmp_path: Path):
    target = tmp_path / "mixed.txt"
    before = b"one\r\ntwo\r\none\ntwo\n"
    target.write_bytes(before)

    assert "appears 2 times" in tools._edit(str(target), "one\ntwo", "new")
    assert target.read_bytes() == before


def test_invalid_replacement_leaves_mixed_endings_unchanged(tmp_path: Path):
    target = tmp_path / "mixed.txt"
    before = b"one\r\ntwo\n"
    target.write_bytes(before)

    assert tools._edit(str(target), "two", "bad\ud800").startswith("Error")
    assert target.read_bytes() == before
