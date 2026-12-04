from inventory_api import create_app


def test_environment_config(monkeypatch):
    monkeypatch.setenv("FLASK_APP_NAME", "Custom Inventory")

    app = create_app()

    assert app.config["APP_NAME"] == "Custom Inventory"

def test_config_override(monkeypatch):
    monkeypatch.setenv("FLASK_APP_NAME", "Custom Inventory")

    app = create_app(
        {
            "APP_NAME": "Test Inventory",
        }
    )

    assert app.config["APP_NAME"] == "Test Inventory"