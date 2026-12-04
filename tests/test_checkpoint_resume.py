"""Existing checkpoint backups must survive restarting the process."""
from types import SimpleNamespace

from checkpoint import store


def test_resumed_session_does_not_replace_previous_snapshot(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "_checkpoints_root", lambda: tmp_path / "checkpoints")
    monkeypatch.setattr(store, "_file_versions", {})
    source = tmp_path / "document.txt"
    source.write_text("before first turn", encoding="utf-8")
    first_backup = store.track_file_edit("session", str(source))
    source.write_text("first turn", encoding="utf-8")
    first = store.make_snapshot(
        "session", SimpleNamespace(), {}, "first", {str(source): first_backup}
    )

    # A fresh process loses its in-memory counters but resumes this session.
    store.reset_file_versions()
    second_backup = store.track_file_edit("session", str(source))
    source.write_text("second turn", encoding="utf-8")
    store.make_snapshot(
        "session", SimpleNamespace(), {}, "second", {str(source): second_backup}
    )

    store.rewind_files("session", first.id)
    assert source.read_text(encoding="utf-8") == "first turn"
    original = store._backups_dir("session") / first_backup
    assert original.read_text(encoding="utf-8") == "before first turn"
