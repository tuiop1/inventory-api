from flask import Blueprint, request, url_for
from flask.typing import ResponseReturnValue
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from inventory_api.extensions import db
from inventory_api.models.category import Category
from inventory_api.models.product import Product

products_bp = Blueprint("products", __name__)


@products_bp.get("")
def get_products() -> ResponseReturnValue:

    stmt = select(Product).order_by(Product.id)

    name = request.args.get("name")

    if name:
        stmt = stmt.where(Product.name.icontains(name, autoescape=True))
    products = db.session.scalars(stmt).all()

    return [serialize_product(product) for product in products]


@products_bp.get("/<int:product_id>")
def get_product(product_id: int) -> ResponseReturnValue:
    product = db.session.get(Product, product_id)

    if product is None:
        return {"message": "Product not found"}, 404

    return serialize_product(product)


@products_bp.post("")
def create_product() -> ResponseReturnValue:
    data = request.get_json()

    if not isinstance(data, dict):
        return {"message": "Expected a JSON object"}, 400

    name = data.get("name")
    stock = data.get("stock")
    category_id = data.get("category_id")

    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return {"message": "Invalid product name"}, 400

    if type(stock) is not int or not 0 <= stock <= 2_147_483_647:
        return {"message": "Invalid stock"}, 400

    category = None
    if category_id is not None:
        if type(category_id) is not int or not 1 <= category_id <= 2_147_483_647:
            return {"message": "Invalid category ID"}, 400

        category = db.session.get(Category, category_id)
        if category is None:
            return {"message": "Category not found"}, 404

    product = Product(
        name=name.strip(),  # type: ignore
        stock=stock,  # type: ignore
    )
    product.category = category

    try:
        db.session.add(product)
        db.session.flush()

        response = serialize_product(product)

        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        raise

    return (
        response,
        201,
        {
            "Location": url_for(
                ".get_product",
                product_id=response["id"],
            )
        },
    )


@products_bp.put("/<int:product_id>")
def replace_product(product_id: int) -> ResponseReturnValue:

    product = db.session.get(Product, product_id)

    if product is None:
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

    product.name = name.strip()

    product.stock = stock

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    return "", 204


@products_bp.patch("/<int:product_id>")
def update_product(product_id: int) -> ResponseReturnValue:

    product = db.session.get(Product, product_id)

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

    for field, value in changes.items():
        setattr(product, field, value)

    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    return serialize_product(product), 200


@products_bp.delete("/<int:product_id>")
def delete_product(product_id: int) -> ResponseReturnValue:

    product = db.session.get(Product, product_id)

    if product is None:
        return {"message": "Product not found"}, 404

    try:
        db.session.delete(product)
        db.session.commit()

    except SQLAlchemyError:
        db.session.rollback()
        raise

    return "", 204


def serialize_product(product: Product):
    return {
        "id": product.id,
        "name": product.name,
        "stock": product.stock,
        "description": product.description,
        "category_id": product.category_id,
    }
