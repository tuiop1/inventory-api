from typing import Any

from flask_openapi.blueprint import APIBlueprint
from flask_openapi.models.tag import Tag

from inventory_api.dependencies import get_inventory_service
from inventory_api.routes import problem_responses
from inventory_api.schemas.product import ProductPath
from inventory_api.schemas.stock_movement import StockMovementCreate, StockMovementResponse

stock_movements_bp = APIBlueprint(
    "stock_movements",
    __name__,
    url_prefix="/api/v1/products/<int:product_id>/stock-movements",
    abp_tags=[Tag(name="Stock movements")],
    abp_responses=problem_responses(400),
)


@stock_movements_bp.post(
    "",
    summary="Register a stock movement (idempotent per operation_id)",
    responses={
        200: StockMovementResponse,
        201: StockMovementResponse,
        **problem_responses(404, 409),
    },
)
def create_stock_movement(
    path: ProductPath, body: StockMovementCreate
) -> tuple[dict[str, Any], int]:
    stock_movement, created = get_inventory_service().register_movement(path.product_id, body)

    status = 201 if created else 200

    return StockMovementResponse.model_validate(stock_movement).model_dump(mode="json"), status
