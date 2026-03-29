"""Tests for AST-level file slicing."""

from ctxpack.scorer.slicer import (
    _keyword_relevance,
    _truncate,
    slice_generic_file,
    slice_python_file,
)


class TestSlicePythonFile:
    def test_extracts_relevant_function(self):
        source = '''
def authenticate(user, password):
    """Authenticate a user."""
    return user == "admin"

def unrelated_helper():
    """Does something else."""
    return 42

def validate_auth_token(token):
    """Validate the auth token."""
    return bool(token)
'''
        result = slice_python_file(source, ["auth", "authenticate"], max_tokens=5000)
        assert "authenticate" in result
        assert "validate_auth_token" in result

    def test_respects_token_limit(self):
        # Create a large source with many functions
        funcs = []
        for i in range(50):
            funcs.append(f"def func_{i}():\n    '''Function {i}.'''\n    return {i}\n")
        source = "\n".join(funcs)

        result = slice_python_file(source, ["func_0"], max_tokens=100)
        # Should be truncated
        assert len(result) < len(source)

    def test_syntax_error_fallback(self):
        source = "def broken(:\n  this is not python"
        result = slice_python_file(source, ["broken"], max_tokens=5000)
        assert len(result) > 0  # Should return truncated

    def test_no_matches_returns_truncated(self):
        source = "x = 1\ny = 2\nz = 3"
        result = slice_python_file(source, ["nonexistent"], max_tokens=5000)
        assert result == source  # Small enough to return as-is

    def test_class_extraction(self):
        source = '''
class UserService:
    """Handles user operations."""

    def get_user(self, user_id):
        return {"id": user_id}

class ProductService:
    """Handles product operations."""

    def get_product(self, product_id):
        return {"id": product_id}
'''
        result = slice_python_file(source, ["user"], max_tokens=5000)
        assert "UserService" in result


class TestSliceGenericFile:
    def test_extracts_function(self):
        source = '''export function authenticate(user: string) {
    return user === "admin";
}

export function unrelated() {
    return 42;
}
'''
        result = slice_generic_file(source, ["authenticate"], max_tokens=5000)
        assert "authenticate" in result

    def test_no_matches_returns_truncated(self):
        source = "const x = 1;\nconst y = 2;"
        result = slice_generic_file(source, ["nonexistent"], max_tokens=5000)
        assert len(result) > 0


class TestKeywordRelevance:
    def test_match(self):
        assert _keyword_relevance("authenticate user", ["auth", "user"]) == 2.0

    def test_no_match(self):
        assert _keyword_relevance("hello world", ["auth"]) == 0.0

    def test_partial_match(self):
        assert _keyword_relevance("authenticate", ["auth"]) == 1.0


class TestTruncate:
    def test_short_text(self):
        assert _truncate("hello", 100) == "hello"

    def test_long_text(self):
        text = "x" * 1000
        result = _truncate(text, 10)
        assert len(result) < len(text)
        assert "truncated" in result
