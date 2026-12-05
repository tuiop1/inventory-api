from flask.typing import ResponseReturnValue
from pydantic import ValidationError


def validation_error_response(exc: ValidationError) -> ResponseReturnValue:
    return {
        "message": "Validation failed",
        "errors": exc.errors(
            include_url=False,
            include_context=False,
            include_input=False,
        ),
    }, 400
