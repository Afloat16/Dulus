"""Deleting a session uses its payload identity, never filename substrings."""
import json

import pytest

from backend import session_utils as sessions


@pytest.fixture
def session_files(tmp_path, monkeypatch):
    root = tmp_path / "sessions"
    daily = root / "daily"
    day = daily / "2026-01-01"
    day.mkdir(parents=True)
    history = root / "history.json"
    monkeypatch.setattr(sessions, "SESSIONS_DIR", root)
    monkeypatch.setattr(sessions, "DAILY_DIR", daily)
    monkeypatch.setattr(sessions, "SESSION_HIST_FILE", history)
    monkeypatch.setattr(sessions, "_scan_cache", {})
    return root, day, history


def write_session(path, identifier):
    path.write_text(json.dumps({"session_id": identifier, "messages": []}))


def test_substrings_and_mismatched_filenames_do_not_delete_other_sessions(session_files):
    root, day, _ = session_files
    target = day / "session_010000_abc.json"
    other = day / "session_020000_xabcx.json"
    misleading = root / "abc.json"
    write_session(target, "abc")
    write_session(other, "xabcx")
    write_session(misleading, "different")
    assert sessions.delete_session("abc")
    assert not target.exists()
    assert other.exists()
    assert misleading.exists()


def test_latest_and_manual_save_names_are_deleted_by_payload_id(session_files):
    root, day, _ = session_files
    paths = [root / "session_latest.json", root / "my-project.json", day / "custom.json"]
    for path in paths:
        write_session(path, "abc")
        sessions._scan_cache[str(path)] = (0, {})
    assert sessions.delete_session("abc")
    assert all(not path.exists() for path in paths)
    assert sessions._scan_cache == {}


@pytest.mark.parametrize("identifier", ["*", "[ab]"])
def test_glob_characters_are_literal_session_ids(session_files, identifier):
    root, _, _ = session_files
    target = root / "literal.json"
    other = root / "ab.json"
    write_session(target, identifier)
    write_session(other, "unrelated")
    assert sessions.delete_session(identifier)
    assert not target.exists()
    assert other.exists()


def test_malformed_file_with_matching_filename_is_preserved(session_files):
    root, _, _ = session_files
    path = root / "abc.json"
    path.write_text("incomplete session data")
    assert not sessions.delete_session("abc")
    assert path.read_text() == "incomplete session data"


def test_history_removal_preserves_malformed_and_unrelated_rows(session_files):
    _, _, history = session_files
    history.write_text(json.dumps({"sessions": [None, {"session_id": "abc"},
        {"session_id": "abc2"}], "extra": "keep"}))
    assert sessions.delete_session("abc")
    assert json.loads(history.read_text()) == {
        "sessions": [None, {"session_id": "abc2"}], "extra": "keep"
    }


def test_failed_history_commit_preserves_the_previous_file(session_files, monkeypatch):
    _, _, history = session_files
    history.write_text(json.dumps({"sessions": [{"session_id": "abc"}]}))
    before = history.read_bytes()

    def fail_write(*args, **kwargs):
        raise OSError("simulated write failure")

    monkeypatch.setattr(sessions, "atomic_write_text", fail_write)
    assert not sessions.delete_session("abc")
    assert history.read_bytes() == before
