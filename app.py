import os
from flask import Flask, jsonify, send_from_directory
import config
from database import init_db, seed_sample_data
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.complaint_routes import complaint_bp
from routes.public_routes import public_bp


def create_app(db_path=None, upload_dir=None, seed=True):
    if db_path:
        config.DB_PATH = db_path
    if upload_dir:
        config.UPLOAD_DIR = upload_dir

    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 30 * 1024 * 1024  # 30 MB max request

    init_db(config.DB_PATH)
    if seed:
        seed_sample_data(config.DB_PATH)

    app.register_blueprint(auth_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(complaint_bp)
    app.register_blueprint(admin_bp)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        return response

    @app.route("/uploads/<path:filename>")
    def serve_upload(filename):
        return send_from_directory(config.UPLOAD_DIR, filename)

    @app.route("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.errorhandler(413)
    def request_too_large(_err):
        return jsonify({"error": "Uploaded files exceed the maximum allowed total size (30 MB)."}), 413

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Requested endpoint not found."}), 404

    return app


if __name__ == "__main__":
    application = create_app()
    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "0.0.0.0")
    application.run(host=host, port=port, debug=False)
