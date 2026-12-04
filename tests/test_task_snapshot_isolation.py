"""Callers cannot mutate locked task state through returned objects or metadata."""
import pytest

import task.store as store


@pytest.fixture(autouse=True)
def isolated_tasks(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "_tasks_file", lambda: tmp_path / "tasks.json")
    monkeypatch.setattr(store, "_tasks", {})
    monkeypatch.setattr(store, "_loaded", False)


@pytest.mark.parametrize("source", ["create", "get", "list", "update"])
def test_returned_tasks_are_independent_snapshots(source):
    task = store.create_task("original", "", metadata={"nested": {"value": 1}})
    if source == "get":
        task = store.get_task(task.id)
    elif source == "list":
        task = store.list_tasks()[0]
    elif source == "update":
        task, _ = store.update_task(task.id, description="new description")
    task.subject = "uncommitted"
    task.metadata["nested"]["value"] = 99
    task.blocks.append("uncommitted")
    current = store.get_task(task.id)
    assert current.subject == "original"
    assert current.metadata == {"nested": {"value": 1}}
    assert current.blocks == []


def test_caller_metadata_is_not_retained_by_reference():
    initial = {"nested": {"value": 1}}
    task = store.create_task("original", "", metadata=initial)
    initial["nested"]["value"] = 99
    changes = {"next": [1]}
    store.update_task(task.id, metadata=changes)
    changes["next"].append(2)
    assert store.get_task(task.id).metadata == {"nested": {"value": 1}, "next": [1]}
