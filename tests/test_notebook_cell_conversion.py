"""Notebook edits must preserve the schema of the resulting cell type."""
import json
from pathlib import Path

import pytest

import tools


def write_notebook(path: Path, cell: dict) -> None:
    path.write_text(json.dumps({"cells": [cell], "metadata": {},
                                "nbformat": 4, "nbformat_minor": 5}), encoding="utf-8")


def test_converting_code_to_markdown_removes_execution_fields(tmp_path: Path):
    target = tmp_path / "notes.ipynb"
    write_notebook(target, {"id": "stable-id", "cell_type": "code", "source": "print(1)",
                            "metadata": {"tags": ["keep"]}, "execution_count": 7,
                            "outputs": [{"output_type": "stream", "name": "stdout", "text": "1"}]})

    result = tools._notebook_edit(str(target), "# Heading", cell_id="stable-id", cell_type="markdown")

    assert result.startswith("NotebookEdit"), result
    assert json.loads(target.read_text())["cells"][0] == {
        "id": "stable-id", "cell_type": "markdown", "source": "# Heading",
        "metadata": {"tags": ["keep"]},
    }


def test_converting_markdown_to_code_removes_attachments(tmp_path: Path):
    target = tmp_path / "notes.ipynb"
    write_notebook(target, {"id": "stable-id", "cell_type": "markdown", "source": "image",
                            "metadata": {"tags": ["keep"]},
                            "attachments": {"image.png": {"image/png": "aGVsbG8="}}})

    result = tools._notebook_edit(str(target), "print(1)", cell_id="stable-id", cell_type="code")

    assert result.startswith("NotebookEdit"), result
    assert json.loads(target.read_text())["cells"][0] == {
        "id": "stable-id", "cell_type": "code", "source": "print(1)",
        "metadata": {"tags": ["keep"]}, "execution_count": None, "outputs": [],
    }


@pytest.mark.parametrize("mode", ["replace", "insert"])
@pytest.mark.parametrize("cell_type", ["python", "raw", ""])
def test_invalid_requested_cell_type_leaves_the_notebook_unchanged(
    tmp_path: Path, mode: str, cell_type: str
):
    target = tmp_path / "notes.ipynb"
    write_notebook(target, {"id": "stable-id", "cell_type": "markdown", "source": "keep",
                            "metadata": {}})
    before = target.read_bytes()

    result = tools._notebook_edit(str(target), "new", cell_id="stable-id",
                                  cell_type=cell_type, edit_mode=mode)

    assert result.startswith("Error"), result
    assert target.read_bytes() == before


def test_editing_markdown_without_conversion_preserves_attachments(tmp_path: Path):
    target = tmp_path / "notes.ipynb"
    attachment = {"image.png": {"image/png": "aGVsbG8="}}
    write_notebook(target, {"id": "stable-id", "cell_type": "markdown", "source": "old",
                            "metadata": {}, "attachments": attachment})

    tools._notebook_edit(str(target), "new", cell_id="stable-id")

    assert json.loads(target.read_text())["cells"][0]["attachments"] == attachment


def test_inserting_supported_code_initializes_execution_fields(tmp_path: Path):
    target = tmp_path / "notes.ipynb"
    write_notebook(target, {"id": "stable-id", "cell_type": "markdown", "source": "keep",
                            "metadata": {}})

    result = tools._notebook_edit(str(target), "print(1)", cell_type="code", edit_mode="insert")

    assert result.startswith("NotebookEdit"), result
    cells = json.loads(target.read_text())["cells"]
    assert cells[0]["cell_type"] == "code"
    assert cells[0]["outputs"] == []
    assert cells[0]["execution_count"] is None
    assert cells[0]["id"]
    assert cells[1]["id"] == "stable-id"
