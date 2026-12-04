"""Forks created in the same clock tick must preserve independent histories."""
import asyncio
from pathlib import Path

from dulus_tools.session_fork import SessionFork


def test_same_second_forks_never_overwrite_each_other(tmp_path, monkeypatch):
    session = tmp_path / "original"
    session.mkdir()
    wire = session / "wire.jsonl"
    wire.write_text('{"version": 1}\n', encoding="utf-8")
    monkeypatch.setattr("dulus_tools.session_fork.time.time", lambda: 1234)
    fork = SessionFork(str(session))

    first = asyncio.run(fork.fork())
    wire.write_text('{"version": 2}\n', encoding="utf-8")
    second = asyncio.run(fork.fork())

    assert first != second
    assert (tmp_path / first / "wire.jsonl").read_text() == '{"version": 1}\n'
    assert (tmp_path / second / "wire.jsonl").read_text() == '{"version": 2}\n'


def test_fork_titles_stay_under_sessions_directory(tmp_path):
    session = tmp_path / "original"
    session.mkdir()
    result = asyncio.run(SessionFork(str(session)).fork(title_prefix="../outside/"))
    assert Path(result).name == result
    assert (tmp_path / result).is_dir()
