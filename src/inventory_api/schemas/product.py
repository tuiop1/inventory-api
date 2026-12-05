from pydantic import Field, field_validator

from inventory_api.schemas.common import (
    Description,
    EntityId,
    Name,
    PageQuery,
    RequestSchema,
    ResponseSchema,
    Stock,
)


class ProductCreate(RequestSchema):
    name: Name
    stock: Stock
    description: Description | None = None
    category_id: EntityId | None = None


class ProductReplace(ProductCreate):
    pass


class ProductPatch(RequestSchema):
    name: Name | None = None
    stock: Stock | None = None

    description: Description | None = None
    category_id: EntityId | None = None

    @field_validator("name", "stock")
    @classmethod
    def reject_null(cls, value: str | int | None) -> str | int:
        if value is None:
            raise ValueError("Field cannot be null")

        return value


class ProductResponse(ResponseSchema):
    id: int
    name: str
    stock: int
    description: str | None
    category_id: int | None


class ProductQuery(PageQuery):
    name: str | None = Field(default=None, max_length=100)
    category_id: EntityId | None = None
