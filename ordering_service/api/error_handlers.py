import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from domain.errors import (
    CustomerNotFoundError,
    DomainError,
    InvalidEmailError,
    InvalidQuantityError,
    ItemNotInCartError,
    MenuItemNotFoundError,
    MissingAddressError,
    PersistenceError,
    RestaurantNotFoundError,
    ServiceUnavailableError,
    UnknownDistrictError,
    OrderNotFoundError,
    InvalidPrepTimeError,
    MissingRejectionReasonError,
)

logger = logging.getLogger(__name__)

# docs/design/api.md, "Errors". Every other DomainError is a broken business rule: 409.
STATUS_CODES: dict[type[DomainError], int] = {
    InvalidEmailError: 400,
    UnknownDistrictError: 400,
    MissingAddressError: 400,
    InvalidQuantityError: 400,
    CustomerNotFoundError: 404,
    RestaurantNotFoundError: 404,
    MenuItemNotFoundError: 404,
    ItemNotInCartError: 404,
    ServiceUnavailableError: 503,
    OrderNotFoundError: 404,
    InvalidPrepTimeError: 400,
    MissingRejectionReasonError: 400,
}


def add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    def refuse(request: Request, error: DomainError) -> JSONResponse:
        status_code = STATUS_CODES.get(type(error), 409)
        logger.warning("Refused %s %s (%d): %s", request.method, request.url.path, status_code, error.message)
        return JSONResponse({"detail": error.message}, status_code)

    # the message has the file path, so it goes to the log and not to the user
    @app.exception_handler(PersistenceError)
    def storage_failed(request: Request, error: PersistenceError) -> JSONResponse:
        logger.error("%s %s: %s", request.method, request.url.path, error.message)
        return JSONResponse({"detail": "The data could not be read or saved."}, 500)

    # FastAPI answers 422 by default
    @app.exception_handler(RequestValidationError)
    def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        problems = [f"{'.'.join(str(part) for part in e['loc'][1:])}: {e['msg']}" for e in error.errors()]
        detail = "; ".join(problems)
        logger.warning("Refused %s %s (400): %s", request.method, request.url.path, detail)
        return JSONResponse({"detail": detail}, 400)
