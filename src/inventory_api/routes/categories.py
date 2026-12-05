from flask import Blueprint, request, url_for
from flask.typing import ResponseReturnValue
from sqlalchemy import Select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import selectinload

from inventory_api.extensions import db
from inventory_api.models.category import Category

categories_bp = Blueprint("categories", __name__)


@categories_bp.get("/<int:category_id>")
def get_category(category_id: int):

    stmt = (
        Select(Category).where(Category.id == category_id).options(selectinload(Category.products))
    )

    category = db.session.scalars(stmt).one_or_none()

    if category is None:
        return {"message": "Category not found"}, 404

    return {
        "id": category.id,
        "name": category.name,
        "products": [
            {
                "id": product.id,
                "name": product.name,
                "stock": product.stock,
            }
            for product in category.products
        ],
    }


@categories_bp.get("")
def get_all_categories() -> ResponseReturnValue:

    stmt = Select(Category).order_by(Category.id)

    raw_id = request.args.get("id")
    if raw_id is not None:
        try:
            category_id = int(raw_id)
        except ValueError:
            return {"message": "id must be a positive integer"}, 400

        if category_id < 1:
            return {"message": "id must be a positive integer"}, 400

        stmt = stmt.where(Category.id == category_id)

    name = request.args.get("name", "").strip()
    if name:
        stmt = stmt.where(Category.name.icontains(name, autoescape=True))

    try:
        page_number = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "20"))
    except ValueError:
        return {"message": "page and per_page must be integers"}, 400

    if page_number < 1 or per_page < 1:
        return {"message": "page and per_page must be at least 1"}, 400

    page = db.paginate(
        stmt,
        page=page_number,
        per_page=per_page,
        max_per_page=100,
        error_out=False,
    )

    return {
        "items": [{"id": category.id, "name": category.name} for category in page.items],
        "page": page.page,
        "per_page": page.per_page,
        "total": page.total,
        "pages": page.pages,
        "next_page": page.next_num,
    }


@categories_bp.post("")
def create_category() -> ResponseReturnValue:
    data = request.get_json()

    if not isinstance(data, dict):
        return {"message": "Expected a JSON object"}, 400

    name = data.get("name")

    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return {"message": "Invalid category name"}, 400

    name = name.strip()
    category = Category(name=name)  # pyright: ignore[reportCallIssue]

    try:
        db.session.add(category)
        db.session.flush()

        response = {"id": category.id, "name": category.name}
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        existing_id = db.session.scalar(Select(Category.id).where(Category.name == name))
        if existing_id is not None:
            return {"message": "Category already exists"}, 409
        raise

    except SQLAlchemyError:
        db.session.rollback()
        raise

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
