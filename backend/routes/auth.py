"""Authentication routes.

Handles user registration, login, and retrieving current user info.
All routes under /api/v1/auth prefix.
"""

import logging
from flask import Blueprint, request
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity

from backend.models.user import User
from backend.infra.database import db
from backend.utils.validators import validate_email, validate_password, validate_required
from backend.utils.responses import success_response, error_response

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register() -> tuple:
    """Register a new user.

    Request body:
        username (str): required
        email (str): required, valid email format
        password (str): required, min 8 chars

    Returns:
        201: User created with JWT tokens
        400: Validation error
        409: Username or email already exists
        500: Server error
    """
    try:
        # Enforce request body size limit (2000 chars)
        if request.content_length and request.content_length > 2000:
            return error_response("request_too_large", "Request body exceeds 2000 character limit", status_code=413)

        data = request.get_json()

        # Validate required fields
        errors = validate_required(data, ["username", "email", "password"])
        if errors:
            return error_response("validation_error", errors, status_code=400)

        username = str(data["username"]).strip()
        email = str(data["email"]).strip()
        password = str(data["password"])

        # Validate email
        if not validate_email(email):
            return error_response("invalid_email", "Invalid email format", status_code=400)

        # Validate password
        password_errors = validate_password(password, min_length=8, require_upper=True, require_lower=True, require_digit=True)
        if password_errors:
            return error_response("invalid_password", password_errors, status_code=400)

        # Check for existing user
        if User.query.filter_by(username=username).first():
            return error_response("username_exists", "Username already taken", status_code=409)
        if User.query.filter_by(email=email).first():
            return error_response("email_exists", "Email already registered", status_code=409)

        # Create user
        from werkzeug.security import generate_password_hash
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            timezone=data.get("timezone", "UTC"),
        )
        db.session.add(user)
        db.session.commit()

        logger.info(f"User registered: {user.username} (ID: {user.id})")

        # Generate JWT tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)

        return success_response({
            "user": user.to_dict(),
            "access_token": access_token,
            "refresh_token": refresh_token,
        }, status_code=201)

    except Exception as e:
        logger.error(f"Registration error: {e}", exc_info=True)
        db.session.rollback()
        return error_response("server_error", "Registration failed", status_code=500)


@auth_bp.route("/login", methods=["POST"])
def login() -> tuple:
    """Login user and return JWT tokens.

    Request body:
        email (str): required
        password (str): required

    Returns:
        200: User info with JWT tokens
        400: Validation error
        401: Invalid credentials
        500: Server error
    """
    try:
        if request.content_length and request.content_length > 2000:
            return error_response("request_too_large", "Request body exceeds 2000 character limit", status_code=413)

        data = request.get_json()

        errors = validate_required(data, ["email", "password"])
        if errors:
            return error_response("validation_error", errors, status_code=400)

        email = str(data["email"]).strip()
        password = str(data["password"])

        # Find user by email
        user = User.query.filter_by(email=email).first()
        if not user:
            return error_response("invalid_credentials", "Invalid email or password", status_code=401)

        from werkzeug.security import check_password_hash
        if not check_password_hash(user.password_hash, password):
            return error_response("invalid_credentials", "Invalid email or password", status_code=401)

        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)

        logger.info(f"User logged in: {user.email} (ID: {user.id})")

        return success_response({
            "user": user.to_dict(),
            "access_token": access_token,
            "refresh_token": refresh_token,
        })

    except Exception as e:
        logger.error(f"Login error: {e}", exc_info=True)
        return error_response("server_error", "Login failed", status_code=500)


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_current_user() -> tuple:
    """Get current user information.

    Requires:
        JWT token in Authorization header

    Returns:
        200: Current user data
        401: Unauthorized
        404: User not found
        500: Server error
    """
    try:
        user_id = get_jwt_identity()
        user = User.query.get(user_id)

        if not user:
            return error_response("user_not_found", "User not found", status_code=404)

        return success_response({"user": user.to_dict()})
    except Exception as e:
        logger.error(f"Get current user error: {e}")
        return error_response("server_error", "Failed to get user", status_code=500)
