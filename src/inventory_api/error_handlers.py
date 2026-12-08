from http import HTTPStatus

from flask import Flask, current_app, g
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException
from werkzeug.wrappers import Response

from inventory_api.exceptions import (
    CategoryAlreadyExistsError,
    CategoryNotFoundError,
    ConflictError,
    IdempotencyConflictError,
    InsufficientStockError,
    ProductHasMovementsError,
    ProductNotFoundError,
    ResourceNotFoundError,
    StockLimitExceededError,
)
from inventory_api.schemas.error import FieldError, ProblemDetail

ERROR_CODES = {
    ProductNotFoundError: "product_not_found",
    CategoryNotFoundError: "category_not_found",
    CategoryAlreadyExistsError: "category_already_exists",
    ProductHasMovementsError: "product_has_movements",
    InsufficientStockError: "insufficient_stock",
    StockLimitExceededError: "stock_limit_exceeded",
    IdempotencyConflictError: "idempotency_conflict",
}


def problem_response(
    status: int,
    detail: str,
    code: str,
    *,
    errors: list[FieldError] | None = None,
    response: Response | None = None,
) -> Response:
    problem = ProblemDetail(
        title=HTTPStatus(status).phrase,
        status=status,
        detail=detail,
        code=code,
        request_id=getattr(g, "request_id", None),
        errors=errors,
    )

    if response is None:
        response = current_app.response_class(status=status)

    response.set_data(problem.model_dump_json(exclude_none=True))

    response.content_type = "application/problem+json"

    return response


def validation_error_response(exc: ValidationError) -> Response:
    """flask-openapi's validation_error_callback: request validation failed -> 400 problem."""
    errors = [
        FieldError(loc=list(error["loc"]), type=error["type"], msg=error["msg"])
        for error in exc.errors(include_url=False, include_context=False, include_input=False)
    ]

    return problem_response(400, "Request validation failed", "validation_error", errors=errors)


def handle_not_found(exc: ResourceNotFoundError) -> Response:
    return problem_response(
        404,
        str(exc),
        ERROR_CODES.get(type(exc), "not_found"),
    )


def handle_conflict(exc: ConflictError) -> Response:
    return problem_response(
        409,
        str(exc),
        ERROR_CODES.get(type(exc), "conflict"),
    )


def handle_http_exception(exc: HTTPException) -> Response:
    response = exc.get_response()
    status = response.status_code

    detail = "An internal server error occurred" if status >= 500 else str(exc.description)

    return problem_response(
        status,
        detail,
        f"http_{status}",
        response=response,
    )


def register_error_handlers(app: Flask) -> None:
    app.register_error_handler(
        ResourceNotFoundError,
        handle_not_found,
    )

    app.register_error_handler(
        ConflictError,
        handle_conflict,
    )

    app.register_error_handler(
        HTTPException,
        handle_http_exception,
    )
