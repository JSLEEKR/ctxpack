"""Data models for dependency graph."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set


@dataclass
class Symbol:
    """An exported symbol (function, class, variable)."""

    name: str
    kind: str  # "function", "class", "variable"
    line: int = 0


@dataclass
class FileNode:
    """A file in the dependency graph."""

    path: str  # relative to project root
    language: str  # "python", "typescript", "go"
    imports: List[str] = field(default_factory=list)  # files this imports
    imported_by: List[str] = field(default_factory=list)  # files that import this
    symbols: List[Symbol] = field(default_factory=list)
    comments: List[str] = field(default_factory=list)
    size_bytes: int = 0
    last_modified: Optional[str] = None  # ISO format

    def token_estimate(self) -> int:
        """Estimate token count (chars / 4)."""
        return max(1, self.size_bytes // 4)

    def to_dict(self) -> dict:
        """Serialize to dict."""
        return {
            "path": self.path,
            "language": self.language,
            "imports": self.imports,
            "imported_by": self.imported_by,
            "symbols": [{"name": s.name, "kind": s.kind, "line": s.line} for s in self.symbols],
            "comments": self.comments,
            "size_bytes": self.size_bytes,
            "last_modified": self.last_modified,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FileNode":
        """Deserialize from dict."""
        symbols = [Symbol(**s) for s in data.get("symbols", [])]
        node = cls(
            path=data["path"],
            language=data["language"],
            imports=data.get("imports", []),
            imported_by=data.get("imported_by", []),
            symbols=symbols,
            comments=data.get("comments", []),
            size_bytes=data.get("size_bytes", 0),
            last_modified=data.get("last_modified"),
        )
        return node


@dataclass
class DependencyGraph:
    """The full dependency graph of a project."""

    root: str  # absolute path to project root
    nodes: Dict[str, FileNode] = field(default_factory=dict)
    created_at: Optional[str] = None

    def add_node(self, node: FileNode) -> None:
        """Add a file node to the graph."""
        self.nodes[node.path] = node

    def get_node(self, path: str) -> Optional[FileNode]:
        """Get a node by relative path."""
        return self.nodes.get(path)

    def get_dependents(self, path: str, depth: int = 1) -> Set[str]:
        """Get files that depend on the given file, up to depth levels."""
        result: Set[str] = set()
        frontier = {path}
        for _ in range(depth):
            next_frontier: Set[str] = set()
            for p in frontier:
                node = self.nodes.get(p)
                if node:
                    for dep in node.imported_by:
                        if dep not in result and dep != path:
                            result.add(dep)
                            next_frontier.add(dep)
            frontier = next_frontier
        return result

    def get_dependencies(self, path: str, depth: int = 1) -> Set[str]:
        """Get files that the given file depends on, up to depth levels."""
        result: Set[str] = set()
        frontier = {path}
        for _ in range(depth):
            next_frontier: Set[str] = set()
            for p in frontier:
                node = self.nodes.get(p)
                if node:
                    for dep in node.imports:
                        if dep not in result and dep != path:
                            result.add(dep)
                            next_frontier.add(dep)
            frontier = next_frontier
        return result

    def get_stats(self) -> dict:
        """Get graph statistics."""
        lang_counts: Dict[str, int] = {}
        total_edges = 0
        for node in self.nodes.values():
            lang_counts[node.language] = lang_counts.get(node.language, 0) + 1
            total_edges += len(node.imports)
        return {
            "file_count": len(self.nodes),
            "edge_count": total_edges,
            "languages": lang_counts,
        }

    def to_dict(self) -> dict:
        """Serialize the graph."""
        return {
            "root": self.root,
            "created_at": self.created_at,
            "nodes": {k: v.to_dict() for k, v in self.nodes.items()},
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DependencyGraph":
        """Deserialize the graph."""
        graph = cls(root=data["root"], created_at=data.get("created_at"))
        for key, node_data in data.get("nodes", {}).items():
            graph.nodes[key] = FileNode.from_dict(node_data)
        return graph

    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    @classmethod
    def from_json(cls, json_str: str) -> "DependencyGraph":
        """Deserialize from JSON string."""
        return cls.from_dict(json.loads(json_str))
