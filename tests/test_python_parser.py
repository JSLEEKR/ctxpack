"""Tests for Python import and symbol extraction."""

import os
from pathlib import Path

from ctxpack.graph.python_parser import extract_comments, extract_imports, extract_symbols

FIXTURES = str(Path(__file__).parent / "fixtures" / "python_project")


class TestExtractImports:
    def test_absolute_import(self):
        source = "from auth.middleware import AuthMiddleware"
        imports = extract_imports(source, "app.py", FIXTURES)
        assert "auth/middleware.py" in imports

    def test_from_import(self):
        source = "from auth.validators import validate_token"
        imports = extract_imports(source, "auth/middleware.py", FIXTURES)
        assert "auth/validators.py" in imports

    def test_package_import(self):
        source = "import auth"
        imports = extract_imports(source, "app.py", FIXTURES)
        # Should resolve to auth/__init__.py
        assert "auth/__init__.py" in imports

    def test_no_external_imports(self):
        source = "import os\nimport sys\nimport json"
        imports = extract_imports(source, "app.py", FIXTURES)
        assert imports == []

    def test_syntax_error_returns_empty(self):
        source = "def broken(:\n  pass"
        imports = extract_imports(source, "app.py", FIXTURES)
        assert imports == []

    def test_deduplication(self):
        source = "from auth.validators import validate_token\nfrom auth.validators import generate_token"
        imports = extract_imports(source, "app.py", FIXTURES)
        assert imports.count("auth/validators.py") == 1

    def test_multiple_imports(self):
        source = "from auth.middleware import AuthMiddleware\nfrom models.user import User"
        imports = extract_imports(source, "app.py", FIXTURES)
        assert "auth/middleware.py" in imports
        assert "models/user.py" in imports


class TestExtractSymbols:
    def test_function(self):
        source = "def hello():\n    pass"
        symbols = extract_symbols(source)
        assert any(s.name == "hello" and s.kind == "function" for s in symbols)

    def test_async_function(self):
        source = "async def fetch_data():\n    pass"
        symbols = extract_symbols(source)
        assert any(s.name == "fetch_data" and s.kind == "function" for s in symbols)

    def test_class(self):
        source = "class MyClass:\n    pass"
        symbols = extract_symbols(source)
        assert any(s.name == "MyClass" and s.kind == "class" for s in symbols)

    def test_class_methods(self):
        source = "class Foo:\n    def bar(self):\n        pass"
        symbols = extract_symbols(source)
        assert any(s.name == "Foo.bar" for s in symbols)

    def test_private_excluded(self):
        source = "def _private():\n    pass\ndef public():\n    pass"
        symbols = extract_symbols(source)
        names = [s.name for s in symbols]
        assert "_private" not in names
        assert "public" in names

    def test_variable(self):
        source = "VERSION = '1.0.0'"
        symbols = extract_symbols(source)
        assert any(s.name == "VERSION" and s.kind == "variable" for s in symbols)

    def test_line_numbers(self):
        source = "def first():\n    pass\n\ndef second():\n    pass"
        symbols = extract_symbols(source)
        first = next(s for s in symbols if s.name == "first")
        second = next(s for s in symbols if s.name == "second")
        assert first.line == 1
        assert second.line == 4

    def test_syntax_error(self):
        source = "class broken(:"
        symbols = extract_symbols(source)
        assert symbols == []


class TestExtractComments:
    def test_hash_comments(self):
        source = "# This is a comment\nx = 1"
        comments = extract_comments(source)
        assert "This is a comment" in comments

    def test_docstring(self):
        source = '"""Module docstring."""\n\ndef foo():\n    """Function doc."""\n    pass'
        comments = extract_comments(source)
        assert any("Module docstring" in c for c in comments)
        assert any("Function doc" in c for c in comments)

    def test_multiple_comments(self):
        source = "# First\n# Second\nx = 1"
        comments = extract_comments(source)
        assert "First" in comments
        assert "Second" in comments

    def test_empty_source(self):
        comments = extract_comments("")
        assert comments == []
