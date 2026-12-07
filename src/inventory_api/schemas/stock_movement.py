from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from inventory_api.schemas.common import DB_INT_MAX, RequestSchema, ResponseSchema


class StockMovementCreate(RequestSchema):
    operation_id: UUID = Field(strict=False)

    delta: int = Field(
        ge=-DB_INT_MAX,
        le=DB_INT_MAX,
    )

    @field_validator("delta")
    @classmethod
    def validate_delta(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Delta cannot be zero")

        return value


class StockMovementResponse(ResponseSchema):
    id: int
    product_id: int
    operation_id: UUID
    delta: int
    stock_after: int
    created_at: datetime
