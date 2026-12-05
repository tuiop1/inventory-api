def test_delete_product(client, existing_product):
    location = f"/api/v1/products/{existing_product['id']}"

    response = client.delete(location)

    assert response.status_code == 204
    assert response.data == b""
    assert client.get(location).status_code == 404

    category = client.get(f"/api/v1/categories/{existing_product['category_id']}")
    assert category.status_code == 200
    assert category.get_json()["products"] == []
