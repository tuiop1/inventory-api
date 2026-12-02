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
def test_invalid_product_payload(client, db_tables, method, payload, message):
    collection = "/api/v1/products"
    created = client.post(collection, json={"name": "Wrench", "stock": 3})
    assert created.status_code == 201
    location = collection if method == "POST" else created.headers["Location"]

    response = client.open(location, method=method, json=payload)

    assert response.status_code == 400
    assert response.get_json() == {"message": message}
    assert client.get(collection).get_json() == [created.get_json()]


@pytest.mark.parametrize("method", ["POST", "PUT"])
@pytest.mark.parametrize(
    ("payload", "message"),
    [
        pytest.param({"stock": 2}, "Invalid product name", id="missing-name"),
        pytest.param({"name": "Hammer"}, "Invalid stock", id="missing-stock"),
    ],
)
def test_required_product_fields(client, db_tables, method, payload, message):
    collection = "/api/v1/products"
    created = client.post(collection, json={"name": "Wrench", "stock": 3})
    assert created.status_code == 201
    location = collection if method == "POST" else created.headers["Location"]

    response = client.open(location, method=method, json=payload)

    assert response.status_code == 400
    assert response.get_json() == {"message": message}
    assert client.get(collection).get_json() == [created.get_json()]
