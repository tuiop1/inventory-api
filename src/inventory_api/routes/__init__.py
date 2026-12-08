from flask_openapi.types import ResponseDict

# ProblemDetail is registered under this name because create_app passes it to OpenAPI as
# validation_error_model; the library adds that model to components/schemas.
PROBLEM_SCHEMA_REF = "#/components/schemas/ProblemDetail"


def problem_responses(*statuses: int) -> ResponseDict:
    """OpenAPI docs for error statuses, all answered with an application/problem+json body."""
    return {
        status: {"content": {"application/problem+json": {"schema": {"$ref": PROBLEM_SCHEMA_REF}}}}
        for status in statuses
    }
