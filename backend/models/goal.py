"""Goal model definition.

Represents a user's goal with tracking status and metadata.
"""

from datetime import datetime
from typing import Optional

from backend.infra.database import db


class Goal(db.Model):
    """Goal model for user goals and objectives."""

    __tablename__ = "goals"

    id: int = db.Column(db.Integer, primary_key=True)
    user_id: int = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: str = db.Column(db.String(200), nullable=False)
    description: str = db.Column(db.Text, nullable=True)
    category: str = db.Column(db.String(50), nullable=False, index=True)
    target_date: datetime = db.Column(db.DateTime, nullable=True)
    status: str = db.Column(db.String(20), default="active", nullable=False, index=True)
    created_at: datetime = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        """String representation of Goal."""
        return f"<Goal {self.title[:30]}>"

    def to_dict(self) -> dict:
        """Convert goal to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
