"""Graph caching to .ctxpack/ directory."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from ctxpack.graph.models import DependencyGraph

CACHE_DIR = ".ctxpack"
GRAPH_FILE = "graph.json"


def save_graph(graph: DependencyGraph, project_root: str) -> Path:
    """Save the dependency graph to cache.

    Args:
        graph: The graph to save
        project_root: Absolute path to project root

    Returns:
        Path to the saved cache file
    """
    cache_dir = Path(project_root) / CACHE_DIR
    cache_dir.mkdir(parents=True, exist_ok=True)

    cache_file = cache_dir / GRAPH_FILE
    cache_file.write_text(graph.to_json(), encoding="utf-8")

    # Write .gitignore for the cache dir
    gitignore = cache_dir / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("*\n", encoding="utf-8")

    return cache_file


def load_graph(project_root: str) -> Optional[DependencyGraph]:
    """Load a cached dependency graph.

    Args:
        project_root: Absolute path to project root

    Returns:
        DependencyGraph if cache exists, None otherwise
    """
    cache_file = Path(project_root) / CACHE_DIR / GRAPH_FILE
    if not cache_file.exists():
        return None

    try:
        content = cache_file.read_text(encoding="utf-8")
        return DependencyGraph.from_json(content)
    except (json.JSONDecodeError, KeyError, OSError):
        return None


def has_cache(project_root: str) -> bool:
    """Check if a graph cache exists."""
    cache_file = Path(project_root) / CACHE_DIR / GRAPH_FILE
    return cache_file.exists()


def clear_cache(project_root: str) -> bool:
    """Clear the graph cache.

    Returns True if cache was cleared, False if no cache existed.
    """
    cache_file = Path(project_root) / CACHE_DIR / GRAPH_FILE
    if cache_file.exists():
        cache_file.unlink()
        return True
    return False
