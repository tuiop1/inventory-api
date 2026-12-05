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
