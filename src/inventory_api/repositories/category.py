from flask_sqlalchemy.pagination import Pagination
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from inventory_api.extensions import db
from inventory_api.models.category import Category


class CategoryRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_by_id(self, category_id: int) -> Category | None:
        return self.session.get(Category, category_id)

    def find_by_id_with_products(
        self,
        category_id: int,
    ) -> Category | None:
        stmt = (
            select(Category)
            .where(Category.id == category_id)
            .options(selectinload(Category.products))
        )

        return self.session.scalars(stmt).one_or_none()

    def find_by_name(self, name: str) -> Category | None:
        stmt = select(Category).where(Category.name == name)

        return self.session.scalars(stmt).one_or_none()

    def find_page(
        self,
        *,
        category_id: int | None,
        name: str | None,
        page: int,
        per_page: int,
    ) -> Pagination:
        stmt = select(Category).order_by(Category.id)

        if category_id is not None:
            stmt = stmt.where(Category.id == category_id)

        if name:
            stmt = stmt.where(Category.name.icontains(name, autoescape=True))

        return db.paginate(
            stmt,
            page=page,
            per_page=per_page,
            max_per_page=100,
            error_out=False,
        )

    def add(self, category: Category) -> None:
        self.session.add(category)

    def delete(self, category: Category) -> None:
        self.session.delete(category)
