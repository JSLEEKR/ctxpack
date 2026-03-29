"""Click-based CLI for ctxpack."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

import click

from ctxpack import __version__
from ctxpack.cache import clear_cache, has_cache, load_graph, save_graph
from ctxpack.config import Config, load_config
from ctxpack.graph.builder import build_graph
from ctxpack.graph.models import DependencyGraph
from ctxpack.output.clipboard import copy_to_clipboard
from ctxpack.output.formatter import format_output
from ctxpack.scorer.relevance import score_files
from ctxpack.scorer.token_budget import apply_budget, format_token_count


def _validate_positive_int(ctx, param, value):
    """Validate that a value is a positive integer."""
    if value is not None and value <= 0:
        raise click.BadParameter("must be a positive integer")
    return value


def _validate_threshold(ctx, param, value):
    """Validate threshold is between 0 and 100."""
    if value is not None and not (0 <= value <= 100):
        raise click.BadParameter("must be between 0 and 100")
    return value


@click.group()
@click.version_option(version=__version__, prog_name="ctxpack")
def cli():
    """Smart context packing for AI coding agents.

    Selects minimal relevant files from any codebase based on a task description.
    """
    pass


@cli.command()
@click.option("--lang", type=str, default=None, help="Only scan specific language (python, typescript, go)")
@click.option("--exclude", type=str, multiple=True, help="Glob patterns to exclude")
@click.option("--root", type=click.Path(exists=True), default=".", help="Project root directory")
def init(lang: Optional[str], exclude: tuple, root: str):
    """Scan codebase and build dependency graph."""
    root_path = str(Path(root).resolve())
    exclude_list = list(exclude) if exclude else None

    click.echo(f"Scanning {root_path}...")
    try:
        graph = build_graph(root_path, lang_filter=lang, exclude_patterns=exclude_list)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    cache_path = save_graph(graph, root_path)
    stats = graph.get_stats()

    click.echo(f"Graph built: {stats['file_count']} files, {stats['edge_count']} edges")
    for lang_name, count in sorted(stats["languages"].items()):
        click.echo(f"  {lang_name}: {count} files")
    click.echo(f"Cached to {cache_path}")


@cli.command()
@click.argument("task")
@click.option("--budget", type=int, default=None, callback=_validate_positive_int, help="Token budget (default: 100000)")
@click.option("--format", "fmt", type=click.Choice(["plain", "xml", "markdown"]), default=None, help="Output format")
@click.option("--output", "-o", type=click.Path(), default=None, help="Write output to file")
@click.option("--threshold", type=float, default=None, callback=_validate_threshold, help="Minimum relevance score (0-100)")
@click.option("--clipboard", is_flag=True, help="Copy output to clipboard")
@click.option("--root", type=click.Path(exists=True), default=".", help="Project root directory")
def pack(task: str, budget: Optional[int], fmt: Optional[str], output: Optional[str],
         threshold: Optional[float], clipboard: bool, root: str):
    """Select and output relevant files for a task."""
    root_path = str(Path(root).resolve())
    config = load_config(root_path)

    # CLI options override config
    actual_budget = budget if budget is not None else config.budget
    actual_format = fmt if fmt is not None else config.format
    actual_threshold = threshold if threshold is not None else config.threshold

    # Load or build graph
    graph = _ensure_graph(root_path)

    # Score files
    scored = score_files(graph, task, threshold=actual_threshold)
    if not scored:
        click.echo("No relevant files found for the given task.", err=True)
        sys.exit(1)

    # Apply budget
    selected = apply_budget(scored, actual_budget)
    if not selected:
        click.echo("No files fit within the token budget.", err=True)
        sys.exit(1)

    # Format output
    result = format_output(selected, root_path, actual_format)

    # Summary
    total_tokens = sum(f["tokens"] for f in selected)
    click.echo(
        f"Selected {len(selected)}/{len(scored)} files "
        f"({format_token_count(total_tokens)} tokens, budget: {format_token_count(actual_budget)})",
        err=True,
    )

    if output:
        output_path = Path(output)
        output_path.write_text(result, encoding="utf-8")
        click.echo(f"Written to {output_path}", err=True)
    elif clipboard:
        if copy_to_clipboard(result):
            click.echo("Copied to clipboard!", err=True)
        else:
            click.echo("Clipboard not available. Install pyperclip: pip install ctxpack[clipboard]", err=True)
            click.echo(result)
    else:
        click.echo(result)


@cli.command()
@click.option("--file", "file_path", type=str, default=None, help="Show dependencies of a specific file")
@click.option("--stats", is_flag=True, help="Show graph statistics")
@click.option("--root", type=click.Path(exists=True), default=".", help="Project root directory")
def show(file_path: Optional[str], stats: bool, root: str):
    """Display the dependency graph."""
    root_path = str(Path(root).resolve())
    graph = _ensure_graph(root_path)

    if stats:
        s = graph.get_stats()
        click.echo(f"Files: {s['file_count']}")
        click.echo(f"Edges: {s['edge_count']}")
        click.echo("Languages:")
        for lang, count in sorted(s["languages"].items()):
            click.echo(f"  {lang}: {count}")
        return

    if file_path:
        # Normalize path
        normalized = file_path.replace("\\", "/")
        node = graph.get_node(normalized)
        if not node:
            click.echo(f"File not found in graph: {file_path}", err=True)
            sys.exit(1)

        click.echo(f"File: {node.path} ({node.language})")
        click.echo(f"Size: {node.size_bytes} bytes ({node.token_estimate()} tokens)")
        click.echo(f"Symbols: {len(node.symbols)}")

        if node.imports:
            click.echo("\nImports:")
            for imp in sorted(node.imports):
                click.echo(f"  -> {imp}")
        if node.imported_by:
            click.echo("\nImported by:")
            for imp in sorted(node.imported_by):
                click.echo(f"  <- {imp}")
        return

    # Tree view
    _print_tree(graph)


@cli.command()
@click.argument("ref", default="")
@click.option("--budget", type=int, default=None, callback=_validate_positive_int, help="Token budget")
@click.option("--format", "fmt", type=click.Choice(["plain", "xml", "markdown"]), default=None, help="Output format")
@click.option("--output", "-o", type=click.Path(), default=None, help="Write output to file")
@click.option("--root", type=click.Path(exists=True), default=".", help="Project root directory")
def diff(ref: str, budget: Optional[int], fmt: Optional[str], output: Optional[str], root: str):
    """Pack context for a git diff (changed files + dependents)."""
    root_path = str(Path(root).resolve())
    config = load_config(root_path)
    actual_budget = budget if budget is not None else config.budget
    actual_format = fmt if fmt is not None else config.format

    # Get changed files from git
    changed = _get_git_diff_files(root_path, ref)
    if not changed:
        click.echo("No changed files found.", err=True)
        sys.exit(1)

    graph = _ensure_graph(root_path)

    # Include changed files and their dependents
    relevant_paths = set(changed)
    for path in changed:
        dependents = graph.get_dependents(path, depth=2)
        relevant_paths.update(dependents)
        deps = graph.get_dependencies(path, depth=1)
        relevant_paths.update(deps)

    # Build scored list
    scored = []
    for path in relevant_paths:
        node = graph.get_node(path)
        if node:
            is_changed = path in changed
            score = 90.0 if is_changed else 60.0
            scored.append({
                "path": path,
                "score": score,
                "tokens": node.token_estimate(),
                "changed": is_changed,
            })

    scored.sort(key=lambda x: x["score"], reverse=True)
    selected = apply_budget(scored, actual_budget)

    if not selected:
        click.echo("No files to include.", err=True)
        sys.exit(1)

    result = format_output(selected, root_path, actual_format)

    total_tokens = sum(f["tokens"] for f in selected)
    click.echo(
        f"Changed: {len(changed)} files, total context: {len(selected)} files "
        f"({format_token_count(total_tokens)} tokens)",
        err=True,
    )

    if output:
        Path(output).write_text(result, encoding="utf-8")
        click.echo(f"Written to {output}", err=True)
    else:
        click.echo(result)


def _ensure_graph(root_path: str) -> DependencyGraph:
    """Load graph from cache or build it."""
    graph = load_graph(root_path)
    if graph is None:
        click.echo("No cached graph found. Building...", err=True)
        graph = build_graph(root_path)
        save_graph(graph, root_path)
    return graph


def _get_git_diff_files(root: str, ref: str) -> list:
    """Get changed files from git diff."""
    try:
        if not ref:
            # Unstaged changes
            cmd = ["git", "diff", "--name-only"]
        elif ".." in ref:
            # Range comparison
            cmd = ["git", "diff", "--name-only", ref]
        else:
            # Ref comparison
            cmd = ["git", "diff", "--name-only", ref]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=root,
        )
        if result.returncode != 0:
            return []

        files = [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]
        # Normalize paths
        return [f.replace("\\", "/") for f in files]
    except (OSError, FileNotFoundError):
        return []


def _print_tree(graph: DependencyGraph) -> None:
    """Print dependency graph as a tree."""
    # Group files by directory
    dirs: dict = {}
    for path in sorted(graph.nodes.keys()):
        parts = path.split("/")
        if len(parts) > 1:
            dir_name = "/".join(parts[:-1])
        else:
            dir_name = "."
        if dir_name not in dirs:
            dirs[dir_name] = []
        dirs[dir_name].append(path)

    for dir_name in sorted(dirs.keys()):
        click.echo(f"{dir_name}/")
        files = dirs[dir_name]
        for i, path in enumerate(files):
            node = graph.nodes[path]
            is_last = i == len(files) - 1
            prefix = "  └── " if is_last else "  ├── "
            name = path.split("/")[-1]
            symbols_count = len(node.symbols)
            imports_count = len(node.imports)
            click.echo(f"{prefix}{name} ({symbols_count} symbols, {imports_count} imports)")
