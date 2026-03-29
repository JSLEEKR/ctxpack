"""Dependency graph construction."""

from __future__ import annotations

import fnmatch
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Set

from ctxpack.graph.models import DependencyGraph, FileNode
from ctxpack.graph import python_parser, ts_parser, go_parser

LANGUAGE_EXTENSIONS = {
    "python": [".py"],
    "typescript": [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"],
    "go": [".go"],
}

DEFAULT_EXCLUDES = [
    "node_modules",
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "dist",
    "build",
    ".ctxpack",
    "vendor",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    "*.min.js",
    "*.bundle.js",
    "*.map",
    "*.pyc",
]


def build_graph(
    root: str,
    lang_filter: Optional[str] = None,
    exclude_patterns: Optional[List[str]] = None,
) -> DependencyGraph:
    """Build a dependency graph for the project at root.

    Args:
        root: Absolute path to project root
        lang_filter: Optional language to limit scanning ("python", "typescript", "go")
        exclude_patterns: Additional glob patterns to exclude

    Returns:
        DependencyGraph with all nodes and edges
    """
    root_path = Path(root).resolve()
    graph = DependencyGraph(
        root=str(root_path),
        created_at=datetime.now(timezone.utc).isoformat(),
    )

    excludes = list(DEFAULT_EXCLUDES)
    if exclude_patterns:
        excludes.extend(exclude_patterns)

    # Determine which extensions to scan
    if lang_filter:
        lang_key = _normalize_lang(lang_filter)
        extensions = LANGUAGE_EXTENSIONS.get(lang_key, [])
        if not extensions:
            raise ValueError(f"Unsupported language: {lang_filter}. Supported: python, typescript, go")
    else:
        extensions = []
        for exts in LANGUAGE_EXTENSIONS.values():
            extensions.extend(exts)

    # Scan files
    source_files = _find_source_files(root_path, extensions, excludes)

    # Parse each file
    for file_path in source_files:
        rel_path = str(file_path.relative_to(root_path)).replace("\\", "/")
        language = _detect_language(file_path)

        try:
            source = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        # Get file metadata
        stat = file_path.stat()
        mtime = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()

        # Parse based on language
        if language == "python":
            imports = python_parser.extract_imports(source, rel_path, str(root_path))
            symbols = python_parser.extract_symbols(source)
            comments = python_parser.extract_comments(source)
        elif language == "typescript":
            imports = ts_parser.extract_imports(source, rel_path, str(root_path))
            symbols = ts_parser.extract_symbols(source)
            comments = ts_parser.extract_comments(source)
        elif language == "go":
            imports = go_parser.extract_imports(source, rel_path, str(root_path))
            symbols = go_parser.extract_symbols(source)
            comments = go_parser.extract_comments(source)
        else:
            continue

        node = FileNode(
            path=rel_path,
            language=language,
            imports=imports,
            symbols=symbols,
            comments=comments,
            size_bytes=stat.st_size,
            last_modified=mtime,
        )
        graph.add_node(node)

    # Build reverse edges (imported_by)
    for path, node in graph.nodes.items():
        for imp in node.imports:
            dep_node = graph.nodes.get(imp)
            if dep_node and path not in dep_node.imported_by:
                dep_node.imported_by.append(path)

    return graph


def _find_source_files(root: Path, extensions: List[str], excludes: List[str]) -> List[Path]:
    """Find all source files, respecting excludes."""
    files: List[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix not in extensions:
            continue
        if _is_excluded(path, root, excludes):
            continue
        files.append(path)
    return sorted(files)


def _is_excluded(path: Path, root: Path, excludes: List[str]) -> bool:
    """Check if a path matches any exclude pattern."""
    rel = str(path.relative_to(root)).replace("\\", "/")
    parts = rel.split("/")

    for pattern in excludes:
        # Check against filename
        if fnmatch.fnmatch(path.name, pattern):
            return True
        # Check against each path component
        for part in parts:
            if fnmatch.fnmatch(part, pattern):
                return True
        # Check against full relative path
        if fnmatch.fnmatch(rel, pattern):
            return True

    return False


def _detect_language(path: Path) -> str:
    """Detect language from file extension."""
    for lang, exts in LANGUAGE_EXTENSIONS.items():
        if path.suffix in exts:
            return lang
    return "unknown"


def _normalize_lang(lang: str) -> str:
    """Normalize language name."""
    mapping = {
        "python": "python",
        "py": "python",
        "typescript": "typescript",
        "ts": "typescript",
        "javascript": "typescript",
        "js": "typescript",
        "go": "go",
        "golang": "go",
    }
    return mapping.get(lang.lower(), lang.lower())
