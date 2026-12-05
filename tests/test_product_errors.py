import pytest


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH", "DELETE"])
def test_product_not_found(client, db_tables, method):
    response = client.open("/api/v1/products/1", method=method, json={"name": "Hammer", "stock": 2})

    assert response.status_code == 404
    assert response.get_json() == {"message": "Product not found"}


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
@pytest.mark.parametrize(
    ("payload", "location"),
    [
        pytest.param([], [], id="json-array"),
        pytest.param({"name": "  ", "stock": 2}, ["name"], id="blank-name"),
        pytest.param({"name": 42, "stock": 2}, ["name"], id="numeric-name"),
        pytest.param({"name": "Hammer", "stock": -1}, ["stock"], id="negative-stock"),
        pytest.param({"name": "Hammer", "stock": "2"}, ["stock"], id="string-stock"),
        pytest.param({"name": "Hammer", "stock": True}, ["stock"], id="boolean-stock"),
        pytest.param({"name": "Hammer", "stock": 2, "id": 5}, ["id"], id="unknown-field"),
        pytest.param(
            {"name": "Hammer", "stock": 2, "description": "x" * 501},
            ["description"],
            id="long-description",
        ),
    ],
)
def test_invalid_product_payload(client, existing_product, method, payload, location):
    collection = "/api/v1/products"
    url = collection if method == "POST" else f"{collection}/{existing_product['id']}"

    response = client.open(url, method=method, json=payload)

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [error["loc"] for error in body["errors"]] == [location]
    assert client.get(collection).get_json()["items"] == [existing_product]


@pytest.mark.parametrize("method", ["POST", "PUT"])
@pytest.mark.parametrize(
    ("payload", "field"),
    [
        pytest.param({"stock": 2}, "name", id="missing-name"),
        pytest.param({"name": "Hammer"}, "stock", id="missing-stock"),
    ],
)
def test_required_product_fields(client, existing_product, method, payload, field):
    collection = "/api/v1/products"
    location = collection if method == "POST" else f"{collection}/{existing_product['id']}"

    response = client.open(location, method=method, json=payload)

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [(error["loc"], error["type"]) for error in body["errors"]] == [([field], "missing")]
    assert client.get(collection).get_json()["items"] == [existing_product]


@pytest.mark.parametrize(
    "category_id",
    [0, -1, 2_147_483_648, "1", True, 1.5],
    ids=["zero", "negative", "out-of-range", "string", "boolean", "fractional"],
)
def test_post_product_rejects_invalid_category_ids(client, db_tables, category_id):
    response = client.post(
        "/api/v1/products", json={"name": "Wrench", "stock": 3, "category_id": category_id}
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [error["loc"] for error in body["errors"]] == [["category_id"]]
    assert client.get("/api/v1/products").get_json()["items"] == []


def test_post_product_rejects_unknown_category(client, db_tables):
    response = client.post(
        "/api/v1/products", json={"name": "Wrench", "stock": 3, "category_id": 1}
    )

    assert response.status_code == 404
    assert response.get_json() == {"message": "Category not found"}
    assert client.get("/api/v1/products").get_json()["items"] == []


@pytest.mark.parametrize("method", ["PUT", "PATCH"])
@pytest.mark.parametrize(
    ("requested_category_id", "status"),
    [("1", 400), (2_147_483_647, 404)],
)
def test_product_update_rejects_invalid_category(
    client, existing_product, method, requested_category_id, status
):
    location = f"/api/v1/products/{existing_product['id']}"
    response = client.open(
        location,
        method=method,
        json={"name": "Hammer", "stock": 1, "category_id": requested_category_id},
    )

    assert response.status_code == status
    body = response.get_json()
    if status == 400:
        assert body["message"] == "Validation failed"
        assert [error["loc"] for error in body["errors"]] == [["category_id"]]
    else:
        assert body == {"message": "Category not found"}
    assert client.get(location).get_json() == existing_product


@pytest.mark.parametrize("field", ["name", "stock"])
def test_patch_product_rejects_explicit_null_for_required_fields(client, existing_product, field):
    url = f"/api/v1/products/{existing_product['id']}"
    response = client.patch(url, json={field: None})

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert body["errors"] == [
        {"loc": [field], "type": "value_error", "msg": "Value error, Field cannot be null"}
    ]
    assert client.get(url).get_json() == existing_product
