from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from inventory_api.exceptions import (
    CategoryNotFoundError,
    ProductHasMovementsError,
    ProductNotFoundError,
)
from inventory_api.models.product import Product
from inventory_api.repositories.category import CategoryRepository
from inventory_api.repositories.pagination import Page
from inventory_api.repositories.product import ProductRepository
from inventory_api.schemas.product import ProductCreate, ProductPatch, ProductQuery


class ProductService:
    def __init__(
        self,
        session: Session,
        product_repository: ProductRepository,
        category_repository: CategoryRepository,
    ):
        self.session = session
        self.product_repository = product_repository
        self.category_repository = category_repository

    def list_products(self, query: ProductQuery) -> Page[Product]:
        return self.product_repository.find_page(
            name=query.name,
            category_id=query.category_id,
            page=query.page,
            per_page=query.per_page,
        )

    def get_product(self, product_id: int) -> Product:
        product = self.product_repository.find_by_id(product_id)

        if product is None:
            raise ProductNotFoundError()

        return product

    def create_product(self, dto: ProductCreate) -> Product:
        with self.session.begin():
            product = Product()

            self._apply_product_changes(product, dto)

            self.product_repository.add(product)

        return product

    def replace_product(self, product_id: int, dto: ProductCreate) -> Product:
        with self.session.begin():
            product = self.get_product(product_id)

            self._apply_product_changes(product, dto)

        return product

    def update_product(self, product_id: int, dto: ProductPatch) -> Product:
        with self.session.begin():
            product = self.get_product(product_id)

            self._apply_product_changes(product, dto)

        return product

    def delete_product(self, product_id: int) -> None:
        try:
            with self.session.begin():
                product = self.get_product(product_id)

                self.product_repository.delete(product)
        # stock_movements.product_id is ON DELETE RESTRICT, the only constraint a product
        # DELETE can violate. The DB check also covers a movement inserted concurrently.
        except IntegrityError as exc:
            raise ProductHasMovementsError() from exc

    def _apply_product_changes(self, product: Product, dto: ProductCreate | ProductPatch) -> None:
        changes = dto.model_dump(exclude_unset=isinstance(dto, ProductPatch))

        if "category_id" in changes:
            category_id = changes.pop("category_id")
            category = None

            if category_id is not None:
                category = self.category_repository.find_by_id(category_id)

                if category is None:
                    raise CategoryNotFoundError()

            product.category = category

        for field, value in changes.items():
            setattr(product, field, value)
