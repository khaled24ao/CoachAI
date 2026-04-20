"""Checkin routes.

Handles daily checkin operations. All routes require JWT authentication.
Routes under /api/v1/checkin prefix.
"""

import logging
from datetime import date, timedelta
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.models.checkin import Checkin
from backend.infra.database import db
from backend.utils.validators import validate_required, validate_range
from backend.utils.responses import success_response, error_response
from backend.services.coach_service import coach_service

logger = logging.getLogger(__name__)

checkin_bp = Blueprint("checkin", __name__)


@checkin_bp.route("", methods=["POST"])
@jwt_required()
def create_checkin() -> tuple:
    """Submit a daily checkin.

    Request body:
        mood (int): required, 1-5
        energy (int): required, 1-5
        wins (str): optional
        challenges (str): optional
        tomorrow_plan (str): optional
        date (str): optional, ISO date (defaults to today)

    Side effects:
        Calls coach_service.analyze_checkin() and saves result as insight

    Returns:
        201: Created checkin
        400: Validation error
        409: Checkin already exists for date
        500: Server error
    """
    try:
        if request.content_length and request.content_length > 2000:
            return error_response("request_too_large", "Request body exceeds 2000 character limit", status_code=413)

        user_id = get_jwt_identity()
        data = request.get_json()

        # Validate required fields
        errors = validate_required(data, ["mood", "energy"])
        if errors:
            return error_response("validation_error", errors, status_code=400)

        # Validate mood and energy range (1-5)
        try:
            mood = int(data["mood"])
            energy = int(data["energy"])
        except (ValueError, TypeError):
            return error_response("validation_error", {"mood": "Must be integer", "energy": "Must be integer"}, status_code=400)

        mood_errors = validate_range(mood, 1, 5, "mood")
        energy_errors = validate_range(energy, 1, 5, "energy")
        if mood_errors or energy_errors:
            return error_response("validation_error", mood_errors + energy_errors, status_code=400)

        # Determine checkin date
        checkin_date = date.today()
        if "date" in data and data["date"]:
            try:
                checkin_date = date.fromisoformat(str(data["date"]))
            except ValueError:
                return error_response("invalid_date", "Invalid date format, use YYYY-MM-DD", status_code=400)

        # Check for existing checkin on this date
        existing = Checkin.query.filter_by(user_id=user_id, checkin_date=checkin_date).first()
        if existing:
            return error_response("already_exists", f"Checkin already exists for {checkin_date}", status_code=409)

        # Create checkin
        checkin = Checkin(
            user_id=user_id,
            checkin_date=checkin_date,
            mood=mood,
            energy=energy,
            wins=str(data.get("wins", "")).strip(),
            challenges=str(data.get("challenges", "")).strip(),
            tomorrow_plan=str(data.get("tomorrow_plan", "")).strip(),
        )
        db.session.add(checkin)
        db.session.commit()

        logger.info(f"Checkin created: user {user_id}, date {checkin_date}")

        # Trigger AI analysis and store as insight
        try:
            analysis = coach_service.analyze_checkin(user_id, {
                "mood": mood,
                "energy": energy,
                "wins": checkin.wins,
                "challenges": checkin.challenges,
                "tomorrow_plan": checkin.tomorrow_plan,
            })
            from backend.services.memory_service import memory_service
            memory_service.save_insight(user_id, "checkin_analysis", analysis)
        except Exception as e:
            logger.warning(f"Failed to generate checkin analysis: {e}")

        return success_response({"checkin": checkin.to_dict()}, status_code=201)

    except Exception as e:
        logger.error(f"Create checkin error: {e}", exc_info=True)
        db.session.rollback()
        return error_response("server_error", "Failed to create checkin", status_code=500)


@checkin_bp.route("/today", methods=["GET"])
@jwt_required()
def get_today_checkin() -> tuple:
    """Get today's checkin if it exists.

    Returns:
        200: {exists: bool, checkin: dict|null}
        500: Server error
    """
    try:
        user_id = get_jwt_identity()
        checkin = Checkin.query.filter_by(user_id=user_id, checkin_date=date.today()).first()

        if checkin:
            return success_response({"checkin": checkin.to_dict(), "exists": True})
        else:
            return success_response({"checkin": None, "exists": False})
    except Exception as e:
        logger.error(f"Get today checkin error: {e}")
        return error_response("server_error", "Failed to retrieve checkin", status_code=500)


@checkin_bp.route("/history", methods=["GET"])
@jwt_required()
def get_checkin_history() -> tuple:
    """Get checkin history (last 30 days).

    Query params:
        limit (int): max results, default 30, max 100
        offset (int): pagination offset, default 0

    Returns:
        200: List of checkins with pagination metadata
        500: Server error
    """
    try:
        user_id = get_jwt_identity()

        # Parse and validate query parameters
        limit = request.args.get("limit", 30, type=int)
        limit = max(1, min(limit, 100))  # Clamp between 1 and 100
        offset = max(0, request.args.get("offset", 0, type=int))

        thirty_days_ago = date.today() - timedelta(days=30)
        query = Checkin.query.filter(
            Checkin.user_id == user_id,
            Checkin.checkin_date >= thirty_days_ago
        ).order_by(Checkin.checkin_date.desc())

        total = query.count()
        checkins = query.offset(offset).limit(limit).all()

        return success_response({
            "checkins": [c.to_dict() for c in checkins],
            "total": total,
            "limit": limit,
            "offset": offset,
        })
    except Exception as e:
        logger.error(f"Get checkin history error: {e}")
        return error_response("server_error", "Failed to retrieve history", status_code=500)
