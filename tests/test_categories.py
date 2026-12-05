import pytest

from inventory_api.extensions import db
from inventory_api.models import Category

CATEGORIES_URL = "/api/v1/categories"


@pytest.fixture
def categories(app, db_tables):
    with app.app_context():
        records = []
        for name in ("Kitchen", "Electronics", "Electronic Parts", "100% Electric"):
            category = Category()
            category.name = name
            records.append(category)

        db.session.add_all(records)
        db.session.commit()
        return [{"id": category.id, "name": category.name} for category in records]


def test_post_category(client, db_tables):
    response = client.post(CATEGORIES_URL, json={"name": " Electronics "})

    assert response.status_code == 201
    body = response.get_json()
    assert body == {"id": body["id"], "name": "Electronics"}
    assert response.headers["Location"] == f"{CATEGORIES_URL}/{body['id']}"

    stored = client.get(response.headers["Location"])
    assert stored.status_code == 200
    assert stored.get_json() == {**body, "products": []}


def test_post_duplicate_category(client, category_id):
    response = client.post(CATEGORIES_URL, json={"name": " Tools "})

    assert response.status_code == 409
    assert response.get_json() == {"message": "Category already exists"}
    assert client.get(CATEGORIES_URL).get_json()["items"] == [{"id": category_id, "name": "Tools"}]


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        pytest.param([], "Expected a JSON object", id="array"),
        pytest.param({}, "Invalid category name", id="missing-name"),
        pytest.param({"name": "  "}, "Invalid category name", id="blank-name"),
        pytest.param({"name": 42}, "Invalid category name", id="numeric-name"),
        pytest.param({"name": "x" * 101}, "Invalid category name", id="long-name"),
    ],
)
def test_post_category_rejects_invalid_payload(client, db_tables, payload, message):
    response = client.post(CATEGORIES_URL, json=payload)

    assert response.status_code == 400
    assert response.get_json() == {"message": message}
    assert client.get(CATEGORIES_URL).get_json()["items"] == []


def test_get_category_with_products(client, existing_product):
    category_id = existing_product["category_id"]
    response = client.get(f"{CATEGORIES_URL}/{category_id}")

    assert response.status_code == 200
    assert response.get_json() == {
        "id": category_id,
        "name": "Tools",
        "products": [{key: existing_product[key] for key in ("id", "name", "stock")}],
    }


def test_get_missing_category(client, db_tables):
    response = client.get(f"{CATEGORIES_URL}/1")

    assert response.status_code == 404
    assert response.get_json() == {"message": "Category not found"}


def test_get_categories_paginated(client, categories):
    first = client.get(CATEGORIES_URL, query_string={"per_page": 2})
    assert first.status_code == 200
    assert first.get_json() == {
        "items": categories[:2],
        "page": 1,
        "per_page": 2,
        "total": 4,
        "pages": 2,
        "next_page": 2,
    }

    last = client.get(CATEGORIES_URL, query_string={"page": 2, "per_page": 2})
    assert last.status_code == 200
    assert last.get_json()["items"] == categories[2:]
    assert last.get_json()["next_page"] is None

    empty = client.get(CATEGORIES_URL, query_string={"page": 3, "per_page": 2})
    assert empty.status_code == 200
    assert empty.get_json()["items"] == []
    assert empty.get_json()["total"] == 4


def test_get_categories_caps_page_size(client, categories):
    response = client.get(CATEGORIES_URL, query_string={"per_page": 101})

    assert response.status_code == 200
    assert response.get_json()["per_page"] == 100
    assert response.get_json()["items"] == categories


def test_get_categories_filters_by_id(client, categories):
    response = client.get(CATEGORIES_URL, query_string={"id": categories[1]["id"]})

    assert response.status_code == 200
    assert response.get_json()["items"] == [categories[1]]
    assert response.get_json()["total"] == 1


@pytest.mark.parametrize(("name", "index", "total"), [("eLECTRONIC", 1, 2), ("%", 3, 1)])
def test_get_categories_filters_before_paginating(client, categories, name, index, total):
    response = client.get(CATEGORIES_URL, query_string={"name": name, "per_page": 1})

    assert response.status_code == 200
    assert response.get_json()["items"] == [categories[index]]
    assert response.get_json()["total"] == total


def test_get_categories_combines_filters(client, categories):
    response = client.get(
        CATEGORIES_URL, query_string={"id": categories[0]["id"], "name": "Electronics"}
    )

    assert response.status_code == 200
    assert response.get_json()["items"] == []
    assert response.get_json()["total"] == 0


@pytest.mark.parametrize(
    ("query", "message"),
    [
        ({"id": "bad"}, "id must be a positive integer"),
        ({"id": 0}, "id must be a positive integer"),
        ({"page": "bad"}, "page and per_page must be integers"),
        ({"page": 0}, "page and per_page must be at least 1"),
        ({"per_page": 0}, "page and per_page must be at least 1"),
    ],
)
def test_get_categories_rejects_invalid_query(client, db_tables, query, message):
    response = client.get(CATEGORIES_URL, query_string=query)

    assert response.status_code == 400
    assert response.get_json() == {"message": message}
