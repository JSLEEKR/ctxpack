"""Tests for graph data models."""

import json

from ctxpack.graph.models import DependencyGraph, FileNode, Symbol


class TestSymbol:
    def test_create_symbol(self):
        s = Symbol(name="foo", kind="function", line=10)
        assert s.name == "foo"
        assert s.kind == "function"
        assert s.line == 10

    def test_symbol_defaults(self):
        s = Symbol(name="bar", kind="class")
        assert s.line == 0


class TestFileNode:
    def test_create_node(self):
        node = FileNode(path="src/main.py", language="python")
        assert node.path == "src/main.py"
        assert node.language == "python"
        assert node.imports == []
        assert node.symbols == []

    def test_token_estimate(self):
        node = FileNode(path="test.py", language="python", size_bytes=400)
        assert node.token_estimate() == 100

    def test_token_estimate_minimum(self):
        node = FileNode(path="test.py", language="python", size_bytes=0)
        assert node.token_estimate() == 1

    def test_to_dict(self):
        node = FileNode(
            path="src/main.py",
            language="python",
            imports=["src/utils.py"],
            symbols=[Symbol(name="main", kind="function", line=1)],
            size_bytes=100,
        )
        d = node.to_dict()
        assert d["path"] == "src/main.py"
        assert d["imports"] == ["src/utils.py"]
        assert len(d["symbols"]) == 1
        assert d["symbols"][0]["name"] == "main"

    def test_from_dict(self):
        data = {
            "path": "src/main.py",
            "language": "python",
            "imports": ["src/utils.py"],
            "symbols": [{"name": "main", "kind": "function", "line": 1}],
            "size_bytes": 100,
        }
        node = FileNode.from_dict(data)
        assert node.path == "src/main.py"
        assert len(node.symbols) == 1
        assert node.symbols[0].name == "main"

    def test_roundtrip(self):
        node = FileNode(
            path="x.py",
            language="python",
            imports=["y.py"],
            imported_by=["z.py"],
            symbols=[Symbol("A", "class", 5)],
            comments=["hello"],
            size_bytes=200,
            last_modified="2026-01-01T00:00:00+00:00",
        )
        restored = FileNode.from_dict(node.to_dict())
        assert restored.path == node.path
        assert restored.imports == node.imports
        assert restored.imported_by == node.imported_by
        assert restored.size_bytes == node.size_bytes


class TestDependencyGraph:
    def test_create_empty(self):
        g = DependencyGraph(root="/project")
        assert g.root == "/project"
        assert len(g.nodes) == 0

    def test_add_node(self):
        g = DependencyGraph(root="/project")
        node = FileNode(path="main.py", language="python")
        g.add_node(node)
        assert "main.py" in g.nodes

    def test_get_node(self):
        g = DependencyGraph(root="/project")
        node = FileNode(path="main.py", language="python")
        g.add_node(node)
        assert g.get_node("main.py") is node
        assert g.get_node("missing.py") is None

    def test_get_dependents(self):
        g = DependencyGraph(root="/project")
        a = FileNode(path="a.py", language="python", imports=["b.py"])
        b = FileNode(path="b.py", language="python", imported_by=["a.py"])
        g.add_node(a)
        g.add_node(b)
        deps = g.get_dependents("b.py")
        assert "a.py" in deps

    def test_get_dependencies(self):
        g = DependencyGraph(root="/project")
        a = FileNode(path="a.py", language="python", imports=["b.py"])
        b = FileNode(path="b.py", language="python")
        g.add_node(a)
        g.add_node(b)
        deps = g.get_dependencies("a.py")
        assert "b.py" in deps

    def test_get_dependents_depth(self):
        g = DependencyGraph(root="/project")
        a = FileNode(path="a.py", language="python", imported_by=["b.py"])
        b = FileNode(path="b.py", language="python", imports=["a.py"], imported_by=["c.py"])
        c = FileNode(path="c.py", language="python", imports=["b.py"])
        g.add_node(a)
        g.add_node(b)
        g.add_node(c)
        deps = g.get_dependents("a.py", depth=2)
        assert "b.py" in deps
        assert "c.py" in deps

    def test_get_stats(self):
        g = DependencyGraph(root="/project")
        g.add_node(FileNode(path="a.py", language="python", imports=["b.py"]))
        g.add_node(FileNode(path="b.py", language="python"))
        g.add_node(FileNode(path="c.ts", language="typescript"))
        stats = g.get_stats()
        assert stats["file_count"] == 3
        assert stats["edge_count"] == 1
        assert stats["languages"]["python"] == 2
        assert stats["languages"]["typescript"] == 1

    def test_json_roundtrip(self):
        g = DependencyGraph(root="/project", created_at="2026-01-01T00:00:00+00:00")
        g.add_node(FileNode(path="a.py", language="python", imports=["b.py"], size_bytes=100))
        g.add_node(FileNode(path="b.py", language="python", imported_by=["a.py"]))

        json_str = g.to_json()
        restored = DependencyGraph.from_json(json_str)
        assert restored.root == g.root
        assert len(restored.nodes) == 2
        assert restored.nodes["a.py"].imports == ["b.py"]

    def test_to_dict(self):
        g = DependencyGraph(root="/project")
        g.add_node(FileNode(path="x.py", language="python"))
        d = g.to_dict()
        assert d["root"] == "/project"
        assert "x.py" in d["nodes"]
