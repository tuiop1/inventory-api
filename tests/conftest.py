import pytest
from sqlalchemy import event

from inventory_api import create_app
from inventory_api.extensions import db
from inventory_api.models import Category, Product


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

        @event.listens_for(db.engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

        db.create_all()

    yield

    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def category_id(app, db_tables):
    with app.app_context():
        category = Category()
        category.name = "Tools"
        db.session.add(category)
        db.session.commit()
        return category.id


@pytest.fixture
def existing_product(app, category_id):
    with app.app_context():
        product = Product()
        product.name = "Wrench"
        product.stock = 3
        product.description = "Adjustable wrench"
        product.category_id = category_id
        db.session.add(product)
        db.session.commit()
        return {
            "id": product.id,
            "name": product.name,
            "stock": product.stock,
            "description": product.description,
            "category_id": product.category_id,
        }
