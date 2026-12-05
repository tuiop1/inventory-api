import pytest


def test_post_product_with_category(client, category_id):
    response = client.post(
        "/api/v1/products",
        json={
            "name": " Wrench ",
            "stock": 3,
            "description": " Adjustable wrench ",
            "category_id": category_id,
        },
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body == {
        "id": body["id"],
        "name": "Wrench",
        "stock": 3,
        "description": "Adjustable wrench",
        "category_id": category_id,
    }
    assert response.headers["Location"] == f"/api/v1/products/{body['id']}"

    product = client.get(response.headers["Location"])
    assert product.status_code == 200
    assert product.get_json() == body


@pytest.mark.parametrize("category", [{}, {"category_id": None}], ids=["omitted", "null"])
def test_post_product_without_category(client, db_tables, category):
    response = client.post("/api/v1/products", json={"name": "Wrench", "stock": 3, **category})

    assert response.status_code == 201
    body = response.get_json()
    assert body["category_id"] is None
    assert body["description"] is None
    assert client.get(response.headers["Location"]).get_json() == body
