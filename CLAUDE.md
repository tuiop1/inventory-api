# inventory-api

## Purpose

A learning project. The goal is to learn Flask, SQLAlchemy 2.0 and Pydantic v2 the way a
professional backend team uses them, coming from a Java/Spring background. Writing correct,
idiomatic, production-quality code matters as much as getting features to work.

## Stack

- Python 3.14, managed with `uv` (`pyproject.toml`, `uv.lock`)
- Flask 3 (app factory + blueprints), Flask-SQLAlchemy, SQLAlchemy 2.0 typed ORM
- Alembic through Flask-Migrate (`migrations/`)
- Pydantic v2 for request/response DTOs and validation
- PostgreSQL 17 in Docker (`compose.yaml`); tests run against in-memory SQLite
- pytest, Ruff (lint + format)

## Layout

```
src/inventory_api/
  __init__.py      create_app() factory: config, extensions, blueprints, hooks
  config.py        configuration (env vars via FLASK_* prefix)
  extensions.py    db, migrate instances
  hooks.py         request hooks
  exceptions.py    domain exceptions
  models/          SQLAlchemy ORM entities
  schemas/         Pydantic DTOs
  repositories/    data access (queries only, no business rules)
  services/        business logic and transaction boundaries
  routes/          blueprints: HTTP in/out only, delegate to services
tests/             pytest; fixtures in conftest.py
```

Target layering (refactor in progress; routes still commit directly in places):
`routes -> services -> repositories -> models`. Routes never touch the session directly;
repositories never raise HTTP errors; services raise domain exceptions that a registered Flask
error handler maps to HTTP responses.

## Commands

```bash
uv sync                                   # install deps incl. dev group
docker compose up -d                      # start PostgreSQL
uv run flask --app inventory_api db upgrade        # apply migrations
uv run flask --app inventory_api db migrate -m "..." # autogenerate a migration (review it!)
uv run flask --app inventory_api run --debug       # dev server
uv run pytest                             # tests
uv run ruff check . && uv run ruff format --check .  # lint + format check
```

After every change: run pytest and Ruff and report failures honestly.

## How to work with me

- **Teach, don't just do.** When introducing a concept, explain the underlying mechanism
  (e.g. application/request context, session identity map and unit of work, Pydantic
  validation modes) and map it to the Spring equivalent where useful
  (blueprint ≈ `@RestController` group, service layer ≈ `@Service` + `@Transactional`,
  Pydantic model ≈ DTO + Bean Validation, Alembic ≈ Flyway/Liquibase).
- **Always recommend the best, most common approach** an enterprise Python team would use, and
  say why. If my code or design is non-idiomatic, wrong, or a "Java-ism" in Python, say so
  directly and show the idiomatic version.
- For non-trivial changes, outline the plan first. Keep changes scoped; no new dependencies
  without asking.
- When there is a "learning exercise vs production" gap (auth, pagination strategy, migrations
  in CI, connection pooling, etc.), briefly note what would change in production.

## Code standards

- Clean, minimal, explicit. Readability first; no clever tricks, no speculative abstraction
  (KISS/YAGNI), but no duplicated logic either (DRY).
- Full type hints; SQLAlchemy 2.0 style (`Mapped[...]`, `mapped_column`, `select()`), never the
  legacy `Model.query` API.
- Pydantic v2 APIs only (`model_validate`, `model_dump`, `ConfigDict`, `field_validator`).
- Validate at the boundary (Pydantic), fail fast, raise specific domain exceptions; never
  swallow errors. Consistent JSON error format.
- One transaction per service operation; commit/rollback in the service, not in routes or
  repositories.
- Use `logging` (module-level `logger = logging.getLogger(__name__)`), never `print`.
- PEP 8 naming, Ruff-clean (line length 100). Docstrings only where intent isn't obvious.
- Tests: pytest fixtures, one behaviour per test, descriptive names
  (`test_<action>_<condition>_<expected>`), cover error paths as well as happy paths.
- Never read or modify `.env`; config comes from environment variables.

## Skills

Use installed skills only when they genuinely fit the task; say which one and why. Typical fits:

- `/code-review` — after finishing a feature or before committing, to catch bugs.
- `/simplify` — when changed code feels verbose or duplicated.
- `security-review`, `insecure-defaults:audit`, `sharp-edges` — when touching input handling,
  config, error responses or anything security-relevant.
- `property-based-testing` — for validation/schema logic with many input edge cases.
- `grilling` — when I want a design decision stress-tested.
- `run` — to start the app and verify a change end-to-end, not only via tests.

Don't invoke skills for trivial edits.
