from flask import Flask


def create_app() -> Flask:
    app = Flask(import_name=__name__, static_folder=None)

    @app.get("/health")
    def health():
        return {"status": "UP"}

    return app
