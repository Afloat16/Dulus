"""ClipboardUtils - Advanced clipboard operations for Dulus."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterator, Optional


_LINUX_CLIPBOARDS = (
    ("xclip -selection clipboard", "xclip -selection clipboard -o"),
    ("xsel --clipboard --input", "xsel --clipboard --output"),
    ("wl-copy", "wl-paste"),
)
_CLIPBOARD_TIMEOUT = 5


class ClipboardUtils:
    """Advanced clipboard operations for cross-platform text handling.

    Provides methods to copy text to and paste text from the system
    clipboard, copy file contents, and detect image data in clipboard.
    Automatically detects the correct clipboard tool for the platform.

    Example:
        ClipboardUtils.copy_text("Hello, world!")
        text = ClipboardUtils.paste_text()
        ClipboardUtils.copy_file_content("/path/to/file.txt", line_start=1, line_end=10)
    """

    @staticmethod
    def _get_clipboard_command() -> tuple[Optional[str], Optional[str]]:
        """Get the appropriate clipboard command for the current platform.

        Returns:
            Tuple of (copy_command, paste_command) or (None, None) if
            no suitable clipboard tool is found.
        """
        if sys.platform == "darwin":
            return ("pbcopy", "pbpaste")
        elif sys.platform == "win32":
            return ("clip", None)  # Windows paste is more complex
        else:
            for copy_cmd, paste_cmd in _LINUX_CLIPBOARDS:
                if shutil.which(copy_cmd.split()[0]):
                    return (copy_cmd, paste_cmd)
            return (None, None)

    @staticmethod
    def _candidate_commands() -> Iterator[tuple[str, Optional[str]]]:
        """Try the detected provider first, then other installed Linux backends."""
        copy_cmd, paste_cmd = ClipboardUtils._get_clipboard_command()
        if copy_cmd is None:
            return
        yield copy_cmd, paste_cmd
        if sys.platform not in ("darwin", "win32"):
            for candidate_copy, candidate_paste in _LINUX_CLIPBOARDS:
                if candidate_copy != copy_cmd and shutil.which(candidate_copy.split()[0]):
                    yield candidate_copy, candidate_paste

    @staticmethod
    def copy_text(text: str) -> bool:
        """Copy text to the clipboard. Cross-platform.

        Args:
            text: The text to copy.

        Returns:
            True if the copy succeeded, False otherwise.
        """
        try:
            encoding = "utf-16-le" if sys.platform == "win32" else "utf-8"
            for copy_cmd, _ in ClipboardUtils._candidate_commands():
                try:
                    subprocess.run(
                        copy_cmd.split(), input=text.encode(encoding), check=True,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        timeout=_CLIPBOARD_TIMEOUT,
                    )
                    return True
                except Exception:
                    # Installed X11 tools may have no display on Wayland.
                    continue
        except Exception:
            pass
        return False

    @staticmethod
    def paste_text() -> str:
        """Paste text from the clipboard.

        Returns:
            The clipboard text, or empty string if unavailable.
        """
        try:
            for _, paste_cmd in ClipboardUtils._candidate_commands():
                if paste_cmd is None:
                    continue
                try:
                    result = subprocess.run(
                        paste_cmd.split(), capture_output=True, text=True, check=True,
                        encoding="utf-8", errors="replace", timeout=_CLIPBOARD_TIMEOUT,
                    )
                    return result.stdout
                except Exception:
                    continue
        except Exception:
            pass
        return ""

    @staticmethod
    def copy_file_content(
        file_path: str, line_start: int = 1, line_end: Optional[int] = None
    ) -> bool:
        """Copy a range of lines from a file to the clipboard.

        Args:
            file_path: Path to the file to read.
            line_start: First line to copy (1-indexed).
            line_end: Last line to copy (1-indexed), or None for all remaining.

        Returns:
            True if the file was read and copied successfully.
        """
        try:
            path = Path(file_path)
            if not path.exists():
                return False

            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()

            start = max(0, line_start - 1)
            end = line_end if line_end else len(lines)
            content = "".join(lines[start:end])

            return ClipboardUtils.copy_text(content)
        except Exception:
            return False

    @staticmethod
    def is_image_in_clipboard() -> bool:
        """Check if the clipboard contains image data.

        Performs a basic signature check on clipboard content.

        Returns:
            True if image data signatures are detected.
        """
        try:
            if sys.platform == "darwin":
                result = subprocess.run(["pbpaste"], capture_output=True)
                # Check for common image format signatures
                header = result.stdout[:4]
                return header in (b"\x89PNG", b"\xff\xd8\xff", b"GIF8")
            return False
        except Exception:
            return False


# ── Module-level convenience functions ──────────────────────────────────────


def copy_to_clipboard(text: str) -> bool:
    """Copy text to the clipboard. Convenience wrapper.

    Args:
        text: The text to copy.

    Returns:
        True if the copy succeeded.
    """
    return ClipboardUtils.copy_text(text)


def paste_from_clipboard() -> str:
    """Paste text from the clipboard. Convenience wrapper.

    Returns:
        The clipboard text, or empty string.
    """
    return ClipboardUtils.paste_text()
