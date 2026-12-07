import pytest


@pytest.mark.parametrize(("method", "status"), [("PUT", 204), ("PATCH", 200)])
@pytest.mark.parametrize("clear_category", [False, True], ids=["reassign", "clear"])
def test_product_update_changes_category(client, existing_product, method, status, clear_category):
    category_id = None
    if not clear_category:
        created = client.post("/api/v1/categories", json={"name": "Hardware"})
        assert created.status_code == 201
        category_id = created.get_json()["id"]

    payload = {"category_id": category_id}
    if method == "PUT":
        payload.update(
            name=existing_product["name"],
            description=existing_product["description"],
        )

    location = f"/api/v1/products/{existing_product['id']}"
    response = client.open(location, method=method, json=payload)
    expected = {**existing_product, "category_id": category_id}

    assert response.status_code == status
    if method == "PATCH":
        assert response.get_json() == expected
    assert client.get(location).get_json() == expected

    old_category = client.get(f"/api/v1/categories/{existing_product['category_id']}")
    assert old_category.get_json()["products"] == []
