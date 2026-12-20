"""Runtime configuration, loaded from the environment."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field


@dataclass
class Settings:
    provider: str = "anthropic"
    model: str = ""
    max_steps: int = 5
    test_timeout_seconds: int = 120
    test_command: str = field(
        default_factory=lambda: f"{sys.executable} -m pytest -q")

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            provider=os.environ.get("BUGFIX_PROVIDER", "anthropic"),
            model=os.environ.get("BUGFIX_MODEL", ""),
            max_steps=int(os.environ.get("BUGFIX_MAX_STEPS", "5")),
        )

    def api_key(self) -> str:
        env_name = {
            "anthropic": "ANTHROPIC_API_KEY",
            "openai": "OPENAI_API_KEY",
        }.get(self.provider)
        if env_name is None:
            return ""
        return os.environ.get(env_name, "")
