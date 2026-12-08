class Config:
    APP_NAME = "Inventory API"
    APP_VERSION = "0.1.0"

    TESTING = False

    MAX_CONTENT_LENGTH = 2 * 1024 * 1024

    SQLALCHEMY_DATABASE_URI = None

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    LOG_LEVEL = "INFO"

    # Serve Swagger UI and the spec under /openapi. Disable in production with
    # FLASK_OPENAPI_DOCS_ENABLED=false.
    OPENAPI_DOCS_ENABLED = True
