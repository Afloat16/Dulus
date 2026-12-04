"""Unicode memory titles must not overwrite unrelated notes."""
from pathlib import Path

import pytest

from memory import store


@pytest.fixture(autouse=True)
def isolated_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "get_memory_dir", lambda scope="user": tmp_path)
    monkeypatch.setattr(store, "get_memory_read_dirs", lambda scope="user": [tmp_path])
    return tmp_path


@pytest.mark.parametrize("names", [("工作偏好", "项目约定"), ("项目A", "计划A"), ("🚀", "🎯")])
def test_unicode_titles_have_independent_files_and_deletion(names):
    first = store.MemoryEntry(names[0], "", "user", "first note")
    second = store.MemoryEntry(names[1], "", "user", "second note")
    store.save_memory(first)
    assert store.check_conflict(second) is None
    store.save_memory(second)

    assert first.file_path != second.file_path
    assert {entry.content for entry in store.load_entries()} == {"first note", "second note"}
    store.delete_memory(names[0])
    assert [entry.name for entry in store.load_entries()] == [names[1]]


def test_existing_legacy_unicode_file_remains_editable(isolated_memory):
    legacy = isolated_memory / ".md"
    legacy.write_text("---\nname: 工作偏好\ntype: user\n---\nold content\n")
    updated = store.MemoryEntry("工作偏好", "", "user", "new content")
    assert store.check_conflict(updated)["existing_content"] == "old content"
    store.save_memory(updated)
    assert [entry.content for entry in store.load_entries()] == ["new content"]
    store.delete_memory(updated.name)
    assert not legacy.exists()
    assert not Path(updated.file_path).exists()


@pytest.mark.parametrize("name", ["", "   "])
def test_empty_names_cannot_create_hidden_memory_files(name):
    with pytest.raises(ValueError, match="name"):
        store.save_memory(store.MemoryEntry(name, "", "user", "content"))
