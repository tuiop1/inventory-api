from flask import Blueprint, request, url_for
from flask.typing import ResponseReturnValue
from pydantic import ValidationError

from inventory_api.dependencies import get_category_service
from inventory_api.models.category import Category
from inventory_api.routes import validation_error_response
from inventory_api.schemas.category import (
    CategoryCreate,
    CategoryDetailResponse,
    CategoryPatch,
    CategoryQuery,
    CategoryResponse,
)
from inventory_api.schemas.common import PageResponse

categories_bp = Blueprint("categories", __name__)


@categories_bp.get("/<int:category_id>")
def get_category(category_id: int) -> ResponseReturnValue:
    category = get_category_service().get_category(category_id)

    return CategoryDetailResponse.model_validate(category).model_dump(mode="json")


@categories_bp.get("")
def get_all_categories() -> ResponseReturnValue:
    try:
        query = CategoryQuery.model_validate(request.args.to_dict())
    except ValidationError as exc:
        return validation_error_response(exc)

    page = get_category_service().list_categories(query)

    return PageResponse[CategoryResponse].model_validate(page).model_dump(mode="json")


@categories_bp.post("")
def create_category() -> ResponseReturnValue:
    try:
        dto = CategoryCreate.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    category = get_category_service().create_category(dto)

    return (
        serialize_category(category),
        201,
        {"Location": url_for(".get_category", category_id=category.id)},
    )


@categories_bp.put("/<int:category_id>")
def replace_category(category_id: int) -> ResponseReturnValue:
    try:
        dto = CategoryCreate.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    get_category_service().update_category(category_id, dto)

    return "", 204


@categories_bp.patch("/<int:category_id>")
def update_category(category_id: int) -> ResponseReturnValue:
    try:
        dto = CategoryPatch.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    category = get_category_service().update_category(category_id, dto)

    return serialize_category(category), 200


@categories_bp.delete("/<int:category_id>")
def delete_category(category_id: int) -> ResponseReturnValue:
    get_category_service().delete_category(category_id)

    return "", 204


def serialize_category(category: Category) -> dict[str, int | str]:
    return CategoryResponse.model_validate(category).model_dump(mode="json")
