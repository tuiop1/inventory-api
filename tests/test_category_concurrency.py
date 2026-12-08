"""Category name uniqueness against real PostgreSQL.

The service's pre-check (SELECT by name) cannot stop two concurrent transactions from both
seeing the name as free; only the UNIQUE constraint can. This test forces that race and
verifies the resulting IntegrityError is translated to CategoryAlreadyExistsError.
"""

from threading import Barrier

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from inventory_api.exceptions import CategoryAlreadyExistsError
from inventory_api.models import Category
from inventory_api.repositories.category import CategoryRepository
from inventory_api.schemas.category import CategoryCreate
from inventory_api.services.category import CategoryService

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("clean_tables")]

WORKERS = 10


class RacingCategoryRepository(CategoryRepository):
    """Holds every caller after the name pre-check until all of them have run it."""

    def __init__(self, session: Session, barrier: Barrier) -> None:
        super().__init__(session)
        self.barrier = barrier

    def find_by_name(self, name: str) -> Category | None:
        category = super().find_by_name(name)
        self.barrier.wait()
        return category


def count_categories(engine: Engine) -> int:
    with Session(engine) as session:
        return session.scalars(select(func.count()).select_from(Category)).one()


def test_concurrent_creates_past_pre_check_create_exactly_one(engine, run_concurrently):
    def create(barrier: Barrier) -> Category:
        with Session(engine) as session:
            service = CategoryService(session, RacingCategoryRepository(session, barrier))
            return service.create_category(CategoryCreate(name="Tools"))

    futures = run_concurrently([create] * WORKERS)

    errors = [future.exception() for future in futures]
    rejected = [error for error in errors if isinstance(error, CategoryAlreadyExistsError)]
    assert errors.count(None) == 1
    assert len(rejected) == WORKERS - 1
    assert all(isinstance(error.__cause__, IntegrityError) for error in rejected)
    assert count_categories(engine) == 1
