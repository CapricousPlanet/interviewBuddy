"""The failures every layer speaks in, one per `Error.code` in the contract."""

# These carry a message that is safe to show a user verbatim. They never carry
# provider response detail, a stack trace, or a credential (architecture.md §6).


class DomainError(Exception):
    """Base class for failures the API can turn into a contract error body."""

    code = "invalid_request"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    """The group or question does not exist."""

    code = "not_found"


class InvalidRequestError(DomainError):
    """The request was well-formed but its contents were not usable."""

    code = "invalid_request"


class ProviderUnavailableError(DomainError):
    """The model provider could not be reached or refused the request."""

    code = "provider_unavailable"
