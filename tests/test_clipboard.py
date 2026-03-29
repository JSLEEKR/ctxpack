"""Tests for clipboard integration."""

from ctxpack.output.clipboard import copy_to_clipboard, is_clipboard_available


class TestClipboard:
    def test_clipboard_available_returns_bool(self):
        result = is_clipboard_available()
        assert isinstance(result, bool)

    def test_copy_returns_bool(self):
        result = copy_to_clipboard("test")
        assert isinstance(result, bool)
