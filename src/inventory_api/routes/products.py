from flask import Blueprint, request, url_for
from flask.typing import ResponseReturnValue
from pydantic import ValidationError

from inventory_api.dependencies import get_product_service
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

    page = get_product_service().list_products(query)

    return PageResponse[ProductResponse].model_validate(page).model_dump(mode="json")


@products_bp.get("/<int:product_id>")
def get_product(product_id: int) -> ResponseReturnValue:
    product = get_product_service().get_product(product_id)

    return serialize_product(product)


@products_bp.post("")
def create_product() -> ResponseReturnValue:
    try:
        dto = ProductCreate.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    product = get_product_service().create_product(dto)

    return (
        serialize_product(product),
        201,
        {"Location": url_for(".get_product", product_id=product.id)},
    )


@products_bp.put("/<int:product_id>")
def replace_product(product_id: int) -> ResponseReturnValue:
    try:
        dto = ProductReplace.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    get_product_service().replace_product(product_id, dto)

    return "", 204


@products_bp.patch("/<int:product_id>")
def update_product(product_id: int) -> ResponseReturnValue:
    try:
        dto = ProductPatch.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    product = get_product_service().update_product(product_id, dto)

    return serialize_product(product), 200


@products_bp.delete("/<int:product_id>")
def delete_product(product_id: int) -> ResponseReturnValue:
    get_product_service().delete_product(product_id)

    return "", 204


def serialize_product(product: Product) -> dict[str, int | str | None]:
    return ProductResponse.model_validate(product).model_dump(mode="json")
