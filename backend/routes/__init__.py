"""Routes package initialization."""

from backend.routes.auth import auth_bp
from backend.routes.coach import coach_bp
from backend.routes.goals import goals_bp
from backend.routes.checkin import checkin_bp
from backend.routes.insights import insights_bp

__all__ = ["auth_bp", "coach_bp", "goals_bp", "checkin_bp", "insights_bp"]
