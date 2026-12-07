from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from inventory_api.extensions import db


class StockMovement(db.Model):
    __tablename__ = "stock_movements"

    __table_args__ = (
        CheckConstraint(
            "delta <> 0",
            name="ck_movements_nonzero_delta",
        ),
        CheckConstraint("stock_after >= 0", name="ck_movements_nonnegative_stock"),
        UniqueConstraint("product_id", "operation_id", name="uq_movements_operation"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", name="fk_movements_product_id", ondelete="RESTRICT"),
        index=True,
    )

    operation_id: Mapped[UUID]

    delta: Mapped[int]

    stock_after: Mapped[int]

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
