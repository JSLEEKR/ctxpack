"""Configuration management for ctxpack."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


CONFIG_FILE = ".ctxpack/config.json"

DEFAULT_BUDGET = 100_000
DEFAULT_THRESHOLD = 20.0
DEFAULT_FORMAT = "plain"
DEFAULT_DEPTH = 2


@dataclass
class Config:
    """Configuration for ctxpack."""

    budget: int = DEFAULT_BUDGET
    threshold: float = DEFAULT_THRESHOLD
    format: str = DEFAULT_FORMAT
    depth: int = DEFAULT_DEPTH
    exclude_patterns: List[str] = field(default_factory=list)
    lang_filter: Optional[str] = None

    def validate(self) -> List[str]:
        """Validate configuration. Returns list of error messages."""
        errors: List[str] = []

        if self.budget <= 0:
            errors.append("Token budget must be positive")

        if not (0 <= self.threshold <= 100):
            errors.append("Threshold must be between 0 and 100")

        if self.format not in ("plain", "xml", "markdown", "md", "text"):
            errors.append(f"Unsupported format: {self.format}")

        if self.depth < 1 or self.depth > 10:
            errors.append("Depth must be between 1 and 10")

        return errors

    def to_dict(self) -> dict:
        """Serialize to dict."""
        return {
            "budget": self.budget,
            "threshold": self.threshold,
            "format": self.format,
            "depth": self.depth,
            "exclude_patterns": self.exclude_patterns,
            "lang_filter": self.lang_filter,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Config":
        """Deserialize from dict."""
        return cls(
            budget=data.get("budget", DEFAULT_BUDGET),
            threshold=data.get("threshold", DEFAULT_THRESHOLD),
            format=data.get("format", DEFAULT_FORMAT),
            depth=data.get("depth", DEFAULT_DEPTH),
            exclude_patterns=data.get("exclude_patterns", []),
            lang_filter=data.get("lang_filter"),
        )


def load_config(project_root: str) -> Config:
    """Load config from project, falling back to defaults."""
    config_path = Path(project_root) / CONFIG_FILE
    if config_path.exists():
        try:
            content = config_path.read_text(encoding="utf-8")
            data = json.loads(content)
            return Config.from_dict(data)
        except (json.JSONDecodeError, OSError):
            pass
    return Config()


def save_config(config: Config, project_root: str) -> Path:
    """Save config to project."""
    config_path = Path(project_root) / CONFIG_FILE
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(config.to_dict(), indent=2),
        encoding="utf-8",
    )
    return config_path
