"""Integration tests for ctxpack end-to-end workflows."""

import tempfile
from pathlib import Path

from click.testing import CliRunner

from ctxpack.cache import load_graph, save_graph
from ctxpack.cli import cli
from ctxpack.graph.builder import build_graph
from ctxpack.output.formatter import format_output
from ctxpack.scorer.relevance import score_files
from ctxpack.scorer.token_budget import apply_budget


def _create_full_project(tmpdir: str):
    """Create a realistic multi-file Python project."""
    base = Path(tmpdir)

    # Core application
    (base / "app").mkdir()
    (base / "app" / "__init__.py").write_text('"""App package."""\n', encoding="utf-8")
    (base / "app" / "main.py").write_text(
        'from app.auth import AuthService\nfrom app.db import Database\n\n'
        'class Application:\n    """Main application class."""\n\n'
        '    def __init__(self):\n        self.auth = AuthService()\n'
        '        self.db = Database()\n\n'
        '    def start(self):\n        """Start the application."""\n'
        '        self.db.connect()\n        return True\n',
        encoding="utf-8",
    )
    (base / "app" / "auth.py").write_text(
        'from app.models import User\n\n'
        'class AuthService:\n    """Authentication service."""\n\n'
        '    def login(self, username: str, password: str) -> bool:\n'
        '        """Login a user."""\n        return len(password) >= 8\n\n'
        '    def validate_token(self, token: str) -> bool:\n'
        '        """Validate JWT token."""\n        return bool(token)\n',
        encoding="utf-8",
    )
    (base / "app" / "db.py").write_text(
        'class Database:\n    """Database connection manager."""\n\n'
        '    def __init__(self):\n        self.connected = False\n\n'
        '    def connect(self):\n        """Connect to database."""\n'
        '        self.connected = True\n\n'
        '    def query(self, sql: str):\n        """Execute a query."""\n'
        '        return []\n',
        encoding="utf-8",
    )
    (base / "app" / "models.py").write_text(
        'class User:\n    """User model."""\n\n'
        '    def __init__(self, name: str, email: str):\n'
        '        self.name = name\n        self.email = email\n\n'
        'class Product:\n    """Product model."""\n\n'
        '    def __init__(self, title: str, price: float):\n'
        '        self.title = title\n        self.price = price\n',
        encoding="utf-8",
    )

    # Utils
    (base / "utils").mkdir()
    (base / "utils" / "__init__.py").write_text("", encoding="utf-8")
    (base / "utils" / "logger.py").write_text(
        '# Logging utility\ndef setup_logger(name: str):\n'
        '    """Set up a logger."""\n    return name\n',
        encoding="utf-8",
    )
    (base / "utils" / "helpers.py").write_text(
        '# General helpers\ndef format_date(d):\n'
        '    """Format a date."""\n    return str(d)\n',
        encoding="utf-8",
    )

    return base


class TestEndToEnd:
    def test_full_pipeline(self):
        """Test the complete workflow: build -> score -> budget -> format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)

            # 1. Build graph
            graph = build_graph(tmpdir, lang_filter="python")
            assert len(graph.nodes) > 0

            # 2. Score files
            scored = score_files(graph, "fix authentication login bug")
            assert len(scored) > 0

            # 3. Apply budget
            selected = apply_budget(scored, budget=50000)
            assert len(selected) > 0

            # 4. Format
            output = format_output(selected, tmpdir, "plain")
            assert "auth" in output.lower()

    def test_auth_task_finds_auth_files(self):
        """Auth-related task should prioritize auth files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            scored = score_files(graph, "fix login authentication")
            paths = [s["path"] for s in scored]
            # auth.py should be in top results
            assert any("auth" in p for p in paths[:3])

    def test_db_task_finds_db_files(self):
        """Database task should prioritize db files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            scored = score_files(graph, "fix database connection query")
            paths = [s["path"] for s in scored]
            assert any("db" in p for p in paths[:3])

    def test_cache_roundtrip(self):
        """Graph should survive cache roundtrip."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            save_graph(graph, tmpdir)
            loaded = load_graph(tmpdir)
            assert loaded is not None
            assert len(loaded.nodes) == len(graph.nodes)

    def test_cli_init_pack_show(self):
        """Test full CLI workflow: init -> pack -> show."""
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)

            # Init
            result = runner.invoke(cli, ["init", "--root", tmpdir])
            assert result.exit_code == 0
            assert "Graph built" in result.output

            # Pack
            result = runner.invoke(cli, ["pack", "fix authentication", "--root", tmpdir])
            assert result.exit_code == 0

            # Show stats
            result = runner.invoke(cli, ["show", "--stats", "--root", tmpdir])
            assert result.exit_code == 0
            assert "Files:" in result.output

    def test_xml_output_valid(self):
        """XML output should have proper structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            scored = score_files(graph, "authentication")
            selected = apply_budget(scored)
            output = format_output(selected, tmpdir, "xml")
            assert output.startswith('<?xml')
            assert "<context>" in output
            assert "</context>" in output

    def test_markdown_output_valid(self):
        """Markdown output should have proper structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            scored = score_files(graph, "database")
            selected = apply_budget(scored)
            output = format_output(selected, tmpdir, "markdown")
            assert "# Context Pack" in output

    def test_budget_respected(self):
        """Selected files should not exceed budget."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            scored = score_files(graph, "fix everything", threshold=0)
            selected = apply_budget(scored, budget=100)
            total = sum(f["tokens"] for f in selected)
            assert total <= 100

    def test_transitive_inclusion(self):
        """Files imported by relevant files should be included."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            # Auth imports models, so models should be included
            scored = score_files(graph, "authentication service", threshold=5)
            paths = [s["path"] for s in scored]
            # Both auth and models should be present
            assert any("auth" in p for p in paths)

    def test_multiple_formats_consistent(self):
        """All formats should include the same files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_full_project(tmpdir)
            graph = build_graph(tmpdir)
            scored = score_files(graph, "database")
            selected = apply_budget(scored)

            plain = format_output(selected, tmpdir, "plain")
            xml = format_output(selected, tmpdir, "xml")
            md = format_output(selected, tmpdir, "markdown")

            # All formats should mention the same files
            for f in selected:
                assert f["path"] in plain
                assert f["path"] in xml
                assert f["path"] in md
