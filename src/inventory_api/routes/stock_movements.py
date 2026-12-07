from flask import Blueprint, request
from flask.typing import ResponseReturnValue
from pydantic import ValidationError

from inventory_api.dependencies import get_inventory_service
from inventory_api.exceptions import (
    IdempotencyConflictError,
    InsufficientStockError,
    ProductNotFoundError,
    StockLimitExceededError,
)
from inventory_api.routes import validation_error_response
from inventory_api.schemas.stock_movement import StockMovementCreate, StockMovementResponse

stock_movements_bp = Blueprint("stock_movements", __name__)


@stock_movements_bp.post("")
def create_stock_movement(product_id: int) -> ResponseReturnValue:
    try:
        dto = StockMovementCreate.model_validate(request.get_json())

    except ValidationError as exc:
        return validation_error_response(exc)

    try:
        stock_movement, created = get_inventory_service().register_movement(product_id, dto)

    except ProductNotFoundError as exc:
        return {"message": str(exc)}, 404

    except (
        InsufficientStockError,
        StockLimitExceededError,
        IdempotencyConflictError,
    ) as exc:
        return {"message": str(exc)}, 409

    return StockMovementResponse.model_validate(stock_movement).model_dump(
        mode="json"
    ), 201 if created else 200
