from flask import Blueprint, request, url_for
from flask.typing import ResponseReturnValue
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from inventory_api.extensions import db
from inventory_api.models.category import Category
from inventory_api.models.product import Product
from inventory_api.routes import validation_error_response
from inventory_api.schemas.common import PageResponse
from inventory_api.schemas.product import (
    ProductCreate,
    ProductPatch,
    ProductQuery,
    ProductReplace,
    ProductResponse,
)

products_bp = Blueprint("products", __name__)


@products_bp.get("")
def get_products() -> ResponseReturnValue:
    try:
        query = ProductQuery.model_validate(request.args.to_dict())
    except ValidationError as exc:
        return validation_error_response(exc)

    stmt = select(Product).order_by(Product.id)

    if query.name:
        stmt = stmt.where(Product.name.icontains(query.name, autoescape=True))

    if query.category_id is not None:
        stmt = stmt.where(Product.category_id == query.category_id)

    page = db.paginate(
        stmt,
        page=query.page,
        per_page=query.per_page,
        max_per_page=100,
        error_out=False,
    )

    return PageResponse[ProductResponse].model_validate(page).model_dump(mode="json")


@products_bp.get("/<int:product_id>")
def get_product(product_id: int) -> ResponseReturnValue:
    product = db.session.get(Product, product_id)

    if product is None:
        return {"message": "Product not found"}, 404

    return serialize_product(product)


@products_bp.post("")
def create_product() -> ResponseReturnValue:
    try:
        dto = ProductCreate.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    product = Product()
    error = apply_product_changes(product, dto)
    if error is not None:
        return error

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

    try:
        dto = ProductReplace.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    error = apply_product_changes(product, dto)
    if error is not None:
        return error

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

    try:
        dto = ProductPatch.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    error = apply_product_changes(product, dto)
    if error is not None:
        return error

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


def apply_product_changes(
    product: Product, dto: ProductCreate | ProductPatch
) -> tuple[dict[str, str], int] | None:
    changes = dto.model_dump(exclude_unset=True)
    if "category_id" in changes:
        category_id = changes.pop("category_id")
        category = None
        if category_id is not None:
            category = db.session.get(Category, category_id)
            if category is None:
                return {"message": "Category not found"}, 404

        product.category = category

    for field, value in changes.items():
        setattr(product, field, value)
    return None


def serialize_product(product: Product) -> dict[str, int | str | None]:
    return ProductResponse.model_validate(product).model_dump(mode="json")
