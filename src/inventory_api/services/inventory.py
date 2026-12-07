from sqlalchemy.orm import Session

from inventory_api.exceptions import (
    IdempotencyConflictError,
    InsufficientStockError,
    ProductNotFoundError,
    StockLimitExceededError,
)
from inventory_api.models.stock_movement import StockMovement
from inventory_api.repositories.product import ProductRepository
from inventory_api.repositories.stock_movement import StockMovementRepository
from inventory_api.schemas.common import DB_INT_MAX
from inventory_api.schemas.stock_movement import StockMovementCreate


class InventoryService:
    def __init__(
        self,
        session: Session,
        movement_repository: StockMovementRepository,
        product_repository: ProductRepository,
    ) -> None:

        self.session = session
        self.movement_repository = movement_repository
        self.product_repository = product_repository

    def register_movement(
        self, product_id: int, dto: StockMovementCreate
    ) -> tuple[StockMovement, bool]:

        with self.session.begin():
            product = self.product_repository.find_by_id_for_update(product_id)

            if product is None:
                raise ProductNotFoundError()

            existing = self.movement_repository.find_by_operation_id(
                product_id=product_id, operation_id=dto.operation_id
            )

            if existing is not None:
                if existing.delta != dto.delta:
                    raise IdempotencyConflictError(
                        "Operation ID already used with a different delta"
                    )
                return existing, False

            new_stock = product.stock + dto.delta

            if new_stock < 0:
                raise InsufficientStockError("Insufficient stock")

            if new_stock > DB_INT_MAX:
                raise StockLimitExceededError("Maximum stock exceeded")

            product.stock = new_stock

            stock_movement = StockMovement(**dto.model_dump())
            stock_movement.product_id = product_id
            stock_movement.stock_after = new_stock

            self.movement_repository.add(stock_movement)

            return stock_movement, True
