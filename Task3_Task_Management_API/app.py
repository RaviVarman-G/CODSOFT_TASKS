"""Application factory and entry point.  Run:  python app.py"""
from flask import Flask, jsonify

from errors import register_error_handlers
from extensions import db
from routes.auth_routes import bp as auth_bp
from routes.docs_routes import bp as docs_bp
from routes.task_routes import bp as task_bp


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    if test_config:
        app.config.update(test_config)
    app.url_map.strict_slashes = False

    db.init_app(app)
    register_error_handlers(app)
    for blueprint in (auth_bp, task_bp, docs_bp):
        app.register_blueprint(blueprint)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    with app.app_context():
        db.create_all()
    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=5002)  # 5002 so it can run beside Tasks 1 and 2
