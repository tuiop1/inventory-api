import logging

from flask import Blueprint, current_app
from flask.typing import ResponseReturnValue
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from inventory_api.extensions import db

system_bp = Blueprint("system", __name__)

logger = logging.getLogger(__name__)


@system_bp.get("/health")
def health() -> dict[str, str]:
    return {"status": "UP"}


@system_bp.get("/ready")
def readiness() -> ResponseReturnValue:
    try:
        with db.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    except SQLAlchemyError:
        logger.warning("database_readiness_failed")
        return {"status": "DOWN"}, 503

    return {"status": "UP"}, 200


@system_bp.get("/api/v1/info")
def info() -> dict[str, str]:
    return {"name": current_app.config["APP_NAME"], "version": current_app.config["APP_VERSION"]}
