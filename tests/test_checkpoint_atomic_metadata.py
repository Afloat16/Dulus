"""Failed snapshot commits preserve the previous complete checkpoint list."""
from types import SimpleNamespace

import pytest

import config
from checkpoint import store


@pytest.mark.parametrize("failure", ["replace", "mkdir"])
def test_failed_metadata_commit_keeps_previous_snapshot(tmp_path, monkeypatch, failure):
    monkeypatch.setattr(store, "_checkpoints_root", lambda: tmp_path / "checkpoints")
    initial = store.make_snapshot("test", SimpleNamespace(), {}, "saved")
    path = store._snapshots_file("test")
    saved = path.read_bytes()

    if failure == "replace":
        def fail_replace(*args):
            raise OSError("simulated full disk")

        monkeypatch.setattr(config.os, "replace", fail_replace)
    else:
        monkeypatch.setattr(store, "_safe_mkdir", lambda path: False)

    result = store.make_snapshot("test", SimpleNamespace(), {}, "not saved")

    assert result is None
    assert path.read_bytes() == saved
    assert [item["id"] for item in store.list_snapshots("test")] == [initial.id]
    assert list(path.parent.glob("*.tmp")) == []
