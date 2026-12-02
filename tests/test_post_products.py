def test_post_products(client, db_tables):
    response = client.post("/api/v1/products", json={"name": "Wrench", "stock": 3})

    assert response.status_code == 201
    assert response.get_json() == {"id": 1, "name": "Wrench", "stock": 3}
    assert response.headers["Location"] == "/api/v1/products/1"

    product = client.get(response.headers["Location"])
    assert product.status_code == 200
    assert product.get_json() == response.get_json()
