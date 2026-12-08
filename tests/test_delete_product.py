from uuid import uuid4

import pytest

from inventory_api.dependencies import get_product_service
from inventory_api.exceptions import ProductHasMovementsError
from inventory_api.extensions import db
from inventory_api.models import Product, StockMovement


def test_delete_product_with_movements_raises_has_movements(app, existing_product):
    with app.app_context():
        movement = StockMovement(operation_id=uuid4(), delta=3, stock_after=3)  # pyright: ignore[reportCallIssue]
        movement.product_id = existing_product["id"]
        db.session.add(movement)
        db.session.commit()

        with pytest.raises(ProductHasMovementsError):
            get_product_service().delete_product(existing_product["id"])

        assert db.session.get(Product, existing_product["id"]) is not None


def test_delete_product(client, existing_product):
    location = f"/api/v1/products/{existing_product['id']}"

    response = client.delete(location)

    assert response.status_code == 204
    assert response.data == b""
    assert client.get(location).status_code == 404

    category = client.get(f"/api/v1/categories/{existing_product['category_id']}")
    assert category.status_code == 200
    assert category.get_json()["products"] == []
