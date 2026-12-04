"""An absolute literal is a glob match itself, not a request for its children."""
from pathlib import Path

import tools


def test_absolute_file_pattern_matches_the_file(tmp_path: Path):
    target = tmp_path / "notes.txt"
    target.touch()

    assert tools._glob(str(target)) == str(target)


def test_absolute_directory_pattern_does_not_expand_its_children(tmp_path: Path):
    target = tmp_path / "folder"
    target.mkdir()
    (target / "child.txt").touch()

    assert tools._glob(str(target)) == str(target)


def test_absolute_root_pattern_matches_the_root(tmp_path: Path):
    root = Path(tmp_path.anchor)

    assert tools._glob(str(root)) == str(root)


def test_missing_absolute_literal_returns_no_match(tmp_path: Path):
    assert tools._glob(str(tmp_path / "missing.txt")) == "No files matched"


def test_absolute_wildcard_still_returns_sorted_matches(tmp_path: Path):
    for name in ("z.txt", "a.txt", "ignored.py"):
        (tmp_path / name).touch()

    assert tools._glob(str(tmp_path / "*.txt")).splitlines() == [
        str(tmp_path / "a.txt"), str(tmp_path / "z.txt")
    ]


def test_relative_literal_still_uses_the_search_root(tmp_path: Path):
    target = tmp_path / "notes.txt"
    target.touch()

    assert tools._glob("notes.txt", str(tmp_path)) == str(target)
