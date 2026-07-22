"""Implements CredentialProvider from a dict supplied at construction."""

from app.adapters.credentials.env_credentials import MissingCredentialError


class InMemoryCredentialProvider:
    """The second implementation the credential contract test runs against."""

    def __init__(self, secrets: dict[str, str] | None = None) -> None:
        self._secrets = dict(secrets or {})

    def get_secret(self, name: str) -> str:
        value = self._secrets.get(name, "").strip()
        if not value:
            raise MissingCredentialError(f"{name} is not set.")
        return value
