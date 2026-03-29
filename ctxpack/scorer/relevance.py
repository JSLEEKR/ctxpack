"""Task relevance scoring for files."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

from ctxpack.graph.models import DependencyGraph, FileNode


def score_files(
    graph: DependencyGraph,
    task: str,
    threshold: float = 20.0,
) -> List[Dict]:
    """Score all files in the graph for relevance to a task.

    Args:
        graph: The dependency graph
        task: Natural language task description
        threshold: Minimum score to include (0-100)

    Returns:
        List of dicts with 'path', 'score', 'breakdown', 'tokens',
        sorted by score descending
    """
    keywords = _extract_keywords(task)
    if not keywords:
        return []

    # Phase 1: Score each file independently
    raw_scores: Dict[str, Dict] = {}
    for path, node in graph.nodes.items():
        breakdown = _score_file(node, keywords)
        # Only include files that have at least some keyword/symbol/comment match
        content_score = (
            breakdown.get("keyword_match", 0)
            + breakdown.get("symbol_match", 0)
            + breakdown.get("comment_match", 0)
        )
        if content_score <= 0:
            # No content relevance -- skip recency/size-only matches
            continue
        raw_total = sum(breakdown.values())
        raw_scores[path] = {
            "breakdown": breakdown,
            "raw_total": raw_total,
        }

    # Phase 2: Add import proximity scores
    # Files that are directly relevant boost their imports
    direct_matches = {
        p for p, s in raw_scores.items()
        if s["raw_total"] >= threshold
    }

    for path in list(raw_scores.keys()):
        proximity = _import_proximity_score(path, direct_matches, graph)
        raw_scores[path]["breakdown"]["import_proximity"] = proximity
        raw_scores[path]["raw_total"] += proximity

    # Phase 3: Normalize and filter
    max_score = max((s["raw_total"] for s in raw_scores.values()), default=1)
    if max_score == 0:
        max_score = 1

    results: List[Dict] = []
    for path, data in raw_scores.items():
        normalized = min(100.0, (data["raw_total"] / max_score) * 100)
        if normalized >= threshold:
            node = graph.nodes[path]
            results.append({
                "path": path,
                "score": round(normalized, 1),
                "breakdown": data["breakdown"],
                "tokens": node.token_estimate(),
            })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results


def _extract_keywords(task: str) -> List[str]:
    """Extract meaningful keywords from a task description."""
    # Remove common stop words
    stop_words = {
        "the", "a", "an", "is", "are", "was", "were", "be", "been",
        "being", "have", "has", "had", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "must", "shall",
        "can", "need", "dare", "ought", "used", "to", "of", "in",
        "for", "on", "with", "at", "by", "from", "as", "into",
        "through", "during", "before", "after", "above", "below",
        "between", "out", "off", "over", "under", "again", "further",
        "then", "once", "here", "there", "when", "where", "why",
        "how", "all", "both", "each", "few", "more", "most", "other",
        "some", "such", "no", "nor", "not", "only", "own", "same",
        "so", "than", "too", "very", "just", "because", "but", "and",
        "or", "if", "while", "although", "this", "that", "these",
        "those", "it", "its", "my", "your", "his", "her", "our",
        "their", "what", "which", "who", "whom",
    }

    # Tokenize
    words = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", task.lower())
    keywords = [w for w in words if w not in stop_words and len(w) > 1]
    return keywords


def _score_file(node: FileNode, keywords: List[str]) -> Dict[str, float]:
    """Score a single file against keywords."""
    scores: Dict[str, float] = {}

    # 1. Keyword match in file path (0-10)
    path_lower = node.path.lower()
    path_parts = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", path_lower)
    path_matches = sum(1 for k in keywords if any(k in p for p in path_parts))
    scores["keyword_match"] = min(10.0, path_matches * 3.0)

    # 2. Symbol match (0-10)
    symbol_names = [s.name.lower() for s in node.symbols]
    symbol_matches = 0
    for kw in keywords:
        for sym in symbol_names:
            if kw in sym:
                symbol_matches += 1
                break
    scores["symbol_match"] = min(10.0, symbol_matches * 2.5)

    # 3. Comment match (0-5)
    comment_text = " ".join(node.comments).lower()
    comment_matches = sum(1 for k in keywords if k in comment_text)
    scores["comment_match"] = min(5.0, comment_matches * 1.5)

    # 4. File size penalty (-1 to -3)
    if node.size_bytes > 50000:
        scores["size_penalty"] = -3.0
    elif node.size_bytes > 20000:
        scores["size_penalty"] = -2.0
    elif node.size_bytes > 10000:
        scores["size_penalty"] = -1.0
    else:
        scores["size_penalty"] = 0.0

    # 5. Recency boost (0-3)
    if node.last_modified:
        try:
            mtime = datetime.fromisoformat(node.last_modified)
            now = datetime.now(timezone.utc)
            days_old = (now - mtime).days
            if days_old <= 1:
                scores["recency"] = 3.0
            elif days_old <= 7:
                scores["recency"] = 2.0
            elif days_old <= 30:
                scores["recency"] = 1.0
            else:
                scores["recency"] = 0.0
        except (ValueError, TypeError):
            scores["recency"] = 0.0
    else:
        scores["recency"] = 0.0

    return scores


def _import_proximity_score(
    path: str,
    direct_matches: set,
    graph: DependencyGraph,
) -> float:
    """Score based on import proximity to directly matched files."""
    if path in direct_matches:
        return 0.0  # Already directly matched

    node = graph.nodes.get(path)
    if not node:
        return 0.0

    score = 0.0

    # Check if this file is imported by a direct match
    for imp_by in node.imported_by:
        if imp_by in direct_matches:
            score = max(score, 5.0)

    # Check if this file imports a direct match
    for imp in node.imports:
        if imp in direct_matches:
            score = max(score, 4.0)

    # Check 2-hop connections
    if score == 0.0:
        for imp in node.imports:
            dep_node = graph.nodes.get(imp)
            if dep_node:
                for dep_imp in dep_node.imports:
                    if dep_imp in direct_matches:
                        score = max(score, 2.0)
                        break
                for dep_imp_by in dep_node.imported_by:
                    if dep_imp_by in direct_matches:
                        score = max(score, 2.0)
                        break

    return score
