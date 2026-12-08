from pydantic import BaseModel, Field, field_validator

from inventory_api.schemas.common import EntityId, Name, PageQuery, RequestSchema, ResponseSchema


class CategoryCreate(RequestSchema):
    name: Name


class CategoryPatch(RequestSchema):
    name: Name | None = None

    @field_validator("name")
    @classmethod
    def reject_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Field cannot be null")

        return value


class CategoryResponse(ResponseSchema):
    id: int
    name: str


class ProductSummary(ResponseSchema):
    id: int
    name: str
    stock: int


class CategoryDetailResponse(CategoryResponse):
    products: list[ProductSummary]


class CategoryPath(BaseModel):
    category_id: EntityId


class CategoryQuery(PageQuery):
    id: EntityId | None = None
    name: str | None = Field(default=None, max_length=100)
