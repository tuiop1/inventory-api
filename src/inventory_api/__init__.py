from flask import Flask
import logging
from inventory_api.config import Config
from inventory_api.hooks import register_hooks
from inventory_api.routes.products import products_bp
from inventory_api.routes.system import system_bp
from inventory_api.storage import ProductStore

logging.basicConfig(level=logging.INFO)


def create_app(test_config: dict | None = None) -> Flask:

    app = Flask(import_name=__name__, static_folder=None)

    app.config.from_object(Config)
    app.config.from_prefixed_env()

    if test_config is not None:
        app.config.update(test_config)

    app.extensions["product_store"] = ProductStore()

    register_hooks(app)

    app.register_blueprint(system_bp)

    app.register_blueprint(products_bp, url_prefix="/api/v1/products")

    return app
