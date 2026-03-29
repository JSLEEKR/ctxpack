"""Clipboard integration for context output."""

from __future__ import annotations

from typing import Optional


def copy_to_clipboard(text: str) -> bool:
    """Copy text to system clipboard.

    Returns True if successful, False if pyperclip not available.
    """
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except ImportError:
        return False
    except Exception:
        return False


def is_clipboard_available() -> bool:
    """Check if clipboard functionality is available."""
    try:
        import pyperclip
        return True
    except ImportError:
        return False
