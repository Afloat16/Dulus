"""Rewind must undo the first edit even when an older snapshot predates it."""
from types import SimpleNamespace

import pytest

from checkpoint import hooks, store


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    root = tmp_path / "checkpoints"
    root.mkdir()
    monkeypatch.setattr(store, "_checkpoints_root", lambda: root)
    store.reset_file_versions()
    hooks.set_session("test")
    hooks.reset_tracked()
    yield
    hooks.reset_tracked()
    hooks._current_session_id = None


@pytest.mark.parametrize("original", [None, "original"])
def test_first_edit_is_reversible_from_every_earlier_snapshot(tmp_path, original):
    path = tmp_path / "document.txt"
    if original is not None:
        path.write_text(original)
    state = SimpleNamespace(messages=[])
    first = store.make_snapshot("test", state, {}, "initial")
    second = store.make_snapshot("test", state, {}, "conversation only")
    hooks._backup_before_write(str(path))
    path.write_text("after first edit")
    latest = store.make_snapshot("test", state, {}, "edited", hooks.get_tracked_edits())

    for snapshot in (first, second):
        path.write_text("after first edit")
        result = store.rewind_files("test", snapshot.id)
        assert result
        if original is None:
            assert not path.exists()
        else:
            assert path.read_text() == original
    store.rewind_files("test", latest.id)
    assert path.read_text() == "after first edit"


def test_failed_backup_of_existing_file_is_not_marked_as_new(tmp_path, monkeypatch):
    path = tmp_path / "document.txt"
    path.write_text("existing")
    monkeypatch.setattr(store, "track_file_edit", lambda *args: None)

    hooks._backup_before_write(str(path))

    assert str(path) not in hooks.get_tracked_edits()


def test_first_deletion_is_reported_and_reversible(tmp_path):
    path = tmp_path / "document.txt"
    path.write_text("original")
    initial = store.make_snapshot("test", SimpleNamespace(), {}, "initial")
    hooks._backup_before_write(str(path))
    path.unlink()
    store.make_snapshot("test", SimpleNamespace(), {}, "delete", hooks.get_tracked_edits())

    assert store.files_changed_since("test", initial.id) == [str(path)]
    store.rewind_files("test", initial.id)
    assert path.read_text() == "original"


def test_failed_first_backup_is_not_replaced_by_a_later_edit(tmp_path, monkeypatch):
    path = tmp_path / "document.txt"
    path.write_text("original")
    calls = []

    def backup(*args):
        calls.append(args)
        return None if len(calls) == 1 else "later-backup"

    monkeypatch.setattr(store, "track_file_edit", backup)
    hooks._backup_before_write(str(path))
    path.write_text("intermediate edit")
    hooks._backup_before_write(str(path))
    assert len(calls) == 1
    assert str(path) not in hooks.get_tracked_edits()
    hooks.reset_tracked()
    hooks._backup_before_write(str(path))
    assert len(calls) == 2
