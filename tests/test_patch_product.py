import pytest


@pytest.mark.parametrize(
    ("payload", "expected_name", "expected_stock"),
    [
        pytest.param({"name": " Hammer "}, "Hammer", 3, id="name-only"),
        pytest.param({"stock": 0}, "Wrench", 0, id="stock-only"),
        pytest.param({"name": "Hammer", "stock": 5}, "Hammer", 5, id="both-fields"),
    ],
)
def test_patch_product(client, db_tables, payload, expected_name, expected_stock):
    created = client.post("/api/v1/products", json={"name": "Wrench", "stock": 3})
    assert created.status_code == 201
    location = created.headers["Location"]
    expected = {"id": created.get_json()["id"], "name": expected_name, "stock": expected_stock}

    response = client.patch(location, json=payload)

    assert response.status_code == 200
    assert response.get_json() == expected

    product = client.get(location)
    assert product.status_code == 200
    assert product.get_json() == expected
