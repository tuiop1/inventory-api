import logging
from time import perf_counter
from uuid import uuid4

from flask import Flask, Response, g, request

logger = logging.getLogger(__name__)


def register_hooks(app: Flask) -> None:

    @app.before_request
    def before_request() -> None:
        g.request_id = uuid4().hex
        g.start_time = perf_counter()

    @app.after_request
    def after_request(response: Response) -> Response:
        request_id = getattr(g, "request_id", None)
        start_time = getattr(g, "start_time", None)

        if request_id is not None:
            response.headers["X-Request-ID"] = request_id

        duration = (
            round((perf_counter() - start_time) * 1000, 2) if start_time is not None else None
        )

        logger.info(
            "request_completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "route": (request.url_rule.rule if request.url_rule else None),
                "status_code": response.status_code,
                "duration_ms": duration,
            },
        )

        return response
