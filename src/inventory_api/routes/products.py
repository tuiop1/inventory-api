from flask import Blueprint, request, url_for
from flask.typing import ResponseReturnValue

from inventory_api.storage import get_store

products_bp = Blueprint("products", __name__)


@products_bp.get("")
def get_products() -> ResponseReturnValue:

    store = get_store()

    products = store.products

    name = request.args.get("name")

    result = list(products.values())

    if name:
        result = [product for product in result if name.lower() == product["name"].lower()]

    return result


@products_bp.get("/<int:product_id>")
def get_product(product_id: int) -> ResponseReturnValue:
    store = get_store()

    products = store.products

    result = products.get(product_id)

    if result is None:
        return {"message": "Product not found"}, 404

    return result, 200


@products_bp.post("")
def create_product() -> ResponseReturnValue:
    store = get_store()
    next_id = store.next_id
    products = store.products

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

    return product, 201, {"Location": url_for("products.get_product", product_id=product.get("id"))}


@products_bp.put("/<int:product_id>")
def replace_product(product_id: int) -> ResponseReturnValue:

    store = get_store()

    products = store.products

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


@products_bp.patch("/<int:product_id>")
def update_product(product_id: int) -> ResponseReturnValue:


    store = get_store()
    
    products = store.products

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


@products_bp.delete("/<int:product_id>")
def delete_product(product_id: int) -> ResponseReturnValue:

    store = get_store()
    
    products = store.products

    product = products.pop(product_id, None)

    if product is None:
        return {"message": "Product not found"}, 404

    return "", 204
