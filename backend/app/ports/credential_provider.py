"""The interface through which every secret in the system is obtained (ADR-0003)."""

from typing import Protocol


class CredentialProvider(Protocol):
    """One operation: resolve a named secret, or fail naming only the name."""

    def get_secret(self, name: str) -> str:
        """Return the secret stored under `name`, raising if it is absent."""
        ...
