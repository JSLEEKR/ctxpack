"""Tests for configuration management."""

import tempfile
from pathlib import Path

from ctxpack.config import Config, load_config, save_config


class TestConfig:
    def test_defaults(self):
        c = Config()
        assert c.budget == 100_000
        assert c.threshold == 20.0
        assert c.format == "plain"
        assert c.depth == 2

    def test_validate_ok(self):
        c = Config()
        errors = c.validate()
        assert errors == []

    def test_validate_negative_budget(self):
        c = Config(budget=-1)
        errors = c.validate()
        assert any("budget" in e.lower() for e in errors)

    def test_validate_invalid_threshold(self):
        c = Config(threshold=150)
        errors = c.validate()
        assert any("threshold" in e.lower() for e in errors)

    def test_validate_invalid_format(self):
        c = Config(format="yaml")
        errors = c.validate()
        assert any("format" in e.lower() for e in errors)

    def test_validate_invalid_depth(self):
        c = Config(depth=0)
        errors = c.validate()
        assert any("depth" in e.lower() for e in errors)

    def test_to_dict(self):
        c = Config(budget=50000, format="xml")
        d = c.to_dict()
        assert d["budget"] == 50000
        assert d["format"] == "xml"

    def test_from_dict(self):
        d = {"budget": 50000, "format": "markdown"}
        c = Config.from_dict(d)
        assert c.budget == 50000
        assert c.format == "markdown"

    def test_from_dict_defaults(self):
        c = Config.from_dict({})
        assert c.budget == 100_000


class TestLoadSaveConfig:
    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = Config(budget=50000, format="xml", exclude_patterns=["test*"])
            save_config(config, tmpdir)
            loaded = load_config(tmpdir)
            assert loaded.budget == 50000
            assert loaded.format == "xml"
            assert "test*" in loaded.exclude_patterns

    def test_load_no_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = load_config(tmpdir)
            assert config.budget == 100_000  # defaults

    def test_load_corrupt_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config_dir = Path(tmpdir) / ".ctxpack"
            config_dir.mkdir()
            (config_dir / "config.json").write_text("not json", encoding="utf-8")
            config = load_config(tmpdir)
            assert config.budget == 100_000  # falls back to defaults
