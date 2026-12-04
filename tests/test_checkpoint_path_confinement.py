"""Checkpoint names must never route reads or deletion outside their store."""
from types import SimpleNamespace

import pytest

from checkpoint import store
from checkpoint.types import FileBackup


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    root = tmp_path / "checkpoints"
    root.mkdir()
    monkeypatch.setattr(store, "_checkpoints_root", lambda: root)
    store.reset_file_versions()
    return root


@pytest.mark.parametrize("name", ["", ".", "..", "../outside", "nested/session", "nested\\session"])
def test_session_ids_must_be_single_components(name):
    with pytest.raises(ValueError, match="checkpoint"):
        store._session_dir(name)


def test_session_directory_cannot_follow_an_external_symlink(tmp_path, isolated_store):
    outside = tmp_path / "outside"
    outside.mkdir()
    (isolated_store / "alias").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="checkpoint"):
        store.list_snapshots("alias")
    assert not (outside / "snapshots.json").exists()


@pytest.mark.parametrize("reference_kind", ["relative", "absolute", "symlink"])
def test_restore_rejects_backup_references_outside_backups(tmp_path, reference_kind):
    outside = tmp_path / "outside.txt"
    outside.write_text("unrelated content")
    target = tmp_path / "target.txt"
    target.write_text("current content")
    snapshot = store.make_snapshot("safe", SimpleNamespace(), {}, "initial")
    backup_dir = store._backups_dir("safe")
    if reference_kind == "relative":
        reference = "../../../outside.txt"
    elif reference_kind == "absolute":
        reference = str(outside)
    else:
        (backup_dir / "alias").symlink_to(outside)
        reference = "alias"
    snapshot.file_backups[str(target)] = FileBackup(reference, 1, "")
    store._save_snapshots("safe", [snapshot])

    result = store.rewind_files("safe", snapshot.id)

    assert target.read_text() == "current content"
    assert any("error restoring" in message for message in result)
