"""Concurrency tests for InventoryService.register_movement against real PostgreSQL.

Each worker thread uses its own Session (and therefore its own connection), so the
SELECT ... FOR UPDATE row locks genuinely compete. SQLite cannot exercise this.
"""

from collections.abc import Callable, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Engine, create_engine, select, text
from sqlalchemy.orm import Session
from testcontainers.community.postgres import PostgresContainer

from inventory_api.exceptions import InsufficientStockError
from inventory_api.extensions import db
from inventory_api.models import Product, StockMovement
from inventory_api.repositories.product import ProductRepository
from inventory_api.repositories.stock_movement import StockMovementRepository
from inventory_api.schemas.stock_movement import StockMovementCreate
from inventory_api.services.inventory import InventoryService

pytestmark = pytest.mark.integration

WORKERS = 10


@pytest.fixture(scope="module")
def engine() -> Iterator[Engine]:
    with PostgresContainer("postgres:17", driver="psycopg") as postgres:
        engine = create_engine(postgres.get_connection_url(), pool_size=WORKERS)
        db.metadata.create_all(engine)
        yield engine
        engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE stock_movements, products, categories RESTART IDENTITY CASCADE")
        )


def create_product(engine: Engine, stock: int) -> int:
    with Session(engine) as session, session.begin():
        product = Product(name="Widget", stock=stock)
        session.add(product)
        session.flush()
        return product.id


def register(engine: Engine, barrier: Barrier, product_id: int, operation_id: UUID, delta: int):
    with Session(engine) as session:
        service = InventoryService(
            session, StockMovementRepository(session), ProductRepository(session)
        )
        dto = StockMovementCreate(operation_id=operation_id, delta=delta)

        barrier.wait()
        movement, created = service.register_movement(product_id, dto)

        return movement.stock_after, created


def run_concurrently(tasks: list[Callable[[Barrier], object]]) -> list[Future]:
    barrier = Barrier(len(tasks), timeout=10)

    with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
        futures = [executor.submit(task, barrier) for task in tasks]

    return futures


def read_state(engine: Engine, product_id: int) -> tuple[int, list[int]]:
    with Session(engine) as session:
        stock = session.scalars(select(Product.stock).where(Product.id == product_id)).one()
        stock_after = session.scalars(
            select(StockMovement.stock_after)
            .where(StockMovement.product_id == product_id)
            .order_by(StockMovement.stock_after)
        ).all()

        return stock, list(stock_after)


def test_concurrent_movements_are_serialized_without_lost_updates(engine):
    product_id = create_product(engine, stock=0)

    futures = run_concurrently(
        [lambda barrier: register(engine, barrier, product_id, uuid4(), 1) for _ in range(WORKERS)]
    )

    assert all(future.exception() is None for future in futures)
    stock, stock_after = read_state(engine, product_id)
    assert stock == WORKERS
    assert stock_after == list(range(1, WORKERS + 1))


def test_concurrent_retries_with_same_operation_id_apply_once(engine):
    product_id = create_product(engine, stock=0)
    operation_id = uuid4()

    futures = run_concurrently(
        [
            lambda barrier: register(engine, barrier, product_id, operation_id, 5)
            for _ in range(WORKERS)
        ]
    )

    results = [future.result() for future in futures]
    assert sorted(created for _, created in results) == [False] * (WORKERS - 1) + [True]
    assert {stock_after for stock_after, _ in results} == {5}
    stock, stock_after = read_state(engine, product_id)
    assert stock == 5
    assert stock_after == [5]


def test_concurrent_withdrawals_never_drive_stock_negative(engine):
    initial_stock = 5
    product_id = create_product(engine, stock=initial_stock)

    futures = run_concurrently(
        [lambda barrier: register(engine, barrier, product_id, uuid4(), -1) for _ in range(WORKERS)]
    )

    errors = [future.exception() for future in futures]
    succeeded = [error for error in errors if error is None]
    rejected = [error for error in errors if isinstance(error, InsufficientStockError)]
    assert len(succeeded) == initial_stock
    assert len(rejected) == WORKERS - initial_stock
    stock, stock_after = read_state(engine, product_id)
    assert stock == 0
    assert stock_after == list(range(initial_stock))
