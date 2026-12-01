from flask import Flask

from inventory_api.routes.products import products_bp
from inventory_api.routes.system import system_bp
from inventory_api.storage import ProductStore


def create_app() -> Flask:
    app = Flask(import_name=__name__, static_folder=None)

    app.extensions["product_store"] = ProductStore()



    app.register_blueprint(system_bp)

    app.register_blueprint(products_bp, url_prefix="/api/v1/products")

   
    return app
