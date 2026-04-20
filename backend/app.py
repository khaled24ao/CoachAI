"""Flask application factory.

Creates and configures the Flask application instance, registers blueprints,
initializes extensions, and sets up logging, rate limiting, and security.
"""

import os
from typing import Any
from datetime import datetime
from flask import Flask, jsonify, request, g, render_template
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Load environment variables FIRST before any other imports
from dotenv import load_dotenv
load_dotenv()

from config import Config

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def get_db():
    """Lazy database import to avoid circular imports."""
    from backend.infra.database import db, init_db
    return db, init_db


def get_logger():
    """Lazy logger import."""
    from backend.utils.logger import setup_logger
    return setup_logger


limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)


def create_app(test_config: dict = None) -> Flask:
    """Application factory pattern.

    Creates and configures the Flask application.

    Args:
        test_config: Optional test configuration override
    
    Returns:
        Flask: Configured Flask application instance.
    """
    app = Flask(__name__, static_folder=os.path.join(BASE_DIR, 'static'), template_folder=os.path.join(BASE_DIR, 'templates'))
    
    if test_config:
        app.config.update(test_config)
    else:
        app.config.from_object(Config)

    # Initialize logger
    logger = get_logger()(__name__, app.config["LOG_LEVEL"])
    app.logger.info("Initializing CoachAI application")

    # Initialize rate limiter with memory storage (in production use Redis)
    limiter.init_app(app)

    # Initialize extensions
    db, init_db = get_db()
    db.init_app(app)
    jwt = JWTManager(app)

    # Configure CORS with security
    CORS(
        app,
        origins=app.config["CORS_ORIGINS"],
        supports_credentials=True,
        max_age=3600
    )

    # Initialize database with schema
    init_db(app)

    # Register blueprints with /api/v1 prefix
    from backend.routes.auth import auth_bp
    from backend.routes.coach import coach_bp
    from backend.routes.goals import goals_bp
    from backend.routes.checkin import checkin_bp
    from backend.routes.insights import insights_bp

    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(coach_bp, url_prefix="/api/v1/coach")
    app.register_blueprint(goals_bp, url_prefix="/api/v1/goals")
    app.register_blueprint(checkin_bp, url_prefix="/api/v1/checkin")
    app.register_blueprint(insights_bp, url_prefix="/api/v1/insights")

    # Frontend routes
    @app.route("/", methods=["GET"])
    def index() -> tuple:
        """Serve the main frontend page."""
        return render_template("index.html")

    @app.route("/health", methods=["GET"])
    def health_check() -> tuple:
        """Health check endpoint."""
        return jsonify({
            "status": "healthy",
            "service": "CoachAI",
            "timestamp": datetime.utcnow().isoformat()
        }), 200

    @app.route("/api/health", methods=["GET"])
    def api_health_check() -> tuple:
        """API health check endpoint."""
        return jsonify({
            "status": "healthy",
            "service": "CoachAI",
            "timestamp": datetime.utcnow().isoformat()
        }), 200

    # Dashboard endpoint
    @app.route("/api/v1/dashboard", methods=["GET"])
    @jwt_required()
    def dashboard() -> tuple:
        """Get dashboard metrics."""
        try:
            from backend.services.analytics_service import analytics_service
            from backend.utils.responses import success_response, error_response
            user_id = get_jwt_identity()
            metrics = analytics_service.get_dashboard_metrics(user_id)
            return success_response({"metrics": metrics})
        except Exception as e:
            logger.error(f"Dashboard error: {e}")
            return error_response("server_error", "Failed to get dashboard", status_code=500)

    # Error handlers
    @app.errorhandler(404)
    def not_found(error: Any) -> tuple:
        """Handle 404 errors."""
        return jsonify({"error": "Not found", "message": str(error)}), 404

    @app.errorhandler(500)
    def internal_error(error: Any) -> tuple:
        """Handle 500 errors."""
        app.logger.error(f"Internal server error: {error}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

    @app.errorhandler(429)
    def rate_limit_error(error: Any) -> tuple:
        """Handle rate limit errors."""
        return jsonify({
            "error": "rate_limit_exceeded",
            "message": "Too many requests"
        }), 429

    # Security headers middleware
    @app.after_request
    def security_headers(response: "Flask.response_class") -> "Flask.response_class":
        """Add security headers to all responses."""
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self' http://127.0.0.1:5000;"
        return response

    @app.before_request
    def before_request() -> None:
        """Set up request context."""
        g.request_id = request.headers.get("X-Request-ID", None)
        g.start_time = datetime.utcnow()

    @app.after_request
    def log_request(response: "Flask.response_class") -> "Flask.response_class":
        """Log request completion."""
        if hasattr(g, 'start_time'):
            duration = (datetime.utcnow() - g.start_time).total_seconds()
            app.logger.info(f"Request {request.method} {request.path} - {response.status_code} - {duration:.3f}s")
        return response

    app.logger.info("CoachAI application initialized successfully")
    return app