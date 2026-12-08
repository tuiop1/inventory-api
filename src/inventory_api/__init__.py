from pathlib import Path

from flask import Config as FlaskConfig
from flask_openapi.models.info import Info
from flask_openapi.openapi import OpenAPI

from inventory_api.config import Config
from inventory_api.error_handlers import register_error_handlers, validation_error_response
from inventory_api.extensions import db, migrate
from inventory_api.hooks import register_hooks
from inventory_api.logging_config import configure_logging
from inventory_api.routes.categories import categories_bp
from inventory_api.routes.products import products_bp
from inventory_api.routes.stock_movements import stock_movements_bp
from inventory_api.routes.system import system_bp
from inventory_api.schemas.error import ProblemDetail


def create_app(test_config: dict | None = None) -> OpenAPI:
    # Config is resolved before the app exists because doc_ui is a constructor argument.
    config = load_config(test_config)

    # OpenAPI is a Flask subclass that collects the spec from APIBlueprint routes and serves
    # it at /openapi/openapi.json, with Swagger UI at /openapi/swagger (when doc_ui is on).
    app = OpenAPI(
        __name__,
        static_folder=None,
        doc_ui=config["OPENAPI_DOCS_ENABLED"],
        validation_error_status=400,
        validation_error_model=ProblemDetail,
        validation_error_callback=validation_error_response,
    )

    app.config.update(config)

    configure_logging(app.config["LOG_LEVEL"])

    app.info = Info(title=app.config["APP_NAME"], version=app.config["APP_VERSION"])

    db.init_app(app)

    migrate.init_app(app, db)

    # Operational endpoints (health, info) stay a plain Blueprint, outside the API contract.
    app.register_blueprint(system_bp)

    app.register_api(products_bp)
    app.register_api(stock_movements_bp)
    app.register_api(categories_bp)

    register_error_handlers(app)

    register_hooks(app)

    return app


def load_config(test_config: dict | None = None) -> FlaskConfig:
    """Defaults from Config, overridden by FLASK_* env vars, overridden by test_config."""
    config = FlaskConfig(root_path=str(Path(__file__).parent))
    config.from_object(Config)
    config.from_prefixed_env()

    if test_config is not None:
        config.update(test_config)

    return config
