from unittest.mock import MagicMock, create_autospec

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from inventory_api.exceptions import (
    CategoryNotFoundError,
    ProductHasMovementsError,
    ProductNotFoundError,
)
from inventory_api.models import Category, Product
from inventory_api.repositories.category import CategoryRepository
from inventory_api.repositories.product import ProductRepository
from inventory_api.schemas.product import ProductCreate, ProductPatch, ProductQuery
from inventory_api.services.product import ProductService


@pytest.fixture
def session() -> MagicMock:
    return create_autospec(Session, instance=True)


@pytest.fixture
def product_repository() -> MagicMock:
    return create_autospec(ProductRepository, instance=True)


@pytest.fixture
def category_repository() -> MagicMock:
    return create_autospec(CategoryRepository, instance=True)


@pytest.fixture
def service(
    session: MagicMock,
    product_repository: MagicMock,
    category_repository: MagicMock,
) -> ProductService:
    return ProductService(session, product_repository, category_repository)


def make_product(category: Category | None = None) -> Product:
    product = Product()
    product.id = 1
    product.name = "Wrench"
    product.stock = 3
    product.description = "Adjustable wrench"
    product.category = category
    return product


def make_category(category_id: int = 7) -> Category:
    category = Category()
    category.id = category_id
    category.name = "Tools"
    return category


def test_list_products_passes_query_to_repository(service, product_repository):
    query = ProductQuery(name="wre", category_id=7, page=2, per_page=10)

    page = service.list_products(query)

    product_repository.find_page.assert_called_once_with(
        name="wre", category_id=7, page=2, per_page=10
    )
    assert page is product_repository.find_page.return_value


def test_get_product_existing_returns_product(service, product_repository):
    product = make_product()
    product_repository.find_by_id.return_value = product

    assert service.get_product(1) is product
    product_repository.find_by_id.assert_called_once_with(1)


def test_get_product_missing_raises_not_found(service, product_repository):
    product_repository.find_by_id.return_value = None

    with pytest.raises(ProductNotFoundError):
        service.get_product(1)


def test_create_product_adds_product_in_transaction(
    service, session, product_repository, category_repository
):
    category = make_category()
    category_repository.find_by_id.return_value = category
    dto = ProductCreate(name="Hammer", description="Claw hammer", category_id=7)

    product = service.create_product(dto)

    session.begin.assert_called_once()
    product_repository.add.assert_called_once_with(product)
    category_repository.find_by_id.assert_called_once_with(7)
    assert product.name == "Hammer"
    assert product.description == "Claw hammer"
    assert product.category is category


def test_create_product_without_category_skips_category_lookup(
    service, product_repository, category_repository
):
    product = service.create_product(ProductCreate(name="Hammer"))

    category_repository.find_by_id.assert_not_called()
    product_repository.add.assert_called_once_with(product)
    assert product.category is None


def test_create_product_unknown_category_raises_and_does_not_add(
    service, product_repository, category_repository
):
    category_repository.find_by_id.return_value = None
    dto = ProductCreate(name="Hammer", category_id=99)

    with pytest.raises(CategoryNotFoundError):
        service.create_product(dto)

    product_repository.add.assert_not_called()


def test_replace_product_resets_omitted_optional_fields_and_keeps_stock(
    service, session, product_repository
):
    product = make_product(category=make_category())
    product_repository.find_by_id.return_value = product

    result = service.replace_product(1, ProductCreate(name="Hammer"))

    session.begin.assert_called_once()
    assert result is product
    assert product.name == "Hammer"
    assert product.stock == 3
    assert product.description is None
    assert product.category is None


def test_replace_product_missing_raises_not_found(service, product_repository):
    product_repository.find_by_id.return_value = None

    with pytest.raises(ProductNotFoundError):
        service.replace_product(1, ProductCreate(name="Hammer"))


def test_update_product_changes_only_provided_fields(
    service, session, product_repository, category_repository
):
    category = make_category()
    product = make_product(category=category)
    product_repository.find_by_id.return_value = product

    result = service.update_product(1, ProductPatch(description="Steel wrench"))

    session.begin.assert_called_once()
    category_repository.find_by_id.assert_not_called()
    assert result is product
    assert product.description == "Steel wrench"
    assert product.name == "Wrench"
    assert product.stock == 3
    assert product.category is category


def test_update_product_explicit_null_category_clears_category(
    service, product_repository, category_repository
):
    product = make_product(category=make_category())
    product_repository.find_by_id.return_value = product

    service.update_product(1, ProductPatch(category_id=None))

    category_repository.find_by_id.assert_not_called()
    assert product.category is None


def test_update_product_unknown_category_raises_not_found(
    service, product_repository, category_repository
):
    product_repository.find_by_id.return_value = make_product()
    category_repository.find_by_id.return_value = None

    with pytest.raises(CategoryNotFoundError):
        service.update_product(1, ProductPatch(category_id=99))


def test_update_product_missing_raises_not_found(service, product_repository):
    product_repository.find_by_id.return_value = None

    with pytest.raises(ProductNotFoundError):
        service.update_product(1, ProductPatch(description="Steel wrench"))


def test_delete_product_deletes_in_transaction(service, session, product_repository):
    product = make_product()
    product_repository.find_by_id.return_value = product

    service.delete_product(1)

    session.begin.assert_called_once()
    product_repository.delete.assert_called_once_with(product)


def test_delete_product_with_movements_raises_has_movements(service, session, product_repository):
    product_repository.find_by_id.return_value = make_product()
    # The FK violation surfaces when the `with session.begin()` block commits on exit.
    error = IntegrityError("DELETE ...", {}, Exception("foreign key violation"))
    session.begin.return_value.__exit__.side_effect = error

    with pytest.raises(ProductHasMovementsError) as exc_info:
        service.delete_product(1)

    assert exc_info.value.__cause__ is error


def test_delete_product_missing_raises_and_does_not_delete(service, product_repository):
    product_repository.find_by_id.return_value = None

    with pytest.raises(ProductNotFoundError):
        service.delete_product(1)

    product_repository.delete.assert_not_called()
