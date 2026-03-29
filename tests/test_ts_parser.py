"""Tests for TypeScript/JavaScript import and symbol extraction."""

from pathlib import Path

from ctxpack.graph.ts_parser import extract_comments, extract_imports, extract_symbols

FIXTURES = str(Path(__file__).parent / "fixtures" / "ts_project")


class TestExtractImports:
    def test_import_from(self):
        source = "import { foo } from './validators';"
        imports = extract_imports(source, "src/auth.ts", FIXTURES)
        assert "src/validators.ts" in imports

    def test_require(self):
        source = "const foo = require('./validators');"
        imports = extract_imports(source, "src/auth.ts", FIXTURES)
        assert "src/validators.ts" in imports

    def test_default_import(self):
        source = "import Auth from './auth';"
        imports = extract_imports(source, "src/index.ts", FIXTURES)
        assert "src/auth.ts" in imports

    def test_non_relative_ignored(self):
        source = "import express from 'express';"
        imports = extract_imports(source, "src/index.ts", FIXTURES)
        assert imports == []

    def test_export_from(self):
        source = "export { foo } from './validators';"
        imports = extract_imports(source, "src/auth.ts", FIXTURES)
        assert "src/validators.ts" in imports

    def test_nested_import(self):
        source = "import { User } from './models/user';"
        imports = extract_imports(source, "src/auth.ts", FIXTURES)
        assert "src/models/user.ts" in imports

    def test_deduplication(self):
        source = "import { a } from './validators';\nimport { b } from './validators';"
        imports = extract_imports(source, "src/auth.ts", FIXTURES)
        assert imports.count("src/validators.ts") == 1


class TestExtractSymbols:
    def test_export_function(self):
        source = "export function hello() {}"
        symbols = extract_symbols(source)
        assert any(s.name == "hello" and s.kind == "function" for s in symbols)

    def test_export_class(self):
        source = "export class MyService {}"
        symbols = extract_symbols(source)
        assert any(s.name == "MyService" and s.kind == "class" for s in symbols)

    def test_export_const(self):
        source = "export const VERSION = '1.0.0';"
        symbols = extract_symbols(source)
        assert any(s.name == "VERSION" and s.kind == "variable" for s in symbols)

    def test_interface(self):
        source = "export interface UserConfig {}"
        symbols = extract_symbols(source)
        assert any(s.name == "UserConfig" for s in symbols)

    def test_type_alias(self):
        source = "export type Status = 'active' | 'inactive';"
        symbols = extract_symbols(source)
        assert any(s.name == "Status" for s in symbols)

    def test_async_function(self):
        source = "export async function fetchData() {}"
        symbols = extract_symbols(source)
        assert any(s.name == "fetchData" for s in symbols)

    def test_dedup_symbols(self):
        source = "export function foo() {}\nexport function foo() {}"
        symbols = extract_symbols(source)
        names = [s.name for s in symbols]
        assert names.count("foo") == 1


class TestExtractComments:
    def test_single_line(self):
        source = "// This is a comment\nconst x = 1;"
        comments = extract_comments(source)
        assert "This is a comment" in comments

    def test_block_comment(self):
        source = "/* Block comment */\nconst x = 1;"
        comments = extract_comments(source)
        assert any("Block comment" in c for c in comments)

    def test_jsdoc(self):
        source = "/** JSDoc comment\n * @param x - the value\n */\nfunction foo() {}"
        comments = extract_comments(source)
        assert any("JSDoc" in c for c in comments)

    def test_empty(self):
        comments = extract_comments("")
        assert comments == []
