from time import perf_counter
from uuid import uuid4

from flask import Flask, current_app, g, request


def register_hooks(app: Flask) -> None:

    @app.before_request
    def before_request():
        g.request_id = uuid4().hex
        g.start_time = perf_counter()

    @app.after_request
    def after_request(response):
        duration = (perf_counter() - g.start_time) * 1000

        response.headers["X-Request-ID"] = g.request_id

        current_app.logger.info(
            "%s %s %s status=%s duration=%.2fms",
            g.request_id,
            request.method,
            request.path,
            response.status_code,
            duration,
        )

        return response
