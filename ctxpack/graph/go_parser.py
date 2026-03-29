"""Go import and symbol extraction."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from ctxpack.graph.models import Symbol

# Go import patterns
SINGLE_IMPORT = re.compile(r'import\s+"([^"]+)"')
MULTI_IMPORT = re.compile(r"import\s*\((.*?)\)", re.DOTALL)
IMPORT_LINE = re.compile(r'(?:\w+\s+)?"([^"]+)"')

# Go symbol patterns
FUNC_PATTERN = re.compile(r"^func\s+(\w+)\s*\(", re.MULTILINE)
METHOD_PATTERN = re.compile(r"^func\s+\(\w+\s+\*?(\w+)\)\s+(\w+)\s*\(", re.MULTILINE)
TYPE_PATTERN = re.compile(r"^type\s+(\w+)\s+(?:struct|interface)", re.MULTILINE)
CONST_PATTERN = re.compile(r"^(?:var|const)\s+(\w+)\s+", re.MULTILINE)


def extract_imports(source: str, file_path: str, project_root: str) -> List[str]:
    """Extract import paths from Go source.

    For Go, we track imports within the same project by matching
    package directories.
    """
    imports: List[str] = []
    raw_imports = _extract_raw_imports(source)

    root = Path(project_root)
    # Try to find go.mod for module path
    module_path = _get_module_path(project_root)

    for imp in raw_imports:
        if module_path and imp.startswith(module_path):
            # Internal import
            relative = imp[len(module_path):].lstrip("/")
            # Find Go files in that package directory
            pkg_dir = root / relative
            if pkg_dir.is_dir():
                for go_file in sorted(pkg_dir.glob("*.go")):
                    if not go_file.name.endswith("_test.go"):
                        rel = str(go_file.relative_to(root)).replace("\\", "/")
                        imports.append(rel)

    return list(set(imports))


def _extract_raw_imports(source: str) -> List[str]:
    """Extract raw import paths from Go source."""
    imports: List[str] = []

    # Single import
    for match in SINGLE_IMPORT.finditer(source):
        imports.append(match.group(1))

    # Multi import block
    for block_match in MULTI_IMPORT.finditer(source):
        block = block_match.group(1)
        for match in IMPORT_LINE.finditer(block):
            imports.append(match.group(1))

    return imports


def _get_module_path(project_root: str) -> str | None:
    """Read module path from go.mod."""
    go_mod = Path(project_root) / "go.mod"
    if not go_mod.exists():
        return None
    try:
        content = go_mod.read_text(encoding="utf-8")
        match = re.search(r"^module\s+(\S+)", content, re.MULTILINE)
        if match:
            return match.group(1)
    except (OSError, UnicodeDecodeError):
        pass
    return None


def extract_symbols(source: str) -> List[Symbol]:
    """Extract exported symbols from Go source (capitalized = exported)."""
    symbols: List[Symbol] = []
    lines = source.split("\n")

    for i, line in enumerate(lines, 1):
        for match in FUNC_PATTERN.finditer(line):
            name = match.group(1)
            if name[0].isupper():
                symbols.append(Symbol(name=name, kind="function", line=i))
        for match in METHOD_PATTERN.finditer(line):
            type_name = match.group(1)
            method_name = match.group(2)
            if method_name[0].isupper():
                symbols.append(Symbol(name=f"{type_name}.{method_name}", kind="function", line=i))
        for match in TYPE_PATTERN.finditer(line):
            name = match.group(1)
            if name[0].isupper():
                symbols.append(Symbol(name=name, kind="class", line=i))

    return symbols


def extract_comments(source: str) -> List[str]:
    """Extract comments from Go source."""
    comments: List[str] = []

    for line in source.split("\n"):
        stripped = line.strip()
        if stripped.startswith("//"):
            comments.append(stripped[2:].strip())

    # Block comments
    block_pattern = re.compile(r"/\*(.*?)\*/", re.DOTALL)
    for match in block_pattern.finditer(source):
        text = match.group(1).strip()
        if text:
            comments.append(text)

    return comments
