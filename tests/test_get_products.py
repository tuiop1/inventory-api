import pytest


def test_get_products(client, db_tables):
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    assert response.get_json() == {
        "items": [],
        "page": 1,
        "per_page": 20,
        "total": 0,
        "pages": 0,
        "next_page": None,
    }


def test_get_products_filters_by_name(client, existing_product):
    response = client.get("/api/v1/products", query_string={"name": "REN"})

    assert response.status_code == 200
    assert response.get_json()["items"] == [existing_product]
    assert client.get("/api/v1/products", query_string={"name": "Hammer"}).get_json()["items"] == []


def test_get_products_filters_before_paginating(client, existing_product):
    url = "/api/v1/products"
    category_id = existing_product["category_id"]
    other_products = []
    for name, assigned_category in (
        ("Wrench kit", category_id),
        ("Hammer", category_id),
        ("Wrench set", None),
    ):
        created = client.post(
            url, json={"name": name, "stock": 1, "category_id": assigned_category}
        )
        assert created.status_code == 201
        other_products.append(created.get_json())

    by_category = client.get(url, query_string={"category_id": category_id})
    assert by_category.status_code == 200
    assert by_category.get_json()["items"] == [existing_product, *other_products[:2]]

    query = {"category_id": category_id, "name": "wrench", "per_page": 1}
    first = client.get(url, query_string=query)
    assert first.status_code == 200
    assert first.get_json() == {
        "items": [existing_product],
        "page": 1,
        "per_page": 1,
        "total": 2,
        "pages": 2,
        "next_page": 2,
    }

    second = client.get(url, query_string={**query, "page": 2})
    assert second.status_code == 200
    assert second.get_json()["items"] == [other_products[0]]
    assert second.get_json()["next_page"] is None

    empty = client.get(url, query_string={**query, "page": 3})
    assert empty.status_code == 200
    assert empty.get_json()["items"] == []
    assert empty.get_json()["total"] == 2


def test_get_products_caps_page_size(client, existing_product):
    response = client.get("/api/v1/products", query_string={"per_page": 101})

    assert response.status_code == 200
    assert response.get_json()["per_page"] == 100
    assert response.get_json()["items"] == [existing_product]


@pytest.mark.parametrize(
    ("query", "location"),
    [
        ({"category_id": "bad"}, ["category_id"]),
        ({"category_id": 0}, ["category_id"]),
        ({"page": "bad"}, ["page"]),
        ({"per_page": 0}, ["per_page"]),
        ({"name": "x" * 101}, ["name"]),
    ],
)
def test_get_products_rejects_invalid_query(client, db_tables, query, location):
    response = client.get("/api/v1/products", query_string=query)

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [error["loc"] for error in body["errors"]] == [location]
