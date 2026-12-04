"""Dependency updates must not leave permanently blocked or cyclic task plans."""
import pytest

import task.store as store


@pytest.fixture
def plan(tmp_path, monkeypatch):
    path = tmp_path / "tasks.json"
    monkeypatch.setattr(store, "_tasks_file", lambda: path)
    monkeypatch.setattr(store, "_tasks", {})
    monkeypatch.setattr(store, "_loaded", False)
    tasks = [store.create_task(name, "") for name in ("A", "B", "C")]
    return path, tasks


@pytest.mark.parametrize("dependency", ["missing", "self", "cycle", "batch-cycle"])
def test_rejects_invalid_graph_without_partial_changes(plan, dependency):
    path, (a, b, c) = plan
    store.update_task(a.id, add_blocks=[b.id])
    store.update_task(b.id, add_blocks=[c.id])
    before = path.read_bytes()
    options = {
        "missing": {"add_blocks": ["999"]},
        "self": {"add_blocked_by": [c.id]},
        "cycle": {"add_blocks": [a.id]},
        "batch-cycle": {"add_blocks": [a.id], "add_blocked_by": [a.id]},
    }[dependency]
    with pytest.raises(ValueError, match="dependency"):
        store.update_task(c.id, subject="must not change", **options)
    assert path.read_bytes() == before
    assert store.get_task(c.id).subject == "C"


def test_normalizes_and_deduplicates_dependency_ids(plan):
    _, (a, b, _) = plan
    task, _ = store.update_task(a.id, add_blocks=[b.id, b.id, int(b.id)])
    assert task.blocks == [b.id]
    assert store.get_task(b.id).blocked_by == [a.id]


def test_tool_reports_dependency_errors_without_mutating(plan):
    from task.tools import _task_update

    path, (a, _, _) = plan
    before = path.read_bytes()
    assert _task_update(a.id, add_blocks=[a.id]).startswith("Error: ")
    assert path.read_bytes() == before
