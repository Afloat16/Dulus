"""Deleting a task must not leave other tasks permanently blocked."""
import task.store as store


def test_deletion_removes_both_dependency_directions(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "_tasks", {})
    monkeypatch.setattr(store, "_loaded", False)
    monkeypatch.setattr(store, "_tasks_file", lambda: tmp_path / "tasks.json")
    before = store.create_task("Before", "")
    removed = store.create_task("Removed", "")
    after = store.create_task("After", "")
    store.update_task(removed.id, add_blocked_by=[before.id], add_blocks=[after.id])

    assert store.delete_task(removed.id)
    assert store.get_task(before.id).blocks == []
    assert store.get_task(after.id).blocked_by == []

    store.reload_from_disk()
    assert store.get_task(before.id).blocks == []
    assert store.get_task(after.id).blocked_by == []
