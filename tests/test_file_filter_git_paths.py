"""Git completion returns literal paths, including non-ASCII and newlines."""
import os
import subprocess

import pytest

from file_filter import list_files_git


@pytest.fixture
def tracked_files(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    names = ["普通话.txt", "--stage", "normal.txt"]
    if os.name != "nt":
        names.extend(['quote"name.txt', "two\nlines.txt", "carriage\r\nreturn.txt"])
    for name in names:
        (tmp_path / name).write_text("tracked", encoding="utf-8")
    subprocess.run(["git", "add", "--", *names], cwd=tmp_path, check=True)
    return tmp_path, names


def test_git_paths_are_not_quoted_or_split(tracked_files):
    root, names = tracked_files
    assert set(list_files_git(root)) == set(names)


def test_scope_is_a_path_not_a_git_option(tracked_files):
    root, _ = tracked_files
    assert list_files_git(root, "--stage") == ["--stage"]
