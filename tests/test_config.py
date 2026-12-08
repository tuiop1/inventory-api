from inventory_api import create_app


def test_environment_config(monkeypatch):
    monkeypatch.setenv("FLASK_APP_NAME", "Custom Inventory")
    monkeypatch.setenv("FLASK_SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")

    app = create_app()

    assert app.config["APP_NAME"] == "Custom Inventory"


def test_config_override(monkeypatch):
    monkeypatch.setenv("FLASK_APP_NAME", "Custom Inventory")

    app = create_app(
        {
            "APP_NAME": "Test Inventory",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )

    assert app.config["APP_NAME"] == "Test Inventory"


DOC_URLS = ["/openapi/", "/openapi/swagger", "/openapi/openapi.json"]


def test_openapi_docs_are_served_by_default(client):
    assert [client.get(url).status_code for url in DOC_URLS] == [200, 200, 200]


def test_openapi_docs_disabled_by_env_var_are_not_served(monkeypatch):
    # The production switch: FLASK_* values are parsed as JSON, so "false" becomes False.
    monkeypatch.setenv("FLASK_OPENAPI_DOCS_ENABLED", "false")
    monkeypatch.setenv("FLASK_SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")

    client = create_app().test_client()

    assert [client.get(url).status_code for url in DOC_URLS] == [404, 404, 404]


def test_request_validation_still_works_with_docs_disabled():
    app = create_app(
        {"OPENAPI_DOCS_ENABLED": False, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"}
    )

    response = app.test_client().get("/api/v1/products", query_string={"page": "first"})

    assert response.status_code == 400
    assert response.get_json()["code"] == "validation_error"
