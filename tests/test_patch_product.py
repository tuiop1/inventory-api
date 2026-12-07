import pytest


@pytest.mark.parametrize(
    ("payload", "expected_name"),
    [
        pytest.param({}, "Wrench", id="empty-patch"),
        pytest.param({"name": " Hammer "}, "Hammer", id="name-only"),
    ],
)
def test_patch_product(client, existing_product, payload, expected_name):
    location = f"/api/v1/products/{existing_product['id']}"
    expected = {**existing_product, "name": expected_name}

    response = client.patch(location, json=payload)

    assert response.status_code == 200
    assert response.get_json() == expected

    product = client.get(location)
    assert product.status_code == 200
    assert product.get_json() == expected


@pytest.mark.parametrize("method", ["PUT", "PATCH"])
@pytest.mark.parametrize(
    ("description", "expected_description"),
    [pytest.param(" Updated notes ", "Updated notes", id="set"), (None, None)],
)
def test_update_product_description(
    client, existing_product, method, description, expected_description
):
    url = f"/api/v1/products/{existing_product['id']}"
    payload = {"description": description}
    if method == "PUT":
        payload.update(
            name=existing_product["name"],
            category_id=existing_product["category_id"],
        )

    response = client.open(url, method=method, json=payload)

    assert response.status_code == (204 if method == "PUT" else 200)
    assert client.get(url).get_json() == {**existing_product, "description": expected_description}
