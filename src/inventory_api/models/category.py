from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from inventory_api.extensions import db

if TYPE_CHECKING:
    from inventory_api.models.product import Product


class Category(db.Model):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("name", name="uq_categories_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(100))

    products: Mapped[list[Product]] = relationship(back_populates="category", passive_deletes=True)
