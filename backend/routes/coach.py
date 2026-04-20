"""Coaching routes.

Provides AI-powered coaching endpoints. All routes require JWT authentication.
Routes under /api/v1/coach prefix.
"""

import logging
from datetime import datetime, date, timezone
from flask import Blueprint, request, Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt_identity
from typing import Any, Union

from backend.services.ai_service import get_ai_service
from backend.services.coach_service import coach_service
from backend.services.memory_service import memory_service
from backend.utils.responses import success_response, error_response

logger = logging.getLogger(__name__)

coach_bp = Blueprint("coach", __name__)


@coach_bp.route("/chat/stream", methods=["POST"])
@jwt_required()
def chat_stream() -> Union[Response, tuple]:
    """Stream chat with AI coach.

    Request body:
        message (str): required, user message (max 2000 chars)

    Behavior:
        - Extracts facts from message using coach_service.extract_facts_from_message()
        - Builds personalized system prompt from user context
        - Streams AI response as Server-Sent Events (SSE)

    Returns:
        200: SSE stream (text/event-stream)
        400: Validation error
        503: AI service unavailable
        500: Server error
    """
    try:
        if request.content_length and request.content_length > 2000:
            return error_response("request_too_large", "Message exceeds 2000 character limit", status_code=413)

        user_id = get_jwt_identity()
        data = request.get_json()

        if not data or "message" not in data:
            return error_response("missing_message", "Message is required", status_code=400)

        user_message = str(data["message"]).strip()
        if not user_message:
            return error_response("empty_message", "Message cannot be empty", status_code=400)

        if len(user_message) > 2000:
            return error_response("validation_error", "Message exceeds 2000 character limit", status_code=400)

        # Extract facts from user message before responding
        try:
            coach_service.extract_facts_from_message(user_id, user_message)
        except Exception as e:
            logger.warning(f"Fact extraction failed: {e}")

        # Build personalized system prompt
        system_prompt = coach_service.build_system_prompt(user_id)

        def generate() -> Any:
            """Generate SSE stream from AI."""
            try:
                for chunk in get_ai_service().generate_completion_stream(
                    prompt=user_message,
                    system_prompt=system_prompt,
                    temperature=0.8,
                    max_tokens=1024,
                ):
                    yield f"data: {chunk}\n\n"
                yield "data: [DONE]\n\n"
                logger.debug(f"Streaming chat completed for user {user_id}")
            except ValueError as e:
                logger.error(f"AI service error in stream: {e}")
                yield f"data: [ERROR] AI service unavailable\n\n"
            except Exception as e:
                logger.error(f"Streaming error: {e}")
                yield f"data: [ERROR] {str(e)}\n\n"

        return Response(stream_with_context(generate()), mimetype="text/event-stream")

    except Exception as e:
        logger.error(f"Chat stream error: {e}", exc_info=True)
        return error_response("server_error", "Failed to start chat stream", status_code=500)


@coach_bp.route("/daily", methods=["GET"])
@jwt_required()
def get_daily_coaching() -> tuple:
    """Get daily coaching message.

    Returns:
        200: Daily coaching message as text
        503: AI service unavailable
        500: Server error
    """
    try:
        user_id = get_jwt_identity()

        message = coach_service.generate_daily_coaching(user_id)

        return success_response({
            "message": message,
            "type": "daily_coaching",
            "timestamp": date.today().isoformat(),
        })
    except ValueError as e:
        return error_response("ai_error", str(e), status_code=503)
    except Exception as e:
        logger.error(f"Daily coaching error: {e}")
        return error_response("server_error", "Failed to generate daily coaching", status_code=500)


@coach_bp.route("/weekly", methods=["GET"])
@jwt_required()
def get_weekly_review() -> tuple:
    """Get comprehensive weekly review.

    Returns:
        200: Weekly review with analysis and recommendations
        500: Server error
    """
    try:
        user_id = get_jwt_identity()

        review = coach_service.generate_weekly_review(user_id)

        return success_response({
            "review": review,
            "type": "weekly_review",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception as e:
        logger.error(f"Weekly review error: {e}")
        return error_response("server_error", "Failed to generate weekly review", status_code=500)
