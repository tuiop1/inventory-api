from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from inventory_api.exceptions import CategoryAlreadyExistsError, CategoryNotFoundError
from inventory_api.models.category import Category
from inventory_api.repositories.category import CategoryRepository
from inventory_api.repositories.pagination import Page
from inventory_api.schemas.category import CategoryCreate, CategoryPatch, CategoryQuery


class CategoryService:
    def __init__(self, session: Session, category_repository: CategoryRepository):
        self.session = session
        self.category_repository = category_repository

    def list_categories(self, query: CategoryQuery) -> Page[Category]:
        return self.category_repository.find_page(
            category_id=query.id,
            name=query.name,
            page=query.page,
            per_page=query.per_page,
        )

    def get_category(self, category_id: int) -> Category:
        category = self.category_repository.find_by_id_with_products(category_id)

        if category is None:
            raise CategoryNotFoundError()

        return category

    def create_category(self, dto: CategoryCreate) -> Category:
        try:
            with self.session.begin():
                self._ensure_name_available(dto.name)

                category = Category()
                category.name = dto.name

                self.category_repository.add(category)
        # The pre-check can't stop a concurrent insert of the same name; the UNIQUE constraint
        # does. Name uniqueness is the only constraint this write can violate.
        except IntegrityError as exc:
            raise CategoryAlreadyExistsError() from exc

        return category

    def update_category(self, category_id: int, dto: CategoryCreate | CategoryPatch) -> Category:
        try:
            with self.session.begin():
                category = self._require_category(category_id)

                if dto.name is not None:
                    self._ensure_name_available(dto.name, current=category)

                    category.name = dto.name
        # Same race as in create_category.
        except IntegrityError as exc:
            raise CategoryAlreadyExistsError() from exc

        return category

    def delete_category(self, category_id: int) -> None:
        with self.session.begin():
            category = self._require_category(category_id)

            self.category_repository.delete(category)

    def _require_category(self, category_id: int) -> Category:
        category = self.category_repository.find_by_id(category_id)

        if category is None:
            raise CategoryNotFoundError()

        return category

    def _ensure_name_available(self, name: str, current: Category | None = None) -> None:
        existing = self.category_repository.find_by_name(name)

        if existing is not None and existing is not current:
            raise CategoryAlreadyExistsError()
