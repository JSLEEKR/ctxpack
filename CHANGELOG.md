# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-03-29

### Added
- `ctxpack init` command to scan codebase and build dependency graph
- `ctxpack pack <task>` command for task-aware context selection
- `ctxpack show` command for graph visualization and statistics
- `ctxpack diff` command for git-aware context packing
- Python import extraction (absolute, relative, package imports)
- TypeScript/JavaScript import extraction (import, require, export)
- Go import extraction (single, multi, internal module resolution)
- Task relevance scoring with keyword, symbol, comment, proximity matching
- Token budget system with configurable limits
- AST-level file slicing for large files
- Output formats: plain text, XML, markdown
- Clipboard integration (optional pyperclip)
- Graph caching in `.ctxpack/` directory
- Configuration management via `.ctxpack/config.json`
- Comprehensive test suite (209 tests)
