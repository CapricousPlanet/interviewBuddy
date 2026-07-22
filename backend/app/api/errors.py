"""Turns every failure into the one error body the contract defines."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.schemas import Error
from app.domain.errors import DomainError

_STATUS: dict[str, int] = {
    "not_found": 404,
    "invalid_request": 422,
    "provider_unavailable": 503,
}


def install_error_handlers(app: FastAPI) -> None:
    """Register the handlers that keep every non-2xx body shaped like `Error`."""

    @app.exception_handler(DomainError)
    async def _domain(_: Request, error: DomainError) -> JSONResponse:
        return _body(error.code, error.message)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, error: RequestValidationError) -> JSONResponse:
        # FastAPI's default 422 body is its own shape, not the contract's.
        return _body("invalid_request", _first_message(error))

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, error: StarletteHTTPException) -> JSONResponse:
        code = "not_found" if error.status_code == 404 else "invalid_request"
        return JSONResponse(
            status_code=error.status_code,
            content=Error(code=code, message=str(error.detail)).model_dump(),
        )


def _body(code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=_STATUS[code],
        content=Error(code=code, message=message).model_dump(),
    )


def _first_message(error: RequestValidationError) -> str:
    problems = error.errors()
    if not problems:
        return "The request body failed validation."
    first = problems[0]
    field = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
    reason = first.get("msg", "is invalid")
    return f"{field or 'The request'}: {reason}."
