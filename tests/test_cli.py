"""Tests for CLI commands."""

import tempfile
from pathlib import Path

from click.testing import CliRunner

from ctxpack.cli import cli


def _create_test_project(tmpdir: str):
    """Create a minimal Python project for CLI testing."""
    src = Path(tmpdir) / "src"
    src.mkdir()
    (src / "__init__.py").write_text("", encoding="utf-8")
    (src / "main.py").write_text(
        'from src.utils import helper\n\ndef main():\n    """Main function."""\n    return helper()\n',
        encoding="utf-8",
    )
    (src / "utils.py").write_text(
        'def helper():\n    """Helper function."""\n    return 42\n',
        encoding="utf-8",
    )
    (src / "auth.py").write_text(
        'def authenticate(token: str) -> bool:\n    """Authenticate user token."""\n    return bool(token)\n',
        encoding="utf-8",
    )


class TestInitCommand:
    def test_init_scans(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            result = runner.invoke(cli, ["init", "--root", tmpdir])
            assert result.exit_code == 0
            assert "Graph built" in result.output

    def test_init_with_lang(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            result = runner.invoke(cli, ["init", "--root", tmpdir, "--lang", "python"])
            assert result.exit_code == 0

    def test_init_creates_cache(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            assert (Path(tmpdir) / ".ctxpack" / "graph.json").exists()

    def test_init_with_exclude(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            result = runner.invoke(cli, ["init", "--root", tmpdir, "--exclude", "auth*"])
            assert result.exit_code == 0

    def test_init_invalid_lang(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            result = runner.invoke(cli, ["init", "--root", tmpdir, "--lang", "rust"])
            assert result.exit_code != 0


class TestPackCommand:
    def test_pack_basic(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["pack", "authenticate user", "--root", tmpdir])
            assert result.exit_code == 0
            assert "auth" in result.output.lower()

    def test_pack_with_budget(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["pack", "main function", "--root", tmpdir, "--budget", "50000"])
            assert result.exit_code == 0

    def test_pack_xml_format(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["pack", "main function", "--root", tmpdir, "--format", "xml"])
            assert result.exit_code == 0
            assert "<context>" in result.output

    def test_pack_markdown_format(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["pack", "main function", "--root", tmpdir, "--format", "markdown"])
            assert result.exit_code == 0
            assert "# Context Pack" in result.output

    def test_pack_output_file(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            output_file = str(Path(tmpdir) / "output.txt")
            result = runner.invoke(cli, ["pack", "main", "--root", tmpdir, "-o", output_file])
            assert result.exit_code == 0
            assert Path(output_file).exists()

    def test_pack_no_match(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["pack", "xyznonexistent", "--root", tmpdir])
            assert result.exit_code != 0

    def test_pack_auto_builds_graph(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            # Don't call init first
            result = runner.invoke(cli, ["pack", "authenticate", "--root", tmpdir])
            assert result.exit_code == 0

    def test_pack_negative_budget_rejected(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            result = runner.invoke(cli, ["pack", "main", "--root", tmpdir, "--budget", "-100"])
            assert result.exit_code != 0


class TestShowCommand:
    def test_show_tree(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["show", "--root", tmpdir])
            assert result.exit_code == 0

    def test_show_stats(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["show", "--stats", "--root", tmpdir])
            assert result.exit_code == 0
            assert "Files:" in result.output

    def test_show_file(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["show", "--file", "src/main.py", "--root", tmpdir])
            assert result.exit_code == 0
            assert "File:" in result.output

    def test_show_file_not_found(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["show", "--file", "nonexistent.py", "--root", tmpdir])
            assert result.exit_code != 0


class TestDiffCommand:
    def test_diff_no_git(self):
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            _create_test_project(tmpdir)
            runner.invoke(cli, ["init", "--root", tmpdir])
            result = runner.invoke(cli, ["diff", "--root", tmpdir])
            # No git repo, should fail gracefully
            assert result.exit_code != 0


class TestVersion:
    def test_version(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "1.0.0" in result.output
