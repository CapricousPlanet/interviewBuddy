"""The backend's entire configuration surface, read from the environment."""

# Mirrors architecture.md §5. Nothing else in the backend reads os.environ,
# except adapters/credentials/, which is the only place a *secret* is read.
# No secret value ever appears in this module (ADR-0003), and no model ID
# literal appears anywhere but the default below (ADR-0005).

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_DATABASE_URL = "sqlite:///./data/interviewbuddy.db"

# The name is vendor-neutral on purpose: swapping vendors changes LLM_PROVIDER,
# not the name of the secret (ADR-0003).
LLM_API_KEY_NAME = "LLM_API_KEY"


@dataclass(frozen=True)
class Config:
    """Every environment variable this process reads, with its default."""

    llm_provider: str = "anthropic"
    llm_model: str = "claude-opus-4-8"
    llm_effort: str = "high"
    credential_provider: str = "env"
    database_url: str = DEFAULT_DATABASE_URL
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:5173"])

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            llm_provider=os.environ.get("LLM_PROVIDER", "anthropic").strip().lower(),
            llm_model=os.environ.get("LLM_MODEL", "claude-opus-4-8").strip(),
            llm_effort=os.environ.get("LLM_EFFORT", "high").strip().lower(),
            credential_provider=os.environ.get("CREDENTIAL_PROVIDER", "env").strip().lower(),
            database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL).strip(),
            cors_origins=_origins(os.environ.get("CORS_ORIGINS", "http://localhost:5173")),
        )

    @property
    def database_path(self) -> Path:
        """The SQLite file `database_url` points at."""
        prefix = "sqlite:///"
        if not self.database_url.startswith(prefix):
            raise ValueError(
                f"DATABASE_URL must start with {prefix!r}; SQLite is the only v1 store."
            )
        return Path(self.database_url[len(prefix) :]).expanduser()


def _origins(raw: str) -> list[str]:
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
