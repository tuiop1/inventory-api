from flask import Flask, request, url_for
from flask.typing import ResponseReturnValue


def create_app() -> Flask:
    app = Flask(import_name=__name__, static_folder=None)

    products: dict[int, dict] = {}
    next_id = 1

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "UP"}

    @app.get("/api/v1/info")
    def info():
        return {"name": app.name, "version": "0.1.0"}

    @app.get("/api/v1/products")
    def get_products() -> ResponseReturnValue:
        name = request.args.get("name")

        result = list(products.values())

        if name:
            result = [product for product in result if name.lower() == product["name"].lower()]

        return result

    @app.get("/api/v1/products/<int:product_id>")
    def get_product(product_id: int) -> ResponseReturnValue:
        result = products.get(product_id)

        if result is None:
            return {"message": "Product not found"}, 404

        return result

    @app.post("/api/v1/products")
    def create_product() -> ResponseReturnValue:
        nonlocal next_id

        data = request.get_json()
        if not isinstance(data, dict):
            return {"message": "Expected a JSON object"}, 400

        name = data.get("name")
        stock = data.get("stock")
        if not isinstance(name, str) or not name.strip():
            return {"message": "Invalid product name"}, 400
        if type(stock) is not int or stock < 0:
            return {"message": "Invalid stock"}, 400

        product = {"id": next_id, "name": name.strip(), "stock": stock}
        products[next_id] = product
        next_id += 1

        return product, 201, {"Location": url_for("get_product", product_id=product["id"])}

    @app.put("/api/v1/products/<int:product_id>")
    def replace_product(product_id: int) -> ResponseReturnValue:
        if product_id not in products:
            return {"message": "Product not found"}, 404

        data = request.get_json()
        if not isinstance(data, dict):
            return {"message": "Expected a JSON object"}, 400

        name = data.get("name")
        stock = data.get("stock")
        if not isinstance(name, str) or not name.strip():
            return {"message": "Invalid product name"}, 400
        if type(stock) is not int or stock < 0:
            return {"message": "Invalid stock"}, 400

        products[product_id] = {"id": product_id, "name": name.strip(), "stock": stock}
        return "", 204

    @app.patch("/api/v1/products/<int:product_id>")
    def update_product(product_id: int) -> ResponseReturnValue:
        product = products.get(product_id)

        if product is None:
            return {"message": "Product not found"}, 404

        data = request.get_json()
        if not isinstance(data, dict):
            return {"message": "Expected a JSON object"}, 400

        changes = {}
        if "name" in data:
            name = data["name"]
            if not isinstance(name, str) or not name.strip():
                return {"message": "Invalid product name"}, 400
            changes["name"] = name.strip()

        if "stock" in data:
            stock = data["stock"]
            if type(stock) is not int or stock < 0:
                return {"message": "Invalid stock"}, 400
            changes["stock"] = stock

        product.update(changes)
        return product, 200

    @app.delete("/api/v1/products/<int:product_id>")
    def delete_product(product_id: int) -> ResponseReturnValue:
        product = products.pop(product_id, None)

        if product is None:
            return {"message": "Product not found"}, 404

        return "", 204

    return app
