import pytest


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH", "DELETE"])
def test_product_not_found(client, db_tables, method):
    response = client.open("/api/v1/products/1", method=method, json={"name": "Hammer", "stock": 2})

    assert response.status_code == 404
    assert response.get_json() == {"message": "Product not found"}


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
@pytest.mark.parametrize(
    ("payload", "message"),
    [
        pytest.param([], "Expected a JSON object", id="json-array"),
        pytest.param({"name": "  ", "stock": 2}, "Invalid product name", id="blank-name"),
        pytest.param({"name": 42, "stock": 2}, "Invalid product name", id="numeric-name"),
        pytest.param({"name": "Hammer", "stock": -1}, "Invalid stock", id="negative-stock"),
        pytest.param({"name": "Hammer", "stock": "2"}, "Invalid stock", id="string-stock"),
        pytest.param({"name": "Hammer", "stock": True}, "Invalid stock", id="boolean-stock"),
    ],
)
def test_invalid_product_payload(client, existing_product, method, payload, message):
    collection = "/api/v1/products"
    location = collection if method == "POST" else f"{collection}/{existing_product['id']}"

    response = client.open(location, method=method, json=payload)

    assert response.status_code == 400
    assert response.get_json() == {"message": message}
    assert client.get(collection).get_json() == [existing_product]


@pytest.mark.parametrize("method", ["POST", "PUT"])
@pytest.mark.parametrize(
    ("payload", "message"),
    [
        pytest.param({"stock": 2}, "Invalid product name", id="missing-name"),
        pytest.param({"name": "Hammer"}, "Invalid stock", id="missing-stock"),
    ],
)
def test_required_product_fields(client, existing_product, method, payload, message):
    collection = "/api/v1/products"
    location = collection if method == "POST" else f"{collection}/{existing_product['id']}"

    response = client.open(location, method=method, json=payload)

    assert response.status_code == 400
    assert response.get_json() == {"message": message}
    assert client.get(collection).get_json() == [existing_product]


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
    assert response.get_json() == {"message": "Invalid category ID"}
    assert client.get("/api/v1/products").get_json() == []


def test_post_product_rejects_unknown_category(client, db_tables):
    response = client.post(
        "/api/v1/products", json={"name": "Wrench", "stock": 3, "category_id": 1}
    )

    assert response.status_code == 404
    assert response.get_json() == {"message": "Category not found"}
    assert client.get("/api/v1/products").get_json() == []
