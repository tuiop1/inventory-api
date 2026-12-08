from unittest.mock import MagicMock, create_autospec

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from inventory_api.exceptions import CategoryAlreadyExistsError, CategoryNotFoundError
from inventory_api.models import Category
from inventory_api.repositories.category import CategoryRepository
from inventory_api.schemas.category import CategoryCreate, CategoryPatch, CategoryQuery
from inventory_api.services.category import CategoryService


@pytest.fixture
def session() -> MagicMock:
    return create_autospec(Session, instance=True)


@pytest.fixture
def category_repository() -> MagicMock:
    return create_autospec(CategoryRepository, instance=True)


@pytest.fixture
def service(session: MagicMock, category_repository: MagicMock) -> CategoryService:
    return CategoryService(session, category_repository)


def make_category(category_id: int = 1, name: str = "Tools") -> Category:
    category = Category()
    category.id = category_id
    category.name = name
    return category


def fail_commit(session: MagicMock) -> None:
    """Make the `with session.begin()` block fail on exit, as a commit-time flush would."""
    error = IntegrityError("INSERT ...", {}, Exception("unique violation"))
    session.begin.return_value.__exit__.side_effect = error


def test_list_categories_passes_query_to_repository(service, category_repository):
    query = CategoryQuery(id=3, name="too", page=2, per_page=10)

    page = service.list_categories(query)

    category_repository.find_page.assert_called_once_with(
        category_id=3, name="too", page=2, per_page=10
    )
    assert page is category_repository.find_page.return_value


def test_get_category_loads_products_eagerly(service, category_repository):
    category = make_category()
    category_repository.find_by_id_with_products.return_value = category

    assert service.get_category(1) is category
    category_repository.find_by_id_with_products.assert_called_once_with(1)


def test_get_category_missing_raises_not_found(service, category_repository):
    category_repository.find_by_id_with_products.return_value = None

    with pytest.raises(CategoryNotFoundError):
        service.get_category(1)


def test_create_category_free_name_adds_category(service, session, category_repository):
    category_repository.find_by_name.return_value = None

    category = service.create_category(CategoryCreate(name="Tools"))

    session.begin.assert_called_once()
    category_repository.find_by_name.assert_called_once_with("Tools")
    category_repository.add.assert_called_once_with(category)
    assert category.name == "Tools"


def test_create_category_duplicate_name_raises_and_does_not_add(service, category_repository):
    category_repository.find_by_name.return_value = make_category()

    with pytest.raises(CategoryAlreadyExistsError):
        service.create_category(CategoryCreate(name="Tools"))

    category_repository.add.assert_not_called()


def test_create_category_unique_violation_on_commit_raises_already_exists(
    service, session, category_repository
):
    category_repository.find_by_name.return_value = None
    fail_commit(session)

    with pytest.raises(CategoryAlreadyExistsError) as exc_info:
        service.create_category(CategoryCreate(name="Tools"))

    assert isinstance(exc_info.value.__cause__, IntegrityError)


def test_update_category_unique_violation_on_commit_raises_already_exists(
    service, session, category_repository
):
    category_repository.find_by_id.return_value = make_category()
    category_repository.find_by_name.return_value = None
    fail_commit(session)

    with pytest.raises(CategoryAlreadyExistsError):
        service.update_category(1, CategoryCreate(name="Hardware"))


def test_update_category_free_name_renames(service, session, category_repository):
    category = make_category()
    category_repository.find_by_id.return_value = category
    category_repository.find_by_name.return_value = None

    result = service.update_category(1, CategoryCreate(name="Hardware"))

    session.begin.assert_called_once()
    assert result is category
    assert category.name == "Hardware"


def test_update_category_same_name_is_allowed(service, category_repository):
    category = make_category()
    category_repository.find_by_id.return_value = category
    category_repository.find_by_name.return_value = category

    result = service.update_category(1, CategoryCreate(name="Tools"))

    assert result.name == "Tools"


def test_update_category_name_taken_by_other_raises(service, category_repository):
    category = make_category()
    category_repository.find_by_id.return_value = category
    category_repository.find_by_name.return_value = make_category(category_id=2, name="Hardware")

    with pytest.raises(CategoryAlreadyExistsError):
        service.update_category(1, CategoryCreate(name="Hardware"))

    assert category.name == "Tools"


def test_update_category_patch_without_name_leaves_category_unchanged(service, category_repository):
    category = make_category()
    category_repository.find_by_id.return_value = category

    result = service.update_category(1, CategoryPatch())

    category_repository.find_by_name.assert_not_called()
    assert result.name == "Tools"


def test_update_category_missing_raises_not_found(service, category_repository):
    category_repository.find_by_id.return_value = None

    with pytest.raises(CategoryNotFoundError):
        service.update_category(1, CategoryCreate(name="Hardware"))


def test_delete_category_deletes_in_transaction(service, session, category_repository):
    category = make_category()
    category_repository.find_by_id.return_value = category

    service.delete_category(1)

    session.begin.assert_called_once()
    category_repository.delete.assert_called_once_with(category)


def test_delete_category_missing_raises_and_does_not_delete(service, category_repository):
    category_repository.find_by_id.return_value = None

    with pytest.raises(CategoryNotFoundError):
        service.delete_category(1)

    category_repository.delete.assert_not_called()
