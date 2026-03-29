"""TypeScript/JavaScript import and symbol extraction."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from ctxpack.graph.models import Symbol

# Patterns for import/require statements
IMPORT_PATTERNS = [
    # import X from './path'
    re.compile(r"""import\s+(?:[\w{}\s,*]+\s+from\s+)?['"]([^'"]+)['"]"""),
    # require('./path')
    re.compile(r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)"""),
    # export ... from './path'
    re.compile(r"""export\s+(?:[\w{}\s,*]+\s+from\s+)['"]([^'"]+)['"]"""),
    # dynamic import
    re.compile(r"""import\s*\(\s*['"]([^'"]+)['"]\s*\)"""),
]

# Patterns for symbol extraction
FUNCTION_PATTERN = re.compile(
    r"""(?:export\s+)?(?:async\s+)?function\s+(\w+)"""
)
CLASS_PATTERN = re.compile(
    r"""(?:export\s+)?class\s+(\w+)"""
)
CONST_EXPORT_PATTERN = re.compile(
    r"""export\s+(?:const|let|var)\s+(\w+)"""
)
DEFAULT_EXPORT_PATTERN = re.compile(
    r"""export\s+default\s+(?:class|function)\s+(\w+)"""
)
ARROW_EXPORT_PATTERN = re.compile(
    r"""export\s+const\s+(\w+)\s*=\s*(?:\(|async\s*\()"""
)
INTERFACE_PATTERN = re.compile(
    r"""(?:export\s+)?interface\s+(\w+)"""
)
TYPE_PATTERN = re.compile(
    r"""(?:export\s+)?type\s+(\w+)\s*="""
)

TS_EXTENSIONS = [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]


def extract_imports(source: str, file_path: str, project_root: str) -> List[str]:
    """Extract import paths from TS/JS source."""
    imports: List[str] = []
    file_dir = str(Path(file_path).parent)

    for pattern in IMPORT_PATTERNS:
        for match in pattern.finditer(source):
            raw_path = match.group(1)
            if raw_path.startswith("."):
                resolved = _resolve_ts_path(raw_path, file_dir, project_root)
                if resolved:
                    imports.append(resolved)

    return list(set(imports))


def _resolve_ts_path(import_path: str, file_dir: str, project_root: str) -> str | None:
    """Resolve a relative TS/JS import to a file path."""
    root = Path(project_root)
    base = root / file_dir
    target = (base / import_path).resolve()

    # Try exact path
    if target.exists() and target.is_file():
        try:
            return str(target.relative_to(root)).replace("\\", "/")
        except ValueError:
            return None

    # Try with extensions
    for ext in TS_EXTENSIONS:
        candidate = target.with_suffix(ext)
        if candidate.exists():
            try:
                return str(candidate.relative_to(root)).replace("\\", "/")
            except ValueError:
                return None

    # Try index files
    if target.is_dir():
        for ext in TS_EXTENSIONS:
            index = target / f"index{ext}"
            if index.exists():
                try:
                    return str(index.relative_to(root)).replace("\\", "/")
                except ValueError:
                    return None

    return None


def extract_symbols(source: str) -> List[Symbol]:
    """Extract exported symbols from TS/JS source."""
    symbols: List[Symbol] = []
    lines = source.split("\n")

    for i, line in enumerate(lines, 1):
        for match in FUNCTION_PATTERN.finditer(line):
            symbols.append(Symbol(name=match.group(1), kind="function", line=i))
        for match in CLASS_PATTERN.finditer(line):
            symbols.append(Symbol(name=match.group(1), kind="class", line=i))
        for match in CONST_EXPORT_PATTERN.finditer(line):
            symbols.append(Symbol(name=match.group(1), kind="variable", line=i))
        for match in INTERFACE_PATTERN.finditer(line):
            symbols.append(Symbol(name=match.group(1), kind="class", line=i))
        for match in TYPE_PATTERN.finditer(line):
            symbols.append(Symbol(name=match.group(1), kind="class", line=i))

    # Deduplicate by name
    seen = set()
    unique: List[Symbol] = []
    for s in symbols:
        if s.name not in seen:
            seen.add(s.name)
            unique.append(s)
    return unique


def extract_comments(source: str) -> List[str]:
    """Extract comments from TS/JS source."""
    comments: List[str] = []

    # Single-line comments
    for line in source.split("\n"):
        stripped = line.strip()
        if stripped.startswith("//"):
            comments.append(stripped[2:].strip())

    # Block comments
    block_pattern = re.compile(r"/\*\*?(.*?)\*/", re.DOTALL)
    for match in block_pattern.finditer(source):
        text = match.group(1).strip()
        # Clean up JSDoc-style comments
        cleaned = re.sub(r"\n\s*\*\s*", " ", text).strip()
        if cleaned:
            comments.append(cleaned)

    return comments
