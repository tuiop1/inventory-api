import pytest


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH", "DELETE"])
def test_product_not_found(client, db_tables, method):
    response = client.open("/api/v1/products/1", method=method, json={"name": "Hammer"})

    assert response.status_code == 404
    assert response.get_json() == {"message": "Product not found"}


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
@pytest.mark.parametrize(
    ("payload", "location"),
    [
        pytest.param([], [], id="json-array"),
        pytest.param({"name": "  "}, ["name"], id="blank-name"),
        pytest.param({"name": 42}, ["name"], id="numeric-name"),
        pytest.param({"name": "Hammer", "stock": 2}, ["stock"], id="stock-not-writable"),
        pytest.param({"name": "Hammer", "id": 5}, ["id"], id="unknown-field"),
        pytest.param(
            {"name": "Hammer", "description": "x" * 501},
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
def test_product_name_is_required(client, existing_product, method):
    collection = "/api/v1/products"
    location = collection if method == "POST" else f"{collection}/{existing_product['id']}"

    response = client.open(location, method=method, json={"description": "Claw hammer"})

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [(error["loc"], error["type"]) for error in body["errors"]] == [(["name"], "missing")]
    assert client.get(collection).get_json()["items"] == [existing_product]


@pytest.mark.parametrize(
    "category_id",
    [0, -1, 2_147_483_648, "1", True, 1.5],
    ids=["zero", "negative", "out-of-range", "string", "boolean", "fractional"],
)
def test_post_product_rejects_invalid_category_ids(client, db_tables, category_id):
    response = client.post("/api/v1/products", json={"name": "Wrench", "category_id": category_id})

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert [error["loc"] for error in body["errors"]] == [["category_id"]]
    assert client.get("/api/v1/products").get_json()["items"] == []


def test_post_product_rejects_unknown_category(client, db_tables):
    response = client.post("/api/v1/products", json={"name": "Wrench", "category_id": 1})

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
        json={"name": "Hammer", "category_id": requested_category_id},
    )

    assert response.status_code == status
    body = response.get_json()
    if status == 400:
        assert body["message"] == "Validation failed"
        assert [error["loc"] for error in body["errors"]] == [["category_id"]]
    else:
        assert body == {"message": "Category not found"}
    assert client.get(location).get_json() == existing_product


def test_patch_product_rejects_explicit_null_name(client, existing_product):
    url = f"/api/v1/products/{existing_product['id']}"
    response = client.patch(url, json={"name": None})

    assert response.status_code == 400
    body = response.get_json()
    assert body["message"] == "Validation failed"
    assert body["errors"] == [
        {"loc": ["name"], "type": "value_error", "msg": "Value error, Field cannot be null"}
    ]
    assert client.get(url).get_json() == existing_product
