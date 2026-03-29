"""Tests for task relevance scoring."""

from ctxpack.graph.models import DependencyGraph, FileNode, Symbol
from ctxpack.scorer.relevance import (
    _extract_keywords,
    _import_proximity_score,
    _score_file,
    score_files,
)


def _make_graph():
    """Create a test graph."""
    g = DependencyGraph(root="/project")
    g.add_node(FileNode(
        path="auth/middleware.py",
        language="python",
        imports=["auth/validators.py"],
        symbols=[
            Symbol("AuthMiddleware", "class", 1),
            Symbol("process_request", "function", 5),
        ],
        comments=["Authentication middleware for request validation"],
        size_bytes=500,
        last_modified="2026-03-29T00:00:00+00:00",
    ))
    g.add_node(FileNode(
        path="auth/validators.py",
        language="python",
        imported_by=["auth/middleware.py"],
        symbols=[
            Symbol("validate_token", "function", 1),
            Symbol("generate_token", "function", 10),
        ],
        comments=["Token validation utilities"],
        size_bytes=300,
    ))
    g.add_node(FileNode(
        path="models/user.py",
        language="python",
        symbols=[
            Symbol("User", "class", 1),
            Symbol("deactivate", "function", 5),
        ],
        comments=["User model"],
        size_bytes=200,
    ))
    g.add_node(FileNode(
        path="utils/logging.py",
        language="python",
        symbols=[Symbol("setup_logger", "function", 1)],
        comments=["Logging setup"],
        size_bytes=100,
    ))
    return g


class TestExtractKeywords:
    def test_basic(self):
        kw = _extract_keywords("fix the login validation bug")
        assert "fix" in kw
        assert "login" in kw
        assert "validation" in kw
        assert "bug" in kw

    def test_stop_words_removed(self):
        kw = _extract_keywords("fix the login validation bug")
        assert "the" not in kw

    def test_empty(self):
        kw = _extract_keywords("")
        assert kw == []

    def test_single_chars_removed(self):
        kw = _extract_keywords("a b c fix")
        assert "a" not in kw
        assert "fix" in kw

    def test_underscores(self):
        kw = _extract_keywords("update user_model")
        assert "user_model" in kw


class TestScoreFile:
    def test_path_match(self):
        node = FileNode(path="auth/middleware.py", language="python", size_bytes=100)
        scores = _score_file(node, ["auth", "middleware"])
        assert scores["keyword_match"] > 0

    def test_symbol_match(self):
        node = FileNode(
            path="validators.py",
            language="python",
            symbols=[Symbol("validate_token", "function", 1)],
            size_bytes=100,
        )
        scores = _score_file(node, ["validate", "token"])
        assert scores["symbol_match"] > 0

    def test_comment_match(self):
        node = FileNode(
            path="utils.py",
            language="python",
            comments=["Authentication helper"],
            size_bytes=100,
        )
        scores = _score_file(node, ["authentication"])
        assert scores["comment_match"] > 0

    def test_size_penalty_large(self):
        node = FileNode(path="big.py", language="python", size_bytes=60000)
        scores = _score_file(node, ["test"])
        assert scores["size_penalty"] == -3.0

    def test_size_penalty_medium(self):
        node = FileNode(path="med.py", language="python", size_bytes=25000)
        scores = _score_file(node, ["test"])
        assert scores["size_penalty"] == -2.0

    def test_size_penalty_small(self):
        node = FileNode(path="small.py", language="python", size_bytes=100)
        scores = _score_file(node, ["test"])
        assert scores["size_penalty"] == 0.0

    def test_no_match(self):
        node = FileNode(path="unrelated.py", language="python", size_bytes=100)
        scores = _score_file(node, ["database", "migration"])
        assert scores["keyword_match"] == 0
        assert scores["symbol_match"] == 0


class TestImportProximity:
    def test_imported_by_direct_match(self):
        g = _make_graph()
        direct = {"auth/middleware.py"}
        score = _import_proximity_score("auth/validators.py", direct, g)
        assert score > 0

    def test_no_connection(self):
        g = _make_graph()
        direct = {"models/user.py"}
        score = _import_proximity_score("utils/logging.py", direct, g)
        assert score == 0

    def test_already_direct(self):
        g = _make_graph()
        direct = {"auth/middleware.py"}
        score = _import_proximity_score("auth/middleware.py", direct, g)
        assert score == 0


class TestScoreFiles:
    def test_auth_task(self):
        g = _make_graph()
        results = score_files(g, "fix authentication middleware")
        assert len(results) > 0
        assert results[0]["path"] == "auth/middleware.py"

    def test_token_task(self):
        g = _make_graph()
        results = score_files(g, "update token validation")
        paths = [r["path"] for r in results]
        assert "auth/validators.py" in paths

    def test_no_match(self):
        g = _make_graph()
        results = score_files(g, "xyz abc 123")
        assert len(results) == 0

    def test_threshold(self):
        g = _make_graph()
        results_low = score_files(g, "fix authentication", threshold=10)
        results_high = score_files(g, "fix authentication", threshold=90)
        assert len(results_low) >= len(results_high)

    def test_result_structure(self):
        g = _make_graph()
        results = score_files(g, "fix auth middleware")
        if results:
            r = results[0]
            assert "path" in r
            assert "score" in r
            assert "breakdown" in r
            assert "tokens" in r

    def test_sorted_by_score(self):
        g = _make_graph()
        results = score_files(g, "authentication validation", threshold=0)
        for i in range(len(results) - 1):
            assert results[i]["score"] >= results[i + 1]["score"]
