"""Implements CredentialProvider by reading a `.env`-populated environment."""

import os

from app.domain.errors import DomainError


class MissingCredentialError(DomainError):
    """A required secret was not configured. Names the variable, never a value."""


class EnvCredentialProvider:
    """The only module in the codebase that reads the environment for a secret."""

    def get_secret(self, name: str) -> str:
        value = os.environ.get(name, "").strip()
        if not value:
            # The name only. Printing the value here is how keys reach logs.
            raise MissingCredentialError(
                f"{name} is not set. Copy backend/.env.example to backend/.env and fill it in."
            )
        return value
