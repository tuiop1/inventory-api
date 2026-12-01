import pytest

from inventory_api import create_app


@pytest.fixture
def app():

    return create_app({"TESTING": True, "APP_NAME": "Inventory Test", "APP_VERSION": "0.1.0"})


@pytest.fixture
def client(app):
    return app.test_client()
