import logging
from uuid import UUID

import pytest


@pytest.mark.parametrize(
    ("path", "status_code"),
    [("/health", 200), ("/missing", 404)],
)
def test_response_has_request_id_header(client, path, status_code):
    response = client.get(path)

    assert response.status_code == status_code
    request_id = response.headers["X-Request-ID"]
    parsed_id = UUID(request_id)
    assert parsed_id.version == 4
    assert parsed_id.hex == request_id


def test_request_ids_are_unique(client):
    first = client.get("/health").headers["X-Request-ID"]
    second = client.get("/health").headers["X-Request-ID"]

    assert first != second


def test_request_id_is_generated_when_client_sends_one(client):
    supplied_id = "12345678123442348234123456789abc"

    response = client.get("/health", headers={"X-Request-ID": supplied_id})

    assert response.headers["X-Request-ID"] != supplied_id


def test_request_log_uses_response_request_id(app, client, caplog):
    with caplog.at_level(logging.INFO, logger=app.logger.name):
        response = client.get("/health")

    request_id = response.headers["X-Request-ID"]
    [record] = [r for r in caplog.records if r.getMessage() == "request_completed"]
    # The fields arrive as LogRecord attributes via `extra=`, which the JSON formatter emits.
    assert record.__dict__["request_id"] == request_id
    assert record.__dict__["method"] == "GET"
    assert record.__dict__["route"] == "/health"
    assert record.__dict__["status_code"] == 200
