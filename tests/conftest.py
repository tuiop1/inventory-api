from collections.abc import Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import Engine, create_engine, event, text

from inventory_api import create_app
from inventory_api.extensions import db
from inventory_api.models import Category, Product

type ConcurrentTask = Callable[[Barrier], object]


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """A real PostgreSQL 17 (Testcontainers), started once per run and only if requested."""
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer("postgres:17", driver="psycopg") as postgres:
        engine = create_engine(postgres.get_connection_url(), pool_size=10)
        db.metadata.create_all(engine)
        yield engine
        engine.dispose()


@pytest.fixture
def clean_tables(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE stock_movements, products, categories RESTART IDENTITY CASCADE")
        )


@pytest.fixture
def run_concurrently() -> Callable[[list[ConcurrentTask]], list[Future]]:
    """Run tasks in threads that all pass a shared Barrier together, maximising contention."""

    def run(tasks: list[ConcurrentTask]) -> list[Future]:
        barrier = Barrier(len(tasks), timeout=10)

        with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
            futures = [executor.submit(task, barrier) for task in tasks]

        return futures

    return run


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
