"""End-of-turn copies obey the same disk limits as pre-edit backups."""
from types import SimpleNamespace

import pytest

from checkpoint import store


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    root = tmp_path / "checkpoints"
    root.mkdir()
    monkeypatch.setattr(store, "_checkpoints_root", lambda: root)
    monkeypatch.setattr(store, "_free_bytes", lambda path: 2**30)
    store.reset_file_versions()
    return root


def test_postturn_copy_is_skipped_below_free_space_floor(tmp_path, monkeypatch):
    target = tmp_path / "edited.txt"
    target.write_text("edited")
    monkeypatch.setattr(store, "_free_bytes", lambda path: 0)

    snapshot = store.make_snapshot("test", SimpleNamespace(), {}, "edit", {str(target): None})

    assert snapshot is None
    assert list(store._backups_dir("test").iterdir()) == []
    assert store.list_snapshots("test") == []


@pytest.mark.parametrize("phase", ["before", "after"])
def test_backup_size_must_fit_remaining_store_budget(tmp_path, monkeypatch, phase):
    target = tmp_path / "edited.txt"
    target.write_bytes(b"x" * 32)
    monkeypatch.setattr(store, "_MAX_STORE_BYTES", 16)

    if phase == "before":
        result = store.track_file_edit("test", str(target))
    else:
        result = store.make_snapshot("test", SimpleNamespace(), {}, "edit", {str(target): None})

    assert result is None
    assert list(store._backups_dir("test").iterdir()) == []


def test_budget_pressure_never_evicts_the_session_being_saved(tmp_path, monkeypatch):
    first = store.make_snapshot("test", SimpleNamespace(), {}, "initial")
    metadata = store._snapshots_file("test")
    saved = metadata.read_bytes()
    target = tmp_path / "edited.txt"
    target.write_text("edited")
    monkeypatch.setattr(store, "_MAX_STORE_BYTES", 1)

    result = store.make_snapshot("test", SimpleNamespace(), {}, "edit", {str(target): None})

    assert result is None
    assert metadata.read_bytes() == saved
    assert store.get_snapshot("test", first.id) is not None
