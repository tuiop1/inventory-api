from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from inventory_api.extensions import db


class Product(db.Model):
    __tablename__ = "products"

    __table_args__ = (CheckConstraint("stock >= 0", name="ck_products_stock"),)

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(100))

    stock: Mapped[int] = mapped_column(default=0)

    description: Mapped[str | None] = mapped_column(String(500))
