from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from inventory_api.extensions import db
from inventory_api.models.category import Category


class Product(db.Model):
    __tablename__ = "products"

    __table_args__ = (CheckConstraint("stock >= 0", name="ck_products_stock"),)

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(100))

    stock: Mapped[int] = mapped_column(default=0)

    description: Mapped[str | None] = mapped_column(String(500))

    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"),
        index=True,
    )

    category: Mapped[Category | None] = relationship(
        back_populates="products",
    )
