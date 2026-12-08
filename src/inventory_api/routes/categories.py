from typing import Any

from flask import url_for
from flask_openapi.blueprint import APIBlueprint
from flask_openapi.models.tag import Tag

from inventory_api.dependencies import get_category_service
from inventory_api.models.category import Category
from inventory_api.routes import problem_responses
from inventory_api.schemas.category import (
    CategoryCreate,
    CategoryDetailResponse,
    CategoryPatch,
    CategoryPath,
    CategoryQuery,
    CategoryResponse,
)
from inventory_api.schemas.common import PageResponse

categories_bp = APIBlueprint(
    "categories",
    __name__,
    url_prefix="/api/v1/categories",
    abp_tags=[Tag(name="Categories")],
    abp_responses=problem_responses(400),
)


@categories_bp.get(
    "/<int:category_id>",
    summary="Get a category with its products",
    responses={200: CategoryDetailResponse, **problem_responses(404)},
)
def get_category(path: CategoryPath) -> dict[str, Any]:
    category = get_category_service().get_category(path.category_id)

    return CategoryDetailResponse.model_validate(category).model_dump(mode="json")


@categories_bp.get("", summary="List categories", responses={200: PageResponse[CategoryResponse]})
def get_all_categories(query: CategoryQuery) -> dict[str, Any]:
    page = get_category_service().list_categories(query)

    return PageResponse[CategoryResponse].model_validate(page).model_dump(mode="json")


@categories_bp.post(
    "",
    summary="Create a category",
    responses={201: CategoryResponse, **problem_responses(409)},
)
def create_category(body: CategoryCreate) -> tuple[dict[str, Any], int, dict[str, str]]:
    category = get_category_service().create_category(body)

    return (
        serialize_category(category),
        201,
        {"Location": url_for(".get_category", category_id=category.id)},
    )


@categories_bp.put(
    "/<int:category_id>",
    summary="Replace a category",
    responses={204: None, **problem_responses(404, 409)},
)
def replace_category(path: CategoryPath, body: CategoryCreate) -> tuple[str, int]:
    get_category_service().update_category(path.category_id, body)

    return "", 204


@categories_bp.patch(
    "/<int:category_id>",
    summary="Update a category partially",
    responses={200: CategoryResponse, **problem_responses(404, 409)},
)
def update_category(path: CategoryPath, body: CategoryPatch) -> tuple[dict[str, Any], int]:
    category = get_category_service().update_category(path.category_id, body)

    return serialize_category(category), 200


@categories_bp.delete(
    "/<int:category_id>",
    summary="Delete a category",
    responses={204: None, **problem_responses(404)},
)
def delete_category(path: CategoryPath) -> tuple[str, int]:
    get_category_service().delete_category(path.category_id)

    return "", 204


def serialize_category(category: Category) -> dict[str, int | str]:
    return CategoryResponse.model_validate(category).model_dump(mode="json")
