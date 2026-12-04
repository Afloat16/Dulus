"""Installed clipboard tools can fail when their display server is unavailable."""

import os
import sys

import pytest

from dulus_tools.clipboard_utils import ClipboardUtils


@pytest.fixture
def clipboard_programs(tmp_path, monkeypatch):
    if sys.platform != "linux":
        pytest.skip("exercises Linux clipboard backend discovery")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    copied = tmp_path / "copied.txt"
    programs = {
        "xclip": "import sys; print('unusable display output'); sys.exit(1)",
        "xsel": "import sys; sys.exit(1)",
        "wl-copy": (
            "import sys; from pathlib import Path; "
            f"Path({str(copied)!r}).write_bytes(sys.stdin.buffer.read())"
        ),
        "wl-paste": "import sys; sys.stdout.buffer.write('你好 clipboard\\n'.encode('utf-8'))",
    }
    for name, program in programs.items():
        path = bin_dir / name
        path.write_text(f"#!{sys.executable}\n{program}\n", encoding="utf-8")
        path.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir) + os.pathsep + os.defpath)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    return copied


def test_copy_falls_back_after_installed_xclip_fails(clipboard_programs):
    assert ClipboardUtils.copy_text("你好 clipboard")
    assert clipboard_programs.read_text(encoding="utf-8") == "你好 clipboard"


def test_paste_ignores_output_from_failed_backend(clipboard_programs):
    assert ClipboardUtils.paste_text() == "你好 clipboard\n"
