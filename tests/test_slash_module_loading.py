"""Exercise commands that load the public dulus_tools package."""

from types import SimpleNamespace

import pytest

import dulus


@pytest.mark.parametrize("command", ["cmd_fork", "cmd_undo", "cmd_add_dir", "cmd_import"])
def test_command_reaches_its_normal_empty_state(command, monkeypatch, tmp_path):
    """The installed package path must work before validating command arguments."""
    monkeypatch.chdir(tmp_path)
    messages = []
    monkeypatch.setattr(dulus, "err", lambda text, **kwargs: messages.append(text))
    monkeypatch.setattr(dulus, "info", lambda text: messages.append(text))
    assert getattr(dulus, command)("", SimpleNamespace(messages=[]), {}) is True
    assert messages


def test_add_directory_command_uses_real_manager(monkeypatch, tmp_path):
    work = tmp_path / "work"
    extra = tmp_path / "extra"
    work.mkdir()
    extra.mkdir()
    monkeypatch.chdir(work)
    config = {}
    assert dulus.cmd_add_dir(str(extra), None, config) is True
    assert config["_add_dir_manager"].list() == [str(extra)]
    assert dulus.cmd_add_dir(f"remove {extra}", None, config) is True
    assert config["_add_dir_manager"].list() == []
