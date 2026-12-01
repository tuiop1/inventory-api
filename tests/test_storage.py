from inventory_api import create_app


def test_application_isolation():
    app1 = create_app()
    app2 = create_app()

    client1 = app1.test_client()
    client2 = app2.test_client()

    response = client1.post(
        "/api/v1/products",
        json={"name": "Laptop", "stock": 10},
    )

    assert response.status_code == 201

    assert len(client1.get("/api/v1/products").get_json()) == 1

    assert client2.get("/api/v1/products").get_json() == []
