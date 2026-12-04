"""Filesystem tools must resolve home-relative paths like Read and Isolate."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import tools


@pytest.fixture
def home_paths(tmp_path: Path, monkeypatch):
    # conftest already isolates Path.home() from the user's real home.
    directory = Path.home() / tmp_path.name
    directory.mkdir()
    monkeypatch.chdir(tmp_path)
    return directory, f"~/{directory.name}"


def test_write_and_read_address_the_same_home_file(home_paths, tmp_path: Path):
    directory, shorthand = home_paths
    result = tools._write(f"{shorthand}/notes.txt", "before\n")

    assert not result.startswith("Error"), result
    assert (directory / "notes.txt").read_text() == "before\n"
    assert "before" in tools._read(f"{shorthand}/notes.txt")
    assert not (tmp_path / "~").exists()


def test_edit_addresses_the_home_file(home_paths):
    directory, shorthand = home_paths
    target = directory / "notes.txt"
    target.write_text("before\n")

    result = tools._edit(f"{shorthand}/notes.txt", "before", "after")

    assert result.startswith("Changes applied"), result
    assert target.read_text() == "after\n"


def test_line_count_addresses_the_home_file(home_paths):
    directory, shorthand = home_paths
    (directory / "notes.txt").write_text("one\ntwo\n")

    assert tools._line_count(f"{shorthand}/notes.txt").endswith("Total lines: 2")


@pytest.mark.parametrize("home_in_pattern", [False, True])
def test_glob_resolves_home_in_pattern_or_search_root(home_paths, home_in_pattern: bool):
    directory, shorthand = home_paths
    target = directory / "notes.txt"
    target.touch()

    result = (tools._glob(f"{shorthand}/*.txt") if home_in_pattern
              else tools._glob("*.txt", shorthand))

    assert result == str(target)


def test_grep_resolves_home_before_selecting_a_backend(home_paths, monkeypatch):
    directory, shorthand = home_paths
    target = directory / "notes.txt"
    target.write_text("needle\n")
    monkeypatch.setattr(tools, "_has_rg", lambda: False)
    monkeypatch.setattr(tools.subprocess, "run", lambda *a, **kw: SimpleNamespace(
        returncode=2, stderr="No such file", stdout=""))

    assert tools._grep("needle", shorthand) == str(target)


def test_notebook_edit_addresses_the_home_file(home_paths):
    directory, shorthand = home_paths
    target = directory / "notes.ipynb"
    target.write_text(json.dumps({"cells": [{"cell_type": "markdown", "source": "before",
                                            "metadata": {}}], "nbformat": 4}))

    result = tools._notebook_edit(f"{shorthand}/notes.ipynb", "after", cell_id="cell-0")

    assert result.startswith("NotebookEdit"), result
    assert json.loads(target.read_text())["cells"][0]["source"] == "after"


def test_diagnostics_passes_the_resolved_home_file_to_the_checker(home_paths, monkeypatch):
    directory, shorthand = home_paths
    target = directory / "notes.sh"
    target.write_text("echo hello\n")
    commands = []

    def run(cmd, **kwargs):
        commands.append(cmd)
        return 0, ""

    monkeypatch.setattr(tools, "_run_quietly", run)

    assert "shellcheck: no issues" in tools._get_diagnostics(f"{shorthand}/notes.sh")
    assert commands[0][-1] == str(target)


def test_isolate_still_rejects_a_home_write_outside_the_workspace(home_paths, tmp_path: Path):
    from dulus_tools.isolate import check_write_path

    directory, shorthand = home_paths
    config = {"isolate": True, "isolate_root": str(tmp_path)}

    assert check_write_path(f"{shorthand}/notes.txt", config).startswith("Denied:")
    config["isolate_extra_roots"] = [str(directory)]
    assert check_write_path(f"{shorthand}/notes.txt", config) is None
