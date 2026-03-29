"""Output format handlers for context packing."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional


def format_output(
    files: List[Dict],
    project_root: str,
    fmt: str = "plain",
) -> str:
    """Format selected files for output.

    Args:
        files: List of file dicts with 'path', 'score', 'tokens'
        project_root: Absolute path to project root
        fmt: Output format ("plain", "xml", "markdown")

    Returns:
        Formatted string
    """
    fmt = fmt.lower()
    if fmt == "xml":
        return _format_xml(files, project_root)
    elif fmt == "markdown" or fmt == "md":
        return _format_markdown(files, project_root)
    elif fmt == "plain" or fmt == "text":
        return _format_plain(files, project_root)
    else:
        raise ValueError(f"Unsupported format: {fmt}. Use: plain, xml, markdown")


def _format_plain(files: List[Dict], project_root: str) -> str:
    """Format as plain text."""
    parts: List[str] = []
    root = Path(project_root)

    for f in files:
        file_path = root / f["path"]
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            content = "# Error reading file"

        header = f"# File: {f['path']} (score: {f['score']}, tokens: ~{f['tokens']})"
        parts.append(f"{header}\n{content}")

    return "\n\n".join(parts)


def _format_xml(files: List[Dict], project_root: str) -> str:
    """Format as XML tags."""
    parts: List[str] = ['<?xml version="1.0" encoding="UTF-8"?>', "<context>"]
    root = Path(project_root)

    for f in files:
        file_path = root / f["path"]
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            content = "Error reading file"

        # Escape XML special characters
        content = _xml_escape(content)
        parts.append(
            f'  <file path="{_xml_escape(f["path"])}" '
            f'score="{f["score"]}" tokens="{f["tokens"]}">'
        )
        parts.append(f"    <content>{content}</content>")
        parts.append("  </file>")

    parts.append("</context>")
    return "\n".join(parts)


def _format_markdown(files: List[Dict], project_root: str) -> str:
    """Format as markdown."""
    parts: List[str] = ["# Context Pack", ""]
    root = Path(project_root)

    # Summary table
    parts.append("| File | Score | Tokens |")
    parts.append("|------|-------|--------|")
    for f in files:
        parts.append(f"| `{f['path']}` | {f['score']} | ~{f['tokens']} |")
    parts.append("")

    # File contents
    for f in files:
        file_path = root / f["path"]
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            content = "Error reading file"

        lang = _detect_lang_for_fence(f["path"])
        parts.append(f"## {f['path']}")
        parts.append(f"**Relevance:** {f['score']}/100 | **Tokens:** ~{f['tokens']}")
        parts.append(f"```{lang}")
        parts.append(content)
        parts.append("```")
        parts.append("")

    return "\n".join(parts)


def _xml_escape(text: str) -> str:
    """Escape XML special characters."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def _detect_lang_for_fence(path: str) -> str:
    """Detect language for markdown code fence."""
    ext = Path(path).suffix.lower()
    mapping = {
        ".py": "python",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".js": "javascript",
        ".jsx": "javascript",
        ".go": "go",
        ".mjs": "javascript",
        ".cjs": "javascript",
    }
    return mapping.get(ext, "")
