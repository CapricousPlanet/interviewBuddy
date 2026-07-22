"""One suite every CredentialProvider implementation must pass unchanged."""

import pytest

from app.adapters.credentials.env_credentials import (
    EnvCredentialProvider,
    MissingCredentialError,
)
from app.adapters.credentials.in_memory_credentials import InMemoryCredentialProvider

NAME = "LLM_API_KEY"
VALUE = "sk-REDACTED-EXAMPLE"


@pytest.fixture(params=["env", "in_memory"])
def provider(request, monkeypatch):
    if request.param == "env":
        monkeypatch.setenv(NAME, VALUE)
        return EnvCredentialProvider()
    return InMemoryCredentialProvider({NAME: VALUE})


@pytest.fixture(params=["env", "in_memory"])
def empty_provider(request, monkeypatch):
    if request.param == "env":
        monkeypatch.delenv(NAME, raising=False)
        return EnvCredentialProvider()
    return InMemoryCredentialProvider({})


def test_returns_the_configured_secret(provider):
    assert provider.get_secret(NAME) == VALUE


def test_a_missing_secret_fails_naming_the_variable_and_never_a_value(empty_provider):
    with pytest.raises(MissingCredentialError) as raised:
        empty_provider.get_secret(NAME)

    assert NAME in str(raised.value)
    assert VALUE not in str(raised.value)
