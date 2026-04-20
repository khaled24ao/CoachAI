"""Goals routes.

Handles goal CRUD operations. All routes require JWT authentication.
Routes under /api/v1/goals prefix.
"""

import logging
from datetime import datetime
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.models.goal import Goal
from backend.infra.database import db
from backend.utils.validators import validate_required, validate_range
from backend.utils.responses import success_response, error_response

logger = logging.getLogger(__name__)

goals_bp = Blueprint("goals", __name__)


@goals_bp.route("", methods=["POST"])
@jwt_required()
def create_goal() -> tuple:
    """Create a new goal.

    Request body:
        title (str): required, max 200 chars
        description (str): optional
        category (str): required
        target_date (str): optional, ISO date format (YYYY-MM-DD)
        status (str): optional, default "active"

    Returns:
        201: Created goal with ID
        400: Validation error
        409: Username or email already exists
        500: Server error
    """
    try:
        if request.content_length and request.content_length > 2000:
            return error_response("request_too_large", "Request body exceeds 2000 character limit", status_code=413)

        user_id = get_jwt_identity()
        data = request.get_json()

        errors = validate_required(data, ["title", "category"])
        if errors:
            return error_response("validation_error", errors, status_code=400)

        title = str(data["title"]).strip()
        if len(title) > 200:
            return error_response("validation_error", "Title cannot exceed 200 characters", status_code=400)

        category = str(data["category"]).strip()

        goal = Goal(
            user_id=user_id,
            title=title,
            description=str(data.get("description", "")).strip(),
            category=category,
            status=str(data.get("status", "active")).strip().lower(),
            created_at=datetime.utcnow(),
        )

        # Parse target_date if provided
        if "target_date" in data and data["target_date"]:
            try:
                goal.target_date = datetime.fromisoformat(str(data["target_date"]))
            except ValueError:
                return error_response("invalid_date", "Invalid date format, use YYYY-MM-DD", status_code=400)

        db.session.add(goal)
        db.session.commit()

        logger.info(f"Goal created: ID {goal.id} for user {user_id}")
        return success_response({"goal": goal.to_dict()}, status_code=201)

    except Exception as e:
        logger.error(f"Create goal error: {e}", exc_info=True)
        db.session.rollback()
        return error_response("server_error", "Failed to create goal", status_code=500)


@goals_bp.route("", methods=["GET"])
@jwt_required()
def list_goals() -> tuple:
    """List all goals for current user.

    Query params:
        status (str, optional): Filter by status (e.g., active, completed)

    Returns:
        200: List of goals
        500: Server error
    """
    try:
        user_id = get_jwt_identity()
        status_filter = request.args.get("status")

        query = Goal.query.filter_by(user_id=user_id)
        if status_filter:
            query = query.filter_by(status=str(status_filter).lower())

        goals = query.order_by(Goal.created_at.desc()).all()
        return success_response({"goals": [g.to_dict() for g in goals]})
    except Exception as e:
        logger.error(f"List goals error: {e}")
        return error_response("server_error", "Failed to retrieve goals", status_code=500)


@goals_bp.route("/<int:goal_id>", methods=["PATCH"])
@jwt_required()
def update_goal(goal_id: int) -> tuple:
    """Update a goal's status (PATCH).

    Path params:
        goal_id (int): Goal ID

    Request body:
        status (str): New status (e.g., active, completed, paused)

    Returns:
        200: Updated goal
        404: Goal not found
        500: Server error
    """
    try:
        user_id = get_jwt_identity()
        goal = Goal.query.filter_by(id=goal_id, user_id=user_id).first()

        if not goal:
            return error_response("not_found", "Goal not found", status_code=404)

        data = request.get_json()

        if "status" in data:
            new_status = str(data["status"]).strip().lower()
            allowed_statuses = ["active", "completed", "paused", "cancelled"]
            if new_status not in allowed_statuses:
                return error_response("validation_error", f"Status must be one of {allowed_statuses}", status_code=400)
            goal.status = new_status

        db.session.commit()
        logger.info(f"Goal updated: ID {goal_id} status set to {goal.status}")
        return success_response({"goal": goal.to_dict()})
    except Exception as e:
        logger.error(f"Update goal error: {e}", exc_info=True)
        db.session.rollback()
        return error_response("server_error", "Failed to update goal", status_code=500)


@goals_bp.route("/<int:goal_id>", methods=["DELETE"])
@jwt_required()
def delete_goal(goal_id: int) -> tuple:
    """Delete a goal.

    Path params:
        goal_id (int): Goal ID

    Returns:
        200: Success message
        404: Goal not found
        500: Server error
    """
    try:
        user_id = get_jwt_identity()
        goal = Goal.query.filter_by(id=goal_id, user_id=user_id).first()

        if not goal:
            return error_response("not_found", "Goal not found", status_code=404)

        db.session.delete(goal)
        db.session.commit()

        logger.info(f"Goal deleted: ID {goal_id} by user {user_id}")
        return success_response({"message": "Goal deleted successfully"})
    except Exception as e:
        logger.error(f"Delete goal error: {e}", exc_info=True)
        db.session.rollback()
        return error_response("server_error", "Failed to delete goal", status_code=500)
