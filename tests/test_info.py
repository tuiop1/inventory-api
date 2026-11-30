def test_info(client, app) -> None:
    response = client.get("/api/v1/info")

    assert response.status_code == 200
    assert response.get_json() == {"name": app.name, "version": "0.1.0"}
