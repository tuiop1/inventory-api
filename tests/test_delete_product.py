def test_delete_product(client, db_tables):
    created = client.post("/api/v1/products", json={"name": "Wrench", "stock": 3})
    location = created.headers["Location"]

    response = client.delete(location)

    assert response.status_code == 204
    assert response.data == b""
    assert client.get(location).status_code == 404
