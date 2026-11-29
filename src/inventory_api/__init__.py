from flask import Flask


def create_app() -> Flask:
    app = Flask(import_name=__name__, static_folder=None)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "UP"}

    @app.get("/info")
    def info():
        return {"name": app.name, "version": "0.1.0"}

    @app.get("/products")
    def get_products():
        return {}
    return app

