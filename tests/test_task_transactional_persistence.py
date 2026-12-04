"""Failed task writes must preserve both the saved plan and the live cache."""
import json

import pytest

import config
import task.store as store


@pytest.mark.parametrize("operation", ["create", "update", "delete", "clear"])
def test_failed_commit_keeps_last_saved_tasks(tmp_path, monkeypatch, operation):
    path = tmp_path / "tasks.json"
    monkeypatch.setattr(store, "_tasks_file", lambda: path)
    monkeypatch.setattr(store, "_tasks", {})
    monkeypatch.setattr(store, "_loaded", False)
    original = store.create_task("keep me", "saved task")
    before = path.read_bytes()

    def fail_replace(*args, **kwargs):
        raise OSError("simulated write failure")

    monkeypatch.setattr(config.os, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated write failure"):
        if operation == "create":
            store.create_task("not committed", "")
        elif operation == "update":
            store.update_task(original.id, subject="not committed")
        elif operation == "delete":
            store.delete_task(original.id)
        else:
            store.clear_all_tasks()

    assert path.read_bytes() == before
    assert [task.to_dict() for task in store.list_tasks()] == json.loads(before)["tasks"]
    assert list(tmp_path.glob("*.tmp")) == []
