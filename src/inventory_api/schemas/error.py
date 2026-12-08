from pydantic import BaseModel


class FieldError(BaseModel):
    loc: list[str | int]
    type: str
    msg: str


class ProblemDetail(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str
    code: str
    request_id: str | None = None
    errors: list[FieldError] | None = None
