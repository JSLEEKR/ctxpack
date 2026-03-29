"""Token budget management."""

from __future__ import annotations

from typing import Dict, List


DEFAULT_BUDGET = 100_000


def apply_budget(
    scored_files: List[Dict],
    budget: int = DEFAULT_BUDGET,
) -> List[Dict]:
    """Select files that fit within the token budget.

    Files are assumed to be sorted by score descending.
    Each file dict must have 'tokens' and 'path' keys.

    Args:
        scored_files: List of scored file dicts (sorted by score desc)
        budget: Maximum token count

    Returns:
        Subset of files that fit within budget, preserving order
    """
    if budget <= 0:
        raise ValueError("Token budget must be positive")

    selected: List[Dict] = []
    used = 0

    for file_info in scored_files:
        tokens = file_info.get("tokens", 0)
        if used + tokens <= budget:
            selected.append(file_info)
            used += tokens
        elif tokens > budget:
            # File alone exceeds budget -- skip entirely
            continue
        else:
            # No room for this file, but maybe smaller files later fit
            continue

    return selected


def estimate_tokens(content: str) -> int:
    """Estimate token count from content string.

    Uses the simple heuristic: chars / 4.
    """
    return max(1, len(content) // 4)


def format_token_count(tokens: int) -> str:
    """Format token count for display."""
    if tokens >= 1_000_000:
        return f"~{tokens / 1_000_000:.1f}M"
    if tokens >= 1_000:
        return f"~{tokens / 1_000:.1f}k"
    return f"~{tokens}"
