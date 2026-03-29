"""Tests for token budget management."""

import pytest

from ctxpack.scorer.token_budget import apply_budget, estimate_tokens, format_token_count


class TestApplyBudget:
    def test_all_fit(self):
        files = [
            {"path": "a.py", "score": 90, "tokens": 100},
            {"path": "b.py", "score": 80, "tokens": 200},
        ]
        result = apply_budget(files, budget=1000)
        assert len(result) == 2

    def test_budget_limit(self):
        files = [
            {"path": "a.py", "score": 90, "tokens": 600},
            {"path": "b.py", "score": 80, "tokens": 600},
        ]
        result = apply_budget(files, budget=1000)
        assert len(result) == 1
        assert result[0]["path"] == "a.py"

    def test_empty_list(self):
        result = apply_budget([], budget=1000)
        assert result == []

    def test_zero_budget_raises(self):
        with pytest.raises(ValueError):
            apply_budget([], budget=0)

    def test_negative_budget_raises(self):
        with pytest.raises(ValueError):
            apply_budget([], budget=-100)

    def test_skip_oversized_file(self):
        files = [
            {"path": "a.py", "score": 90, "tokens": 2000},
            {"path": "b.py", "score": 80, "tokens": 100},
        ]
        result = apply_budget(files, budget=500)
        assert len(result) == 1
        assert result[0]["path"] == "b.py"

    def test_preserves_order(self):
        files = [
            {"path": "a.py", "score": 90, "tokens": 100},
            {"path": "b.py", "score": 80, "tokens": 100},
            {"path": "c.py", "score": 70, "tokens": 100},
        ]
        result = apply_budget(files, budget=250)
        assert result[0]["path"] == "a.py"
        assert result[1]["path"] == "b.py"

    def test_exact_budget(self):
        files = [
            {"path": "a.py", "score": 90, "tokens": 500},
            {"path": "b.py", "score": 80, "tokens": 500},
        ]
        result = apply_budget(files, budget=1000)
        assert len(result) == 2


class TestEstimateTokens:
    def test_basic(self):
        assert estimate_tokens("hello world") == 2  # 11 chars / 4

    def test_empty(self):
        assert estimate_tokens("") == 1  # minimum 1

    def test_large(self):
        text = "x" * 4000
        assert estimate_tokens(text) == 1000


class TestFormatTokenCount:
    def test_small(self):
        assert format_token_count(500) == "~500"

    def test_thousands(self):
        assert format_token_count(5000) == "~5.0k"

    def test_millions(self):
        assert format_token_count(1_500_000) == "~1.5M"

    def test_exact_thousand(self):
        assert format_token_count(1000) == "~1.0k"
