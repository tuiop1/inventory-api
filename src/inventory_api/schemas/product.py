from pydantic import BaseModel, Field, field_validator

from inventory_api.schemas.common import (
    Description,
    EntityId,
    Name,
    PageQuery,
    RequestSchema,
    ResponseSchema,
)


class ProductCreate(RequestSchema):
    name: Name
    description: Description | None = None
    category_id: EntityId | None = None


class ProductReplace(ProductCreate):
    pass


class ProductPatch(RequestSchema):
    name: Name | None = None
    description: Description | None = None
    category_id: EntityId | None = None

    @field_validator("name")
    @classmethod
    def reject_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Field cannot be null")

        return value


class ProductResponse(ResponseSchema):
    id: int
    name: str
    stock: int
    description: str | None
    category_id: int | None


class ProductPath(BaseModel):
    product_id: EntityId


class ProductQuery(PageQuery):
    name: str | None = Field(default=None, max_length=100)
    category_id: EntityId | None = None
