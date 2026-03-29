"""Tests for graph caching."""

import tempfile
from pathlib import Path

from ctxpack.cache import clear_cache, has_cache, load_graph, save_graph
from ctxpack.graph.models import DependencyGraph, FileNode


class TestCache:
    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            graph = DependencyGraph(root=tmpdir, created_at="2026-01-01T00:00:00+00:00")
            graph.add_node(FileNode(path="main.py", language="python", size_bytes=100))

            save_graph(graph, tmpdir)
            loaded = load_graph(tmpdir)

            assert loaded is not None
            assert loaded.root == tmpdir
            assert "main.py" in loaded.nodes

    def test_has_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            assert not has_cache(tmpdir)
            graph = DependencyGraph(root=tmpdir)
            save_graph(graph, tmpdir)
            assert has_cache(tmpdir)

    def test_load_no_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = load_graph(tmpdir)
            assert result is None

    def test_clear_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            graph = DependencyGraph(root=tmpdir)
            save_graph(graph, tmpdir)
            assert has_cache(tmpdir)
            assert clear_cache(tmpdir) is True
            assert not has_cache(tmpdir)

    def test_clear_no_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            assert clear_cache(tmpdir) is False

    def test_creates_gitignore(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            graph = DependencyGraph(root=tmpdir)
            save_graph(graph, tmpdir)
            gitignore = Path(tmpdir) / ".ctxpack" / ".gitignore"
            assert gitignore.exists()
            assert "*" in gitignore.read_text(encoding="utf-8")

    def test_corrupt_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir) / ".ctxpack"
            cache_dir.mkdir()
            (cache_dir / "graph.json").write_text("not json", encoding="utf-8")
            result = load_graph(tmpdir)
            assert result is None

    def test_roundtrip_preserves_data(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            graph = DependencyGraph(root=tmpdir, created_at="2026-03-29T00:00:00+00:00")
            graph.add_node(FileNode(
                path="src/app.py",
                language="python",
                imports=["src/utils.py"],
                size_bytes=500,
            ))
            graph.add_node(FileNode(
                path="src/utils.py",
                language="python",
                imported_by=["src/app.py"],
                size_bytes=200,
            ))

            save_graph(graph, tmpdir)
            loaded = load_graph(tmpdir)

            assert loaded.nodes["src/app.py"].imports == ["src/utils.py"]
            assert loaded.nodes["src/utils.py"].imported_by == ["src/app.py"]
