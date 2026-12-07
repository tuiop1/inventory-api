def test_put_product_clears_omitted_optional_fields(client, existing_product):
    location = f"/api/v1/products/{existing_product['id']}"

    response = client.put(location, json={"name": "Hammer"})

    assert response.status_code == 204
    assert response.data == b""
    product = client.get(location)
    assert product.status_code == 200
    assert product.get_json() == {
        "id": existing_product["id"],
        "name": "Hammer",
        "stock": existing_product["stock"],
        "description": None,
        "category_id": None,
    }
