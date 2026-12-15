from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from app.core.config import Config
from app.core.database import init_db
from app.api import auth_bp, admin_bp


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)
    JWTManager(app)

    # Initialize database
    with app.app_context():
        init_db()

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    # Health check
    @app.route("/health")
    def health_check():
        return jsonify({"status": "ok", "version": app.config["APP_VERSION"]})

    # Error handlers
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Bad Request", "details": [{"message": str(e)}]}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Unauthorized", "details": [{"message": str(e)}]}), 401

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"error": "Forbidden", "details": [{"message": str(e)}]}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not Found", "details": [{"message": str(e)}]}), 404

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"error": "Internal Server Error", "details": [{"message": str(e)}]}), 500

    return app