from dataclasses import dataclass
from math import ceil

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class Page[T]:
    items: list[T]
    page: int
    per_page: int
    total: int

    @property
    def pages(self) -> int:
        return ceil(self.total / self.per_page)

    @property
    def next_page(self) -> int | None:
        return self.page + 1 if self.page < self.pages else None


def paginate[T](session: Session, stmt: Select[tuple[T]], *, page: int, per_page: int) -> Page[T]:
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = session.scalar(count_stmt) or 0

    items = session.scalars(stmt.limit(per_page).offset((page - 1) * per_page)).all()

    return Page(items=list(items), page=page, per_page=per_page, total=total)
