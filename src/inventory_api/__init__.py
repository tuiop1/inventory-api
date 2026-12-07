import logging

from flask import Flask

from inventory_api.config import Config
from inventory_api.extensions import db, migrate
from inventory_api.hooks import register_hooks
from inventory_api.routes.categories import categories_bp
from inventory_api.routes.products import products_bp
from inventory_api.routes.stock_movements import stock_movements_bp
from inventory_api.routes.system import system_bp

logging.basicConfig(level=logging.INFO)


def create_app(test_config: dict | None = None) -> Flask:

    app = Flask(import_name=__name__, static_folder=None)

    app.config.from_object(Config)
    app.config.from_prefixed_env()

    if test_config is not None:
        app.config.update(test_config)

    db.init_app(app)

    migrate.init_app(app, db)

    app.register_blueprint(system_bp)

    app.register_blueprint(products_bp, url_prefix="/api/v1/products")

    app.register_blueprint(
        stock_movements_bp,
        url_prefix="/api/v1/products/<int:product_id>/stock-movements",
    )

    app.register_blueprint(categories_bp, url_prefix="/api/v1/categories")

    register_hooks(app)

    return app
