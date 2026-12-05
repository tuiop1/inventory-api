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
    ("payload", "location"),
    [
        pytest.param([], [], id="array"),
        pytest.param({}, ["name"], id="missing-name"),
        pytest.param({"name": "  "}, ["name"], id="blank-name"),
        pytest.param({"name": 42}, ["name"], id="numeric-name"),
        pytest.param({"name": "x" * 101}, ["name"], id="long-name"),
        pytest.param({"name": "Tools", "id": 5}, ["id"], id="unknown-field"),
    ],
)
def test_post_category_rejects_invalid_payload(client, db_tables, payload, location):
    response = client.post(CATEGORIES_URL, json=payload)

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [error["loc"] for error in body["errors"]] == [location]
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
    ("query", "location"),
    [
        ({"id": "bad"}, ["id"]),
        ({"id": 0}, ["id"]),
        ({"page": "bad"}, ["page"]),
        ({"page": 0}, ["page"]),
        ({"per_page": 0}, ["per_page"]),
        ({"name": "x" * 101}, ["name"]),
    ],
)
def test_get_categories_rejects_invalid_query(client, db_tables, query, location):
    response = client.get(CATEGORIES_URL, query_string=query)

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [error["loc"] for error in body["errors"]] == [location]


@pytest.mark.parametrize(("method", "status"), [("PUT", 204), ("PATCH", 200)])
def test_update_category(client, existing_product, method, status):
    category_id = existing_product["category_id"]
    url = f"{CATEGORIES_URL}/{category_id}"
    response = client.open(url, method=method, json={"name": " Hand Tools "})

    assert response.status_code == status
    expected = {"id": category_id, "name": "Hand Tools"}
    if method == "PUT":
        assert response.data == b""
    else:
        assert response.get_json() == expected

    stored = client.get(url)
    assert stored.status_code == 200
    assert stored.get_json() == {
        **expected,
        "products": [{key: existing_product[key] for key in ("id", "name", "stock")}],
    }


@pytest.mark.parametrize("method", ["PUT", "PATCH"])
def test_update_category_rejects_duplicate_name(client, categories, method):
    url = f"{CATEGORIES_URL}/{categories[0]['id']}"
    response = client.open(url, method=method, json={"name": categories[1]["name"]})

    assert response.status_code == 409
    assert response.get_json() == {"message": "Category already exists"}
    assert client.get(url).get_json() == {**categories[0], "products": []}


@pytest.mark.parametrize(
    ("method", "payload", "location"),
    [
        ("PUT", {}, ["name"]),
        ("PUT", {"name": "x" * 101}, ["name"]),
        ("PATCH", {"name": None}, ["name"]),
        ("PATCH", [], []),
        ("PATCH", {"id": 5}, ["id"]),
    ],
)
def test_update_category_rejects_invalid_payload(client, category_id, method, payload, location):
    response = client.open(f"{CATEGORIES_URL}/{category_id}", method=method, json=payload)

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [error["loc"] for error in body["errors"]] == [location]


def test_patch_category_keeps_name_when_omitted(client, category_id):
    response = client.patch(f"{CATEGORIES_URL}/{category_id}", json={})

    assert response.status_code == 200
    assert response.get_json() == {"id": category_id, "name": "Tools"}


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_category_write_returns_404_for_missing_category(client, db_tables, method):
    response = client.open(f"{CATEGORIES_URL}/1", method=method, json={"name": "Tools"})

    assert response.status_code == 404
    assert response.get_json() == {"message": "Category not found"}


def test_delete_category_keeps_products(client, existing_product):
    url = f"{CATEGORIES_URL}/{existing_product['category_id']}"
    response = client.delete(url)

    assert response.status_code == 204
    assert response.data == b""
    assert client.get(url).status_code == 404

    product = client.get(f"/api/v1/products/{existing_product['id']}")
    assert product.status_code == 200
    assert product.get_json() == {**existing_product, "category_id": None}
