"""AI insight model definition.

Represents AI-generated insights about a user's patterns and progress.
"""

from datetime import datetime
from typing import Optional

from backend.infra.database import db


class Insight(db.Model):
    """Insight model for AI-generated insights."""

    __tablename__ = "insights"

    id: int = db.Column(db.Integer, primary_key=True)
    user_id: int = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    insight_type: str = db.Column(db.String(50), nullable=False, index=True)
    content: str = db.Column(db.Text, nullable=False)
    created_at: datetime = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    is_read: bool = db.Column(db.Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        """String representation of Insight."""
        return f"<Insight type={self.insight_type} user={self.user_id}>"

    def to_dict(self) -> dict:
        """Convert insight to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "insight_type": self.insight_type,
            "content": self.content,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "is_read": self.is_read,
        }
