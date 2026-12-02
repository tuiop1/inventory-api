from flask import Blueprint, current_app

system_bp = Blueprint("system", __name__)


@system_bp.get("/health")
def health() -> dict[str, str]:
    return {"status": "UP"}


@system_bp.get("/api/v1/info")
def info() -> dict[str, str]:
    return {"name": current_app.config["APP_NAME"], "version": current_app.config["APP_VERSION"]}
