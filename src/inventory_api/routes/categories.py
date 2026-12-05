from flask import Blueprint, request, url_for
from flask.typing import ResponseReturnValue
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import selectinload

from inventory_api.extensions import db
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

    stmt = (
        select(Category).where(Category.id == category_id).options(selectinload(Category.products))
    )

    category = db.session.scalars(stmt).one_or_none()

    if category is None:
        return {"message": "Category not found"}, 404

    return CategoryDetailResponse.model_validate(category).model_dump(mode="json")


@categories_bp.get("")
def get_all_categories() -> ResponseReturnValue:
    try:
        query = CategoryQuery.model_validate(request.args.to_dict())
    except ValidationError as exc:
        return validation_error_response(exc)

    stmt = select(Category).order_by(Category.id)

    if query.id is not None:
        stmt = stmt.where(Category.id == query.id)

    if query.name:
        stmt = stmt.where(Category.name.icontains(query.name, autoescape=True))

    page = db.paginate(
        stmt,
        page=query.page,
        per_page=query.per_page,
        max_per_page=100,
        error_out=False,
    )

    return PageResponse[CategoryResponse].model_validate(page).model_dump(mode="json")


@categories_bp.post("")
def create_category() -> ResponseReturnValue:
    try:
        dto = CategoryCreate.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    category = Category()
    category.name = dto.name
    response = save_category(category)
    if response is None:
        return {"message": "Category already exists"}, 409

    return (
        response,
        201,
        {
            "Location": url_for(
                ".get_category",
                category_id=response["id"],
            )
        },
    )


@categories_bp.put("/<int:category_id>")
@categories_bp.patch("/<int:category_id>")
def update_category(category_id: int) -> ResponseReturnValue:
    category = db.session.get(Category, category_id)
    if category is None:
        return {"message": "Category not found"}, 404

    schema = CategoryPatch if request.method == "PATCH" else CategoryCreate
    try:
        dto = schema.model_validate(request.get_json())
    except ValidationError as exc:
        return validation_error_response(exc)

    if dto.name is None:
        return serialize_category(category), 200

    category.name = dto.name
    response = save_category(category)
    if response is None:
        return {"message": "Category already exists"}, 409

    if request.method == "PUT":
        return "", 204

    return response, 200


@categories_bp.delete("/<int:category_id>")
def delete_category(category_id: int) -> ResponseReturnValue:
    category = db.session.get(Category, category_id)
    if category is None:
        return {"message": "Category not found"}, 404

    try:
        db.session.delete(category)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    return "", 204


def save_category(category: Category) -> dict[str, int | str] | None:
    name = category.name

    try:
        db.session.add(category)
        db.session.flush()

        response = serialize_category(category)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        existing_id = db.session.scalar(select(Category.id).where(Category.name == name))
        if existing_id is not None:
            return None
        raise

    except SQLAlchemyError:
        db.session.rollback()
        raise

    return response


def serialize_category(category: Category) -> dict[str, int | str]:
    return CategoryResponse.model_validate(category).model_dump(mode="json")
