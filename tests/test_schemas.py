from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from inventory_api.schemas.category import CategoryPatch, CategoryQuery
from inventory_api.schemas.common import PageResponse
from inventory_api.schemas.product import ProductCreate, ProductPatch, ProductQuery, ProductResponse


def test_product_create_trims_strings():
    product = ProductCreate.model_validate(
        {"name": " Wrench ", "stock": 3, "description": " Adjustable wrench "}
    )

    assert product.name == "Wrench"
    assert product.description == "Adjustable wrench"
    assert product.category_id is None


@pytest.mark.parametrize("changes", [{"stock": "3"}, {"unknown": True}])
def test_product_create_rejects_invalid_input(changes):
    with pytest.raises(ValidationError) as exc:
        ProductCreate.model_validate({"name": "Wrench", "stock": 3, **changes})

    assert exc.value.errors()[0]["loc"] == tuple(changes)


def test_product_patch_keeps_explicit_null_and_omits_unsupplied_fields():
    patch = ProductPatch.model_validate({"description": None, "category_id": None})

    assert patch.model_dump(exclude_unset=True) == {"description": None, "category_id": None}


@pytest.mark.parametrize(
    ("schema", "field"),
    [(ProductPatch, "name"), (ProductPatch, "stock"), (CategoryPatch, "name")],
)
def test_patch_rejects_explicit_null_for_required_fields(schema, field):
    assert schema.model_validate({}).model_dump(exclude_unset=True) == {}

    with pytest.raises(ValidationError) as exc:
        schema.model_validate({field: None})

    assert exc.value.errors()[0]["loc"] == (field,)


def test_product_query_parses_numeric_strings_and_applies_defaults():
    query = ProductQuery.model_validate({"page": "2", "category_id": "7"})

    assert query.model_dump() == {"page": 2, "per_page": 20, "name": None, "category_id": 7}


def test_category_query_trims_name():
    query = CategoryQuery.model_validate({"name": " Tools "})

    assert query.name == "Tools"


def test_page_response_reads_items_and_next_page_from_attributes():
    product = SimpleNamespace(id=1, name="Wrench", stock=3, description=None, category_id=None)
    page = SimpleNamespace(items=[product], page=1, per_page=1, total=2, pages=2, next_num=2)

    response = PageResponse[ProductResponse].model_validate(page)

    assert isinstance(response.items[0], ProductResponse)
    assert response.model_dump(mode="json") == {
        "items": [vars(product)],
        "page": 1,
        "per_page": 1,
        "total": 2,
        "pages": 2,
        "next_page": 2,
    }
