from typing import Any

from flask import url_for
from flask_openapi.blueprint import APIBlueprint
from flask_openapi.models.tag import Tag

from inventory_api.dependencies import get_product_service
from inventory_api.models.product import Product
from inventory_api.routes import problem_responses
from inventory_api.schemas.common import PageResponse
from inventory_api.schemas.product import (
    ProductCreate,
    ProductPatch,
    ProductPath,
    ProductQuery,
    ProductReplace,
    ProductResponse,
)

products_bp = APIBlueprint(
    "products",
    __name__,
    url_prefix="/api/v1/products",
    abp_tags=[Tag(name="Products")],
    abp_responses=problem_responses(400),
)


@products_bp.get("", summary="List products", responses={200: PageResponse[ProductResponse]})
def get_products(query: ProductQuery) -> dict[str, Any]:
    page = get_product_service().list_products(query)

    return PageResponse[ProductResponse].model_validate(page).model_dump(mode="json")


@products_bp.get(
    "/<int:product_id>",
    summary="Get a product",
    responses={200: ProductResponse, **problem_responses(404)},
)
def get_product(path: ProductPath) -> dict[str, Any]:
    product = get_product_service().get_product(path.product_id)

    return serialize_product(product)


@products_bp.post(
    "",
    summary="Create a product",
    responses={201: ProductResponse, **problem_responses(404)},
)
def create_product(body: ProductCreate) -> tuple[dict[str, Any], int, dict[str, str]]:
    product = get_product_service().create_product(body)

    return (
        serialize_product(product),
        201,
        {"Location": url_for(".get_product", product_id=product.id)},
    )


@products_bp.put(
    "/<int:product_id>",
    summary="Replace a product",
    responses={204: None, **problem_responses(404)},
)
def replace_product(path: ProductPath, body: ProductReplace) -> tuple[str, int]:
    get_product_service().replace_product(path.product_id, body)

    return "", 204


@products_bp.patch(
    "/<int:product_id>",
    summary="Update a product partially",
    responses={200: ProductResponse, **problem_responses(404)},
)
def update_product(path: ProductPath, body: ProductPatch) -> tuple[dict[str, Any], int]:
    product = get_product_service().update_product(path.product_id, body)

    return serialize_product(product), 200


@products_bp.delete(
    "/<int:product_id>",
    summary="Delete a product",
    responses={204: None, **problem_responses(404, 409)},
)
def delete_product(path: ProductPath) -> tuple[str, int]:
    get_product_service().delete_product(path.product_id)

    return "", 204


def serialize_product(product: Product) -> dict[str, int | str | None]:
    return ProductResponse.model_validate(product).model_dump(mode="json")
