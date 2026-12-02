import pytest

from inventory_api import create_app
from inventory_api.extensions import db


@pytest.fixture
def app():
    return create_app(
        {
            "TESTING": True,
            "APP_NAME": "Inventory Test",
            "APP_VERSION": "0.1.0",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db_tables(app):
    with app.app_context():
        db.create_all()

    yield

    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
