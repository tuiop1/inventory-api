from inventory_api import create_app


def test_get_products():
    app = create_app()
    app.config["TESTING"] = True

    client = app.test_client()

    response = client.get("/products")

    assert response.status_code == 200
    assert response.get_json() == {}
