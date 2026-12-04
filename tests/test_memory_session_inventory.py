"""Session search combines valid copies by payload identity and recency."""
import json

import pytest

from memory import sessions


@pytest.fixture
def session_files(tmp_path, monkeypatch):
    history = tmp_path / "history.json"
    daily = tmp_path / "daily"
    daily.mkdir()
    monkeypatch.setattr(sessions, "SESSION_HIST_FILE", history)
    monkeypatch.setattr(sessions, "DAILY_DIR", daily)
    return history, daily


def session(identifier, date, content):
    return {"session_id": identifier, "saved_at": date,
            "messages": [{"role": "user", "content": content}]}


def write_daily(daily, day, filename, payload):
    directory = daily / day
    directory.mkdir(exist_ok=True)
    (directory / filename).write_text(json.dumps(payload))


def test_duplicate_daily_copies_use_payload_id_and_latest_content(session_files):
    _, daily = session_files
    write_daily(daily, "2026-01-01", "session_010000_custom_session.json",
                session("custom_session", "2026-01-01", "needle old"))
    write_daily(daily, "2026-01-02", "session_020000_custom_session.json",
                session("custom_session", "2026-01-02", "needle newest"))
    results = sessions.search_session_history("needle")
    assert len(results) == 1
    assert results[0]["session_id"] == "custom_session"
    assert results[0]["hits"][0]["snippet"] == "needle newest"


def test_newer_daily_copy_replaces_stale_master_history(session_files):
    history, daily = session_files
    history.write_text(json.dumps({"sessions": [session("same", "2026-01-01", "needle old")]}))
    write_daily(daily, "2026-01-02", "session_020000_same.json",
                session("same", "2026-01-02", "needle newest"))
    results = sessions.search_session_history("needle")
    assert len(results) == 1
    assert results[0]["saved_at"] == "2026-01-02"


def test_malformed_history_rows_do_not_hide_valid_sessions(session_files):
    history, _ = session_files
    history.write_text(json.dumps({"sessions": [None, 42, "bad", {"session_id": []},
        {"session_id": "broken", "messages": "bad"}, session("valid", "2026-01-01", "needle")]}))
    assert [hit["session_id"] for hit in sessions.search_session_history("needle")] == ["valid"]


def test_malformed_daily_records_and_messages_are_skipped(session_files):
    _, daily = session_files
    write_daily(daily, "2026-01-01", "session_010000_bad.json", ["not a session"])
    valid = session("valid", "2026-01-01", "needle")
    valid["messages"] = [None, "bad", 12] + valid["messages"]
    write_daily(daily, "2026-01-01", "session_020000_valid.json", valid)
    assert [hit["session_id"] for hit in sessions.search_session_history("needle")] == ["valid"]


@pytest.mark.parametrize("query, limit", [("   ", 5), ("needle", -1)])
def test_empty_search_or_negative_limit_returns_no_results(session_files, query, limit):
    history, _ = session_files
    history.write_text(json.dumps({"sessions": [session("first", "2026-01-01", "needle text"),
        session("second", "2026-01-02", "needle text")]}))
    assert sessions.search_session_history(query, max_results=limit) == []
