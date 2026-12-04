"""Task state follows the active workspace when the process changes directory."""
from pathlib import Path

import task.store as store


def test_switching_workspaces_does_not_copy_tasks(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "_tasks", {})
    monkeypatch.setattr(store, "_loaded", False)
    monkeypatch.setattr(
        store, "_tasks_file", lambda: Path.cwd() / ".dulus-context" / "tasks.json"
    )
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()

    monkeypatch.chdir(first)
    store.create_task("First project", "")
    monkeypatch.chdir(second)
    assert store.list_tasks() == []
    store.create_task("Second project", "")

    monkeypatch.chdir(first)
    assert [t.subject for t in store.list_tasks()] == ["First project"]
    monkeypatch.chdir(second)
    assert [t.subject for t in store.list_tasks()] == ["Second project"]


def test_clearing_a_new_workspace_keeps_previous_project(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "_tasks", {})
    monkeypatch.setattr(store, "_loaded", False)
    monkeypatch.setattr(
        store, "_tasks_file", lambda: Path.cwd() / ".dulus-context" / "tasks.json"
    )
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()

    monkeypatch.chdir(first)
    store.create_task("Keep this", "")
    monkeypatch.chdir(second)
    store.clear_all_tasks()
    monkeypatch.chdir(first)
    assert [t.subject for t in store.list_tasks()] == ["Keep this"]
