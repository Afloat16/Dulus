"""Canonical directory identities for additional workspace roots."""

from pathlib import Path

from dulus_tools.add_dir_manager import AddDirManager
from dulus_tools.isolate import path_allowed


def test_root_contains_descendants(tmp_path):
    manager = AddDirManager(tmp_path.anchor)
    assert manager.add(str(tmp_path))[0] is False


def test_workspace_symlink_is_already_covered(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(work, target_is_directory=True)
    assert AddDirManager(str(work)).add(str(alias))[0] is False


def test_aliases_deduplicate_and_can_remove_canonical_directory(tmp_path):
    work, extra, alias = (tmp_path / name for name in ("work", "extra", "alias"))
    work.mkdir()
    extra.mkdir()
    alias.symlink_to(extra, target_is_directory=True)
    manager = AddDirManager(str(work))
    assert manager.add(str(alias))[0] is True
    assert manager.list() == [str(extra.resolve())]
    assert manager.add(str(extra))[0] is False
    assert manager.remove(str(extra)) is True
    assert manager.list() == []


def test_retargeting_alias_does_not_expand_isolate_permission(tmp_path):
    work, approved, other = (tmp_path / name for name in ("work", "approved", "other"))
    for directory in (work, approved, other):
        directory.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(approved, target_is_directory=True)
    manager = AddDirManager(str(work))
    assert manager.add(str(alias))[0] is True
    alias.unlink()
    alias.symlink_to(other, target_is_directory=True)
    config = {"isolate": True, "isolate_root": str(work), "_add_dir_manager": manager}
    assert path_allowed(approved / "file.txt", config)
    assert not path_allowed(other / "file.txt", config)


def test_sibling_with_shared_prefix_is_outside(tmp_path):
    work, other = tmp_path / "work", tmp_path / "workspace"
    work.mkdir()
    other.mkdir()
    manager = AddDirManager(str(work))
    assert manager.add(str(other))[0] is True
