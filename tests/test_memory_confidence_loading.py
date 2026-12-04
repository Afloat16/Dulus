"""A handwritten confidence value cannot disable the whole memory store."""
import pytest

from memory import store


@pytest.mark.parametrize("raw, expected", [
    ("high", 1.0), ("", 1.0), ("nan", 1.0), ("inf", 1.0),
    ("-inf", 1.0), ("2", 1.0), ("-1", 0.0), ("0.75", 0.75),
])
def test_invalid_confidence_keeps_other_memories_available(tmp_path, monkeypatch, raw, expected):
    monkeypatch.setattr(store, "get_memory_read_dirs", lambda scope: [tmp_path])
    (tmp_path / "edited.md").write_text(
        f"---\nname: edited\nconfidence: {raw}\n---\nEarlier content\n", encoding="utf-8"
    )
    (tmp_path / "healthy.md").write_text(
        "---\nname: healthy\n---\nKeep this memory\n", encoding="utf-8"
    )

    entries = {entry.name: entry for entry in store.load_entries()}
    assert set(entries) == {"edited", "healthy"}
    assert entries["edited"].confidence == expected
    assert entries["healthy"].confidence == 1.0

    incoming = store.MemoryEntry("edited", "", "user", "Replacement content")
    assert store.check_conflict(incoming)["existing_confidence"] == expected
