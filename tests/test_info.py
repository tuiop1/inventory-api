from inventory_api import create_app


def test_info() -> None:
    app = create_app()
    app.config["TESTING"] = True

    client = app.test_client()

    response = client.get("/info")

    assert response.status_code == 200
    assert response.get_json() == {"name": app.name, "version": "0.1.0"}
