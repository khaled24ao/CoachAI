"""Insights routes.

Handles AI-generated insights. All routes require JWT authentication.
Routes under /api/v1/insights prefix.
"""

import logging
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.models.insight import Insight
from backend.infra.database import db
from backend.utils.responses import success_response, error_response

logger = logging.getLogger(__name__)

insights_bp = Blueprint("insights", __name__)


@insights_bp.route("", methods=["GET"])
@jwt_required()
def get_insights() -> tuple:
    """Get unread insights for current user.

    Returns:
        200: List of unread insights with count
        500: Server error
    """
    try:
        user_id = get_jwt_identity()

        insights = Insight.query.filter_by(user_id=user_id, is_read=False).order_by(
            Insight.created_at.desc()
        ).all()

        unread_count = len(insights)

        return success_response({
            "insights": [i.to_dict() for i in insights],
            "unread_count": unread_count,
        })
    except Exception as e:
        logger.error(f"Get insights error: {e}")
        return error_response("server_error", "Failed to retrieve insights", status_code=500)


@insights_bp.route("/<int:insight_id>/read", methods=["POST"])
@jwt_required()
def mark_insight_read(insight_id: int) -> tuple:
    """Mark an insight as read.

    Path params:
        insight_id (int): Insight ID

    Returns:
        200: Success confirmation
        404: Insight not found
        500: Server error
    """
    try:
        user_id = get_jwt_identity()
        insight = Insight.query.filter_by(id=insight_id, user_id=user_id).first()

        if not insight:
            return error_response("not_found", "Insight not found", status_code=404)

        insight.is_read = True
        db.session.commit()

        logger.info(f"Insight marked read: ID {insight_id} by user {user_id}")
        return success_response({"message": "Insight marked as read"})
    except Exception as e:
        logger.error(f"Mark insight read error: {e}", exc_info=True)
        db.session.rollback()
        return error_response("server_error", "Failed to mark insight as read", status_code=500)
