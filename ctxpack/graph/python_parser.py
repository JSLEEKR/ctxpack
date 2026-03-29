"""Python import and symbol extraction."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List, Tuple

from ctxpack.graph.models import Symbol


def extract_imports(source: str, file_path: str, project_root: str) -> List[str]:
    """Extract import paths from Python source, resolving to relative file paths.

    Args:
        source: Python source code
        file_path: Relative path of the file being parsed
        project_root: Absolute path to project root

    Returns:
        List of relative file paths that this file imports
    """
    imports: List[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return imports

    file_dir = str(Path(file_path).parent)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                resolved = _resolve_module(alias.name, file_dir, project_root)
                if resolved:
                    imports.append(resolved)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                level = node.level or 0
                if level > 0:
                    # Relative import
                    resolved = _resolve_relative(node.module, file_dir, level, project_root)
                else:
                    resolved = _resolve_module(node.module, file_dir, project_root)
                if resolved:
                    imports.append(resolved)
            elif node.level and node.level > 0:
                # from . import something
                for alias in node.names:
                    resolved = _resolve_relative(alias.name, file_dir, node.level, project_root)
                    if resolved:
                        imports.append(resolved)

    return list(set(imports))


def _resolve_module(module_name: str, file_dir: str, project_root: str) -> str | None:
    """Resolve a module name to a relative file path."""
    parts = module_name.split(".")
    root = Path(project_root)

    # Try as package (dir/__init__.py)
    pkg_path = root / Path(*parts) / "__init__.py"
    if pkg_path.exists():
        return str(Path(*parts, "__init__.py")).replace("\\", "/")

    # Try as module (.py file)
    mod_path = root / Path(*parts[:-1]) / f"{parts[-1]}.py" if len(parts) > 1 else root / f"{parts[0]}.py"
    if mod_path.exists():
        if len(parts) > 1:
            return str(Path(*parts[:-1], f"{parts[-1]}.py")).replace("\\", "/")
        return f"{parts[0]}.py"

    # Try top-level package
    if len(parts) > 1:
        mod_path2 = root / Path(*parts[:1]) / "__init__.py"
        if mod_path2.exists():
            # Could be importing from a package
            full_mod = root / Path(*parts)
            full_py = root / Path(*parts[:-1]) / f"{parts[-1]}.py"
            if full_py.exists():
                return str(Path(*parts[:-1], f"{parts[-1]}.py")).replace("\\", "/")

    return None


def _resolve_relative(module_name: str, file_dir: str, level: int, project_root: str) -> str | None:
    """Resolve a relative import to a file path."""
    root = Path(project_root)
    base = Path(file_dir)

    # Go up 'level - 1' directories (level 1 = current package)
    for _ in range(level - 1):
        base = base.parent

    parts = module_name.split(".")
    # Try as .py file
    mod_path = root / base / Path(*parts[:-1]) / f"{parts[-1]}.py" if len(parts) > 1 else root / base / f"{parts[0]}.py"
    if mod_path.exists():
        if len(parts) > 1:
            return str(base / Path(*parts[:-1]) / f"{parts[-1]}.py").replace("\\", "/")
        return str(base / f"{parts[0]}.py").replace("\\", "/")

    # Try as package
    pkg_path = root / base / Path(*parts) / "__init__.py"
    if pkg_path.exists():
        return str(base / Path(*parts) / "__init__.py").replace("\\", "/")

    return None


def extract_symbols(source: str) -> List[Symbol]:
    """Extract exported symbols from Python source."""
    symbols: List[Symbol] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return symbols

    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            if not node.name.startswith("_"):
                symbols.append(Symbol(name=node.name, kind="function", line=node.lineno))
        elif isinstance(node, ast.ClassDef):
            symbols.append(Symbol(name=node.name, kind="class", line=node.lineno))
            # Also extract public methods
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if not item.name.startswith("_"):
                        symbols.append(Symbol(name=f"{node.name}.{item.name}", kind="function", line=item.lineno))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and not target.id.startswith("_"):
                    symbols.append(Symbol(name=target.id, kind="variable", line=node.lineno))

    return symbols


def extract_comments(source: str) -> List[str]:
    """Extract comments and docstrings from Python source."""
    comments: List[str] = []

    # Extract # comments
    for line in source.split("\n"):
        stripped = line.strip()
        if stripped.startswith("#"):
            comments.append(stripped[1:].strip())

    # Extract docstrings
    try:
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                docstring = ast.get_docstring(node)
                if docstring:
                    comments.append(docstring)
    except SyntaxError:
        pass

    return comments
