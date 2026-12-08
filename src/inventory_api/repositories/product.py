from sqlalchemy import select
from sqlalchemy.orm import Session

from inventory_api.models.product import Product
from inventory_api.repositories.pagination import Page, paginate


class ProductRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_by_id(self, product_id: int) -> Product | None:
        return self.session.get(Product, product_id)

    def add(self, product: Product) -> None:
        self.session.add(product)

    def delete(self, product: Product) -> None:
        self.session.delete(product)

    def find_by_name(self, product_name: str) -> list[Product]:
        stmt = (
            select(Product)
            .where(Product.name.icontains(product_name, autoescape=True))
            .order_by(Product.id)
        )

        return list(self.session.scalars(stmt).all())

    def find_by_id_for_update(self, product_id: int) -> Product | None:
        stmt = (
            select(Product)
            .where(Product.id == product_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        return self.session.scalars(stmt).one_or_none()

    def find_page(
        self,
        *,
        name: str | None,
        category_id: int | None,
        page: int,
        per_page: int,
    ) -> Page[Product]:
        stmt = select(Product).order_by(Product.id)

        if name:
            stmt = stmt.where(Product.name.icontains(name, autoescape=True))

        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)

        return paginate(self.session, stmt, page=page, per_page=per_page)
