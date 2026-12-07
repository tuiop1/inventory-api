from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from inventory_api.models.stock_movement import StockMovement


class StockMovementRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, movement: StockMovement) -> None:
        self.session.add(movement)

    def find_by_operation_id(self, *, product_id: int, operation_id: UUID) -> StockMovement | None:

        stmt = select(StockMovement).where(
            StockMovement.product_id == product_id, StockMovement.operation_id == operation_id
        )
        return self.session.scalars(stmt).one_or_none()
