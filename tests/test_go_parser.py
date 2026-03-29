"""Tests for Go import and symbol extraction."""

from pathlib import Path

from ctxpack.graph.go_parser import (
    _extract_raw_imports,
    _get_module_path,
    extract_comments,
    extract_imports,
    extract_symbols,
)

FIXTURES = str(Path(__file__).parent / "fixtures" / "go_project")


class TestExtractRawImports:
    def test_single_import(self):
        source = 'import "fmt"'
        imports = _extract_raw_imports(source)
        assert "fmt" in imports

    def test_multi_import(self):
        source = 'import (\n\t"fmt"\n\t"os"\n)'
        imports = _extract_raw_imports(source)
        assert "fmt" in imports
        assert "os" in imports

    def test_aliased_import(self):
        source = 'import (\n\tmux "github.com/gorilla/mux"\n)'
        imports = _extract_raw_imports(source)
        assert "github.com/gorilla/mux" in imports

    def test_empty(self):
        source = "package main\n\nfunc main() {}"
        imports = _extract_raw_imports(source)
        assert imports == []


class TestGetModulePath:
    def test_reads_module(self):
        path = _get_module_path(FIXTURES)
        assert path == "github.com/example/testproject"

    def test_missing_go_mod(self):
        import tempfile
        path = _get_module_path(tempfile.gettempdir())
        assert path is None


class TestExtractImports:
    def test_internal_import(self):
        source = 'import "github.com/example/testproject/auth"'
        imports = extract_imports(source, "main.go", FIXTURES)
        assert any("auth/service.go" in i for i in imports)

    def test_external_import_ignored(self):
        source = 'import "fmt"'
        imports = extract_imports(source, "main.go", FIXTURES)
        assert imports == []


class TestExtractSymbols:
    def test_exported_function(self):
        source = "func Hello() string {\n\treturn \"hi\"\n}"
        symbols = extract_symbols(source)
        assert any(s.name == "Hello" and s.kind == "function" for s in symbols)

    def test_unexported_function_excluded(self):
        source = "func hello() string {\n\treturn \"hi\"\n}"
        symbols = extract_symbols(source)
        assert not any(s.name == "hello" for s in symbols)

    def test_method(self):
        source = "func (s *Service) Validate(token string) bool {\n\treturn true\n}"
        symbols = extract_symbols(source)
        assert any(s.name == "Service.Validate" for s in symbols)

    def test_type_struct(self):
        source = "type Config struct {\n\tHost string\n}"
        symbols = extract_symbols(source)
        assert any(s.name == "Config" and s.kind == "class" for s in symbols)

    def test_type_interface(self):
        source = "type Handler interface {\n\tHandle()\n}"
        symbols = extract_symbols(source)
        assert any(s.name == "Handler" for s in symbols)


class TestExtractComments:
    def test_line_comment(self):
        source = "// This is a Go comment\nfunc main() {}"
        comments = extract_comments(source)
        assert "This is a Go comment" in comments

    def test_block_comment(self):
        source = "/* Block comment */\nfunc main() {}"
        comments = extract_comments(source)
        assert any("Block comment" in c for c in comments)

    def test_empty(self):
        comments = extract_comments("")
        assert comments == []
