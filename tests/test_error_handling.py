"""End-to-end tests for the error contract: every failure is an RFC 9457 problem+json body."""

import logging
from http import HTTPStatus
from uuid import uuid4

import pytest
from werkzeug.test import TestResponse

from inventory_api.routes import products as product_routes

PRODUCTS_URL = "/api/v1/products"
CATEGORIES_URL = "/api/v1/categories"


def assert_problem(response: TestResponse, status: int, code: str) -> dict:
    assert response.status_code == status
    assert response.content_type == "application/problem+json"
    body = response.get_json()
    assert body["type"] == "about:blank"
    assert body["title"] == HTTPStatus(status).phrase
    assert body["status"] == status
    assert body["code"] == code
    assert body["request_id"] == response.headers["X-Request-ID"]
    return body


def movements_url(product_id: int) -> str:
    return f"{PRODUCTS_URL}/{product_id}/stock-movements"


# --- Domain exceptions -> 404 / 409 -------------------------------------------------------


def test_missing_product_returns_404_problem(client, db_tables):
    response = client.get(f"{PRODUCTS_URL}/1")

    body = assert_problem(response, 404, "product_not_found")
    assert body["detail"] == "Product not found"
    assert "errors" not in body


def test_duplicate_category_returns_409_problem(client, category_id):
    response = client.post(CATEGORIES_URL, json={"name": "Tools"})

    body = assert_problem(response, 409, "category_already_exists")
    assert body["detail"] == "Category already exists"


def test_delete_product_with_movements_returns_409_problem(client, existing_product):
    product_url = f"{PRODUCTS_URL}/{existing_product['id']}"
    client.post(
        movements_url(existing_product["id"]), json={"operation_id": str(uuid4()), "delta": 1}
    )

    response = client.delete(product_url)

    assert_problem(response, 409, "product_has_movements")
    assert client.get(product_url).status_code == 200


def test_stock_movement_for_missing_product_returns_404_problem(client, db_tables):
    response = client.post(movements_url(1), json={"operation_id": str(uuid4()), "delta": 1})

    assert_problem(response, 404, "product_not_found")


def test_stock_movement_below_zero_returns_409_problem(client, existing_product):
    response = client.post(
        movements_url(existing_product["id"]),
        json={"operation_id": str(uuid4()), "delta": -(existing_product["stock"] + 1)},
    )

    body = assert_problem(response, 409, "insufficient_stock")
    assert body["detail"] == "Insufficient stock"


def test_stock_movement_reused_operation_id_with_other_delta_returns_409_problem(
    client, existing_product
):
    url = movements_url(existing_product["id"])
    operation_id = str(uuid4())
    client.post(url, json={"operation_id": operation_id, "delta": 1})

    response = client.post(url, json={"operation_id": operation_id, "delta": 2})

    assert_problem(response, 409, "idempotency_conflict")


# --- Request validation -> 400 ------------------------------------------------------------


def test_invalid_body_returns_400_problem_with_field_errors(client, db_tables):
    response = client.post(PRODUCTS_URL, json={"name": 42, "secret": "s3cr3t-value"})

    body = assert_problem(response, 400, "validation_error")
    assert body["detail"] == "Request validation failed"
    assert body["errors"] == [
        {"loc": ["name"], "type": "string_type", "msg": "Input should be a valid string"},
        {"loc": ["secret"], "type": "extra_forbidden", "msg": "Extra inputs are not permitted"},
    ]
    assert "s3cr3t-value" not in response.get_data(as_text=True)


def test_malformed_json_body_returns_400_problem(client, db_tables):
    response = client.post(PRODUCTS_URL, data="{not json", content_type="application/json")

    body = assert_problem(response, 400, "validation_error")
    assert [error["loc"] for error in body["errors"]] == [[]]


def test_invalid_query_returns_400_problem(client, db_tables):
    response = client.get(PRODUCTS_URL, query_string={"page": "first"})

    body = assert_problem(response, 400, "validation_error")
    assert [error["loc"] for error in body["errors"]] == [["page"]]


def test_out_of_range_path_id_returns_400_problem(client, db_tables):
    response = client.get(f"{PRODUCTS_URL}/0")

    body = assert_problem(response, 400, "validation_error")
    assert [error["loc"] for error in body["errors"]] == [["product_id"]]


def test_zero_stock_movement_delta_returns_400_problem(client, existing_product):
    response = client.post(
        movements_url(existing_product["id"]), json={"operation_id": str(uuid4()), "delta": 0}
    )

    body = assert_problem(response, 400, "validation_error")
    assert [error["loc"] for error in body["errors"]] == [["delta"]]


# --- Werkzeug HTTP exceptions -------------------------------------------------------------


def test_unknown_route_returns_404_problem(client):
    response = client.get("/api/v1/unknown")

    assert_problem(response, 404, "http_404")


def test_method_not_allowed_returns_405_problem_and_keeps_allow_header(client):
    response = client.patch(PRODUCTS_URL)

    assert_problem(response, 405, "http_405")
    assert set(response.allow) >= {"GET", "POST"}


# --- Unexpected exceptions -> generic 500 -------------------------------------------------


class ExplodingProductService:
    def get_product(self, product_id: int):
        raise RuntimeError("secret internal detail")


@pytest.fixture
def exploding_product_service(monkeypatch):
    monkeypatch.setattr(product_routes, "get_product_service", ExplodingProductService)


@pytest.mark.usefixtures("exploding_product_service")
def test_unexpected_error_returns_generic_500_problem_and_is_logged(app, client, caplog):
    # Outside TESTING/debug Flask wraps unhandled errors in InternalServerError, which reaches
    # the HTTPException handler. PROPAGATE_EXCEPTIONS=False reproduces production behaviour.
    app.config["PROPAGATE_EXCEPTIONS"] = False

    with caplog.at_level(logging.ERROR):
        response = client.get(f"{PRODUCTS_URL}/1")

    body = assert_problem(response, 500, "http_500")
    assert body["detail"] == "An internal server error occurred"
    assert "secret internal detail" not in response.get_data(as_text=True)
    assert any(record.exc_info for record in caplog.records if record.levelno == logging.ERROR)


@pytest.mark.usefixtures("exploding_product_service")
def test_unexpected_error_propagates_in_testing_mode(client):
    with pytest.raises(RuntimeError, match="secret internal detail"):
        client.get(f"{PRODUCTS_URL}/1")


# --- OpenAPI documentation ----------------------------------------------------------------


def test_openapi_spec_documents_problem_responses(client):
    response = client.get("/openapi/openapi.json")

    assert response.status_code == 200
    spec = response.get_json()
    problem_ref = {"$ref": "#/components/schemas/ProblemDetail"}
    get_product = spec["paths"]["/api/v1/products/{product_id}"]["get"]
    for status in ("400", "404"):
        content = get_product["responses"][status]["content"]
        assert content == {"application/problem+json": {"schema": problem_ref}}
    assert {"ProblemDetail", "FieldError"} <= spec["components"]["schemas"].keys()
    assert "/api/v1/products/{product_id}/stock-movements" in spec["paths"]


def test_swagger_ui_is_served(client):
    assert client.get("/openapi/swagger").status_code == 200
