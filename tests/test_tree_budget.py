"""Bound TreeLs output across directory breadth and recursive traversal."""

import os

from dulus_tools import tree_ls


def test_default_budget_bounds_a_wide_directory(tmp_path):
    for index in range(1010):
        (tmp_path / f"dir-{index:04}").mkdir()
    output = tree_ls.build_tree(tmp_path, depth=1)
    assert len(output.splitlines()) <= 1002
    assert "truncated" in output
    assert "dir-0999/" in output
    assert "dir-1000/" not in output


def test_budget_is_global_and_stops_visiting_subtrees(tmp_path, monkeypatch):
    for index in range(20):
        child = tmp_path / f"dir-{index:02}"
        child.mkdir()
        (child / "file.txt").write_text("data")
    visited = []
    original = os.scandir

    def scan(path):
        visited.append(str(path))
        return original(path)

    monkeypatch.setattr(tree_ls.os, "scandir", scan)
    output = tree_ls.build_tree(tmp_path, depth=2, max_entries=4)
    assert "dir-00/" in output and "dir-01/" in output
    assert "dir-02/" not in output
    assert output.count("truncated") == 1
    assert len(visited) == 3


def test_exact_budget_does_not_claim_truncation(tmp_path):
    (tmp_path / "file.txt").write_text("data")
    output = tree_ls.build_tree(tmp_path, max_entries=1)
    assert "file.txt" in output
    assert "truncated" not in output


def test_tool_passes_explicit_budget_to_renderer(tmp_path):
    for name in ("a", "b", "c"):
        (tmp_path / name).mkdir()
    output = tree_ls._tree_ls_tool({"path": str(tmp_path), "max_entries": 2}, {})
    assert "a/" in output and "b/" in output
    assert "c/" not in output
    assert "truncated" in output
