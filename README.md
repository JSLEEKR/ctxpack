[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Tests](https://img.shields.io/badge/Tests-209_passing-brightgreen.svg?style=for-the-badge)](tests/)
[![Click](https://img.shields.io/badge/CLI-Click-orange.svg?style=for-the-badge)](https://click.palletsprojects.com/)

# ctxpack

**Smart context packing for AI coding agents** — selects the minimal set of relevant files from any codebase based on a natural language task description.

## Why This Exists

AI coding agents (Claude Code, Codex, Cursor) need relevant source files as context. Developers either dump entire repositories (wasteful, hits token limits) or manually cherry-pick files (slow, misses dependencies). Existing tools like repomix and code2prompt dump everything without intelligence.

**ctxpack** takes a different approach: give it a task description like *"fix the authentication middleware"* and it automatically selects only the files that matter — using import graph analysis, symbol matching, and smart relevance scoring. No LLM required, zero API costs, works offline.

## Features

- **Task-aware selection** — understands what you're trying to do
- **Multi-language** — Python, TypeScript/JavaScript, Go dependency parsing
- **Token-budgeted** — respects configurable token limits, prioritizes smartly
- **Import graph analysis** — includes transitive dependencies automatically
- **AST-level slicing** — extracts specific functions from large files
- **Git-aware** — `ctxpack diff` packs context for code changes
- **Multiple output formats** — plain text, XML, markdown
- **Zero external dependencies** — pure static analysis, no LLM needed
- **Cached graphs** — fast re-runs after initial scan

## Installation

```bash
pip install ctxpack

# With clipboard support
pip install ctxpack[clipboard]
```

## Quick Start

```bash
# 1. Scan your codebase
ctxpack init

# 2. Pack context for a task
ctxpack pack "fix the login validation bug"

# 3. View dependency graph
ctxpack show --stats
```

## Commands

### `ctxpack init`

Scan your codebase and build a dependency graph. The graph is cached in `.ctxpack/graph.json` for fast subsequent runs.

```bash
# Scan current directory
ctxpack init

# Only scan Python files
ctxpack init --lang python

# Exclude test files
ctxpack init --exclude "test*"

# Scan a specific directory
ctxpack init --root /path/to/project
```

### `ctxpack pack <task>`

The core command. Select and output relevant files for a task:

```bash
# Basic usage
ctxpack pack "fix the authentication middleware"

# With token budget
ctxpack pack "add rate limiting to API endpoints" --budget 50000

# XML output format
ctxpack pack "refactor database connection pool" --format xml

# Markdown output, written to file
ctxpack pack "update user model" --format markdown --output context.md

# Copy to clipboard
ctxpack pack "fix login bug" --clipboard

# Custom relevance threshold
ctxpack pack "update config" --threshold 30
```

**Options:**

| Option | Description | Default |
|--------|-------------|---------|
| `--budget` | Maximum token count | 100,000 |
| `--format` | Output format (plain, xml, markdown) | plain |
| `--output` / `-o` | Write to file instead of stdout | - |
| `--threshold` | Minimum relevance score (0-100) | 20 |
| `--clipboard` | Copy output to clipboard | false |
| `--root` | Project root directory | . |

### `ctxpack show`

Display the dependency graph:

```bash
# Tree view of all files
ctxpack show

# Statistics
ctxpack show --stats

# Dependencies of a specific file
ctxpack show --file src/auth/middleware.py
```

**Example `--stats` output:**

```
Files: 42
Edges: 87
Languages:
  python: 28
  typescript: 14
```

**Example `--file` output:**

```
File: src/auth/middleware.py (python)
Size: 1234 bytes (308 tokens)
Symbols: 5

Imports:
  -> src/auth/validators.py
  -> src/models/user.py

Imported by:
  <- src/app.py
  <- src/routes/auth.py
```

### `ctxpack diff`

Pack context for git changes — includes changed files plus their dependents:

```bash
# Unstaged changes
ctxpack diff

# Last 3 commits
ctxpack diff HEAD~3

# Branch comparison
ctxpack diff main..feature

# With format
ctxpack diff main..feature --format xml
```

## Relevance Scoring

ctxpack uses a multi-signal scoring algorithm:

| Signal | Range | Description |
|--------|-------|-------------|
| **Keyword Match** | 0-10 | Task words matched in file path and name |
| **Symbol Match** | 0-10 | Task words matched in function/class names |
| **Comment Match** | 0-5 | Task words found in comments and docstrings |
| **Import Proximity** | 0-5 | Distance from directly-matched files in import graph |
| **Recency** | 0-3 | Recently modified files get a small boost |
| **Size Penalty** | -1 to -3 | Very large files penalized (likely generated) |

Scores are normalized to 0-100. Files below the threshold (default 20) are excluded.

Files must have at least one keyword, symbol, or comment match to be included — recency alone is not sufficient.

## Token Budget

- Default budget: **100,000 tokens**
- Token estimation: `character_count / 4` (simple heuristic)
- Files are selected highest-score-first until budget is exhausted
- Files exceeding the entire budget are skipped

## Output Formats

### Plain Text (default)

```
# File: src/auth/middleware.py (score: 87, tokens: ~308)
class AuthMiddleware:
    def process_request(self, request):
        ...
```

### XML

```xml
<?xml version="1.0" encoding="UTF-8"?>
<context>
  <file path="src/auth/middleware.py" score="87" tokens="308">
    <content>...</content>
  </file>
</context>
```

### Markdown

```markdown
# Context Pack

| File | Score | Tokens |
|------|-------|--------|
| `src/auth/middleware.py` | 87 | ~308 |

## src/auth/middleware.py
**Relevance:** 87/100 | **Tokens:** ~308
```

## Supported Languages

| Language | Import Styles | Symbol Extraction |
|----------|--------------|-------------------|
| **Python** | `import`, `from...import`, relative imports | Functions, classes, variables (public only) |
| **TypeScript/JS** | `import`, `require()`, `export...from` | Functions, classes, interfaces, types |
| **Go** | `import "..."`, `import (...)` | Exported functions, methods, types |

## Configuration

ctxpack supports project-level configuration via `.ctxpack/config.json`:

```json
{
  "budget": 100000,
  "threshold": 20.0,
  "format": "plain",
  "depth": 2,
  "exclude_patterns": ["test*", "*.spec.*"],
  "lang_filter": null
}
```

CLI options always override config file settings.

## Architecture

```
ctxpack/
  __init__.py           # Package metadata
  __main__.py           # python -m ctxpack entry point
  cli.py                # Click-based CLI
  cache.py              # Graph caching (.ctxpack/)
  config.py             # Configuration management
  graph/
    builder.py          # Dependency graph construction
    models.py           # FileNode, DependencyGraph dataclasses
    python_parser.py    # Python import extraction
    ts_parser.py        # TS/JS import extraction
    go_parser.py        # Go import extraction
  scorer/
    relevance.py        # Task relevance scoring
    token_budget.py     # Token budget management
    slicer.py           # AST-level function extraction
  output/
    formatter.py        # Output format handlers
    clipboard.py        # Clipboard integration
```

## Use Cases

### Feed context to Claude Code

```bash
ctxpack pack "add pagination to user list" | claude
```

### Pre-PR review context

```bash
ctxpack diff main..feature --format markdown -o context.md
```

### Explore a new codebase

```bash
ctxpack init
ctxpack show --stats
ctxpack show --file src/main.py
```

### Pipe to clipboard for any AI tool

```bash
ctxpack pack "fix rate limiter" --clipboard
```

## Testing

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
python -m pytest tests/ -q

# With coverage
python -m pytest tests/ --cov=ctxpack --cov-report=term-missing
```

All 209 tests pass covering:
- Graph model serialization and traversal
- Python, TypeScript/JS, and Go import parsing
- Symbol and comment extraction
- Relevance scoring algorithm
- Token budget management
- AST-level file slicing
- Output formatting (plain, XML, markdown)
- CLI commands (init, pack, show, diff)
- Graph caching and configuration
- End-to-end integration workflows

## Non-Goals

- No LLM-based analysis (works offline, zero cost)
- No IDE plugin (CLI-first)
- No real-time file watching (on-demand)
- No compiled language support (C/C++, Java) in v1

## License

MIT License - see [LICENSE](LICENSE) for details.
