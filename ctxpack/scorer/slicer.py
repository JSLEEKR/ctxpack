"""AST-level function/class extraction for large files."""

from __future__ import annotations

import ast
import re
from typing import List, Optional, Tuple


def slice_python_file(
    source: str,
    keywords: List[str],
    max_tokens: int = 5000,
) -> str:
    """Extract relevant functions/classes from a Python file.

    Args:
        source: Full Python source code
        keywords: Keywords to match against
        max_tokens: Maximum tokens for the slice

    Returns:
        Sliced source containing only relevant definitions
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        # If we can't parse, return truncated source
        return _truncate(source, max_tokens)

    lines = source.split("\n")
    segments: List[Tuple[float, str]] = []

    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = node.name.lower()
            score = _keyword_relevance(name, keywords)

            # Also check docstring
            docstring = ast.get_docstring(node)
            if docstring:
                score += _keyword_relevance(docstring.lower(), keywords) * 0.5

            if score > 0:
                start = node.lineno - 1
                end = node.end_lineno if node.end_lineno else start + 1
                segment = "\n".join(lines[start:end])
                segments.append((score, segment))

    if not segments:
        return _truncate(source, max_tokens)

    # Sort by relevance
    segments.sort(key=lambda x: x[0], reverse=True)

    # Build output within budget
    result_parts: List[str] = []
    used = 0
    for score, segment in segments:
        tokens = max(1, len(segment) // 4)
        if used + tokens <= max_tokens:
            result_parts.append(segment)
            used += tokens

    if not result_parts:
        # At least include the most relevant
        result_parts.append(segments[0][1])

    return "\n\n".join(result_parts)


def slice_generic_file(
    source: str,
    keywords: List[str],
    max_tokens: int = 5000,
) -> str:
    """Extract relevant sections from a non-Python file using regex patterns.

    Works for TS/JS and Go files by finding function/type blocks.
    """
    # Find function-like blocks
    block_pattern = re.compile(
        r"^(?:(?:export\s+)?(?:async\s+)?function\s+\w+|"
        r"(?:export\s+)?class\s+\w+|"
        r"(?:export\s+)?(?:const|let)\s+\w+\s*=|"
        r"func\s+(?:\(\w+\s+\*?\w+\)\s+)?\w+\s*\(|"
        r"type\s+\w+\s+(?:struct|interface))"
        r".*",
        re.MULTILINE,
    )

    segments: List[Tuple[float, str]] = []
    lines = source.split("\n")

    for match in block_pattern.finditer(source):
        line_start = source[:match.start()].count("\n")
        # Find the end of the block (next top-level definition or end of file)
        block_end = _find_block_end(lines, line_start)
        block_text = "\n".join(lines[line_start:block_end])

        score = _keyword_relevance(block_text.lower(), keywords)
        if score > 0:
            segments.append((score, block_text))

    if not segments:
        return _truncate(source, max_tokens)

    segments.sort(key=lambda x: x[0], reverse=True)

    result_parts: List[str] = []
    used = 0
    for score, segment in segments:
        tokens = max(1, len(segment) // 4)
        if used + tokens <= max_tokens:
            result_parts.append(segment)
            used += tokens

    if not result_parts and segments:
        result_parts.append(segments[0][1])

    return "\n\n".join(result_parts)


def _find_block_end(lines: List[str], start: int) -> int:
    """Find the end of a code block starting at line number start."""
    brace_count = 0
    started = False

    for i in range(start, min(start + 500, len(lines))):
        line = lines[i]
        brace_count += line.count("{") - line.count("}")
        if "{" in line:
            started = True
        if started and brace_count <= 0:
            return i + 1

    # For Python-style (indentation based)
    if not started:
        indent = len(lines[start]) - len(lines[start].lstrip()) if start < len(lines) else 0
        for i in range(start + 1, min(start + 500, len(lines))):
            if lines[i].strip() == "":
                continue
            current_indent = len(lines[i]) - len(lines[i].lstrip())
            if current_indent <= indent and lines[i].strip():
                return i
        return min(start + 50, len(lines))

    return min(start + 50, len(lines))


def _keyword_relevance(text: str, keywords: List[str]) -> float:
    """Score text relevance to keywords."""
    score = 0.0
    for kw in keywords:
        if kw in text:
            score += 1.0
    return score


def _truncate(source: str, max_tokens: int) -> str:
    """Truncate source to fit within token budget."""
    max_chars = max_tokens * 4
    if len(source) <= max_chars:
        return source
    return source[:max_chars] + "\n# ... (truncated)"
