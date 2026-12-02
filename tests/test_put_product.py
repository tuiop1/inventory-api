def test_put_product(client, db_tables):
    created = client.post("/api/v1/products", json={"name": "Wrench", "stock": 3})
    location = created.headers["Location"]

    response = client.put(location, json={"name": "Hammer", "stock": 0})

    assert response.status_code == 204
    assert response.data == b""
    assert client.get(location).get_json() == {"id": 1, "name": "Hammer", "stock": 0}
