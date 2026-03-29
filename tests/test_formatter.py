"""Tests for output formatter."""

import tempfile
from pathlib import Path

from ctxpack.output.formatter import (
    _detect_lang_for_fence,
    _xml_escape,
    format_output,
)


def _setup_files(tmpdir: str):
    """Create test files and return file info list."""
    p1 = Path(tmpdir) / "src" / "main.py"
    p1.parent.mkdir(parents=True, exist_ok=True)
    p1.write_text("def main():\n    print('hello')\n", encoding="utf-8")

    p2 = Path(tmpdir) / "src" / "utils.py"
    p2.write_text("def helper():\n    return 42\n", encoding="utf-8")

    return [
        {"path": "src/main.py", "score": 90, "tokens": 100},
        {"path": "src/utils.py", "score": 70, "tokens": 50},
    ]


class TestFormatOutput:
    def test_plain(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            files = _setup_files(tmpdir)
            result = format_output(files, tmpdir, "plain")
            assert "# File: src/main.py" in result
            assert "def main():" in result
            assert "score: 90" in result

    def test_xml(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            files = _setup_files(tmpdir)
            result = format_output(files, tmpdir, "xml")
            assert '<?xml version="1.0"' in result
            assert "<context>" in result
            assert 'path="src/main.py"' in result
            assert "</context>" in result

    def test_markdown(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            files = _setup_files(tmpdir)
            result = format_output(files, tmpdir, "markdown")
            assert "# Context Pack" in result
            assert "## src/main.py" in result
            assert "```python" in result
            assert "**Relevance:** 90/100" in result

    def test_invalid_format_raises(self):
        import pytest
        with pytest.raises(ValueError):
            format_output([], "/tmp", "yaml")

    def test_text_alias(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            files = _setup_files(tmpdir)
            result = format_output(files, tmpdir, "text")
            assert "# File:" in result

    def test_md_alias(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            files = _setup_files(tmpdir)
            result = format_output(files, tmpdir, "md")
            assert "# Context Pack" in result

    def test_missing_file_handled(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            files = [{"path": "nonexistent.py", "score": 50, "tokens": 10}]
            result = format_output(files, tmpdir, "plain")
            assert "Error reading file" in result


class TestXmlEscape:
    def test_ampersand(self):
        assert _xml_escape("a & b") == "a &amp; b"

    def test_lt_gt(self):
        assert _xml_escape("<tag>") == "&lt;tag&gt;"

    def test_quotes(self):
        assert _xml_escape('"hello"') == "&quot;hello&quot;"

    def test_no_escape(self):
        assert _xml_escape("hello") == "hello"


class TestDetectLangForFence:
    def test_python(self):
        assert _detect_lang_for_fence("src/main.py") == "python"

    def test_typescript(self):
        assert _detect_lang_for_fence("src/app.ts") == "typescript"

    def test_javascript(self):
        assert _detect_lang_for_fence("src/app.js") == "javascript"

    def test_go(self):
        assert _detect_lang_for_fence("main.go") == "go"

    def test_unknown(self):
        assert _detect_lang_for_fence("data.yaml") == ""
