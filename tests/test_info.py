def test_info(client):
    response = client.get("/api/v1/info")

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "Inventory Test",
        "version": "0.1.0",
    }
