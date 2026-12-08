from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

# Upper bound of PostgreSQL INTEGER (int4, 2**31 - 1); Python ints are unbounded.
DB_INT_MAX = 2_147_483_647
MAX_PER_PAGE = 100

Name = Annotated[str, Field(min_length=1, max_length=100)]
Stock = Annotated[int, Field(ge=0, le=DB_INT_MAX)]
EntityId = Annotated[int, Field(ge=1, le=DB_INT_MAX)]
Description = Annotated[str, Field(max_length=500)]


class RequestSchema(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


class ResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _cap_per_page(value: int) -> int:
    return min(value, MAX_PER_PAGE)


class PageQuery(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    page: int = Field(default=1, ge=1)
    per_page: Annotated[int, Field(ge=1), AfterValidator(_cap_per_page)] = 20


class PageResponse[T](ResponseSchema):
    items: list[T]
    page: int
    per_page: int
    total: int
    pages: int
    next_page: int | None
