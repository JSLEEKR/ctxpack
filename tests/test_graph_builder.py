"""Tests for dependency graph builder."""

import tempfile
from pathlib import Path

from ctxpack.graph.builder import (
    _detect_language,
    _is_excluded,
    _normalize_lang,
    build_graph,
)

FIXTURES_PY = str(Path(__file__).parent / "fixtures" / "python_project")
FIXTURES_TS = str(Path(__file__).parent / "fixtures" / "ts_project")
FIXTURES_GO = str(Path(__file__).parent / "fixtures" / "go_project")


class TestBuildGraph:
    def test_python_project(self):
        graph = build_graph(FIXTURES_PY, lang_filter="python")
        assert len(graph.nodes) > 0
        assert any("app.py" in p for p in graph.nodes)

    def test_python_imports_resolved(self):
        graph = build_graph(FIXTURES_PY, lang_filter="python")
        app_node = graph.nodes.get("app.py")
        assert app_node is not None
        assert "auth/middleware.py" in app_node.imports

    def test_reverse_edges(self):
        graph = build_graph(FIXTURES_PY, lang_filter="python")
        validators = graph.nodes.get("auth/validators.py")
        if validators:
            assert "auth/middleware.py" in validators.imported_by

    def test_typescript_project(self):
        graph = build_graph(FIXTURES_TS, lang_filter="typescript")
        assert len(graph.nodes) > 0
        assert any("auth.ts" in p for p in graph.nodes)

    def test_go_project(self):
        graph = build_graph(FIXTURES_GO, lang_filter="go")
        assert len(graph.nodes) > 0

    def test_all_languages(self):
        # Build with no filter on go project (only has go files)
        graph = build_graph(FIXTURES_GO)
        assert len(graph.nodes) > 0

    def test_exclude_pattern(self):
        graph = build_graph(FIXTURES_PY, exclude_patterns=["*middleware*"])
        assert not any("middleware" in p for p in graph.nodes)

    def test_invalid_language(self):
        import pytest
        with pytest.raises(ValueError):
            build_graph(FIXTURES_PY, lang_filter="rust")

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            graph = build_graph(tmpdir)
            assert len(graph.nodes) == 0

    def test_graph_has_metadata(self):
        graph = build_graph(FIXTURES_PY, lang_filter="python")
        assert graph.created_at is not None
        for node in graph.nodes.values():
            assert node.size_bytes > 0
            assert node.last_modified is not None


class TestDetectLanguage:
    def test_python(self):
        assert _detect_language(Path("test.py")) == "python"

    def test_typescript(self):
        assert _detect_language(Path("test.ts")) == "typescript"

    def test_javascript(self):
        assert _detect_language(Path("test.js")) == "typescript"

    def test_go(self):
        assert _detect_language(Path("test.go")) == "go"

    def test_unknown(self):
        assert _detect_language(Path("test.rb")) == "unknown"


class TestNormalizeLang:
    def test_py(self):
        assert _normalize_lang("py") == "python"

    def test_ts(self):
        assert _normalize_lang("ts") == "typescript"

    def test_js(self):
        assert _normalize_lang("js") == "typescript"

    def test_golang(self):
        assert _normalize_lang("golang") == "go"

    def test_case_insensitive(self):
        assert _normalize_lang("Python") == "python"


class TestIsExcluded:
    def test_node_modules(self):
        root = Path("/project")
        path = Path("/project/node_modules/foo/index.js")
        assert _is_excluded(path, root, ["node_modules"])

    def test_pycache(self):
        root = Path("/project")
        path = Path("/project/src/__pycache__/foo.pyc")
        assert _is_excluded(path, root, ["__pycache__"])

    def test_not_excluded(self):
        root = Path("/project")
        path = Path("/project/src/main.py")
        assert not _is_excluded(path, root, ["node_modules"])

    def test_glob_pattern(self):
        root = Path("/project")
        path = Path("/project/bundle.min.js")
        assert _is_excluded(path, root, ["*.min.js"])
