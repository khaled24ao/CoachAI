"""Daily checkin model definition.

Represents a user's daily checkin with mood, energy, and reflections.
"""

from datetime import datetime, date
from typing import Optional

from backend.infra.database import db


class Checkin(db.Model):
    """Checkin model for daily user checkins."""

    __tablename__ = "checkins"

    id: int = db.Column(db.Integer, primary_key=True)
    user_id: int = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    checkin_date: date = db.Column(db.Date, nullable=False, index=True)
    mood: int = db.Column(db.Integer, nullable=False)
    energy: int = db.Column(db.Integer, nullable=False)
    wins: str = db.Column(db.Text, nullable=True)
    challenges: str = db.Column(db.Text, nullable=True)
    tomorrow_plan: str = db.Column(db.Text, nullable=True)
    created_at: datetime = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Unique constraint on user_id + checkin_date
    __table_args__ = (
        db.UniqueConstraint('user_id', 'checkin_date', name='unique_user_checkin'),
    )

    def __repr__(self) -> str:
        """String representation of Checkin."""
        return f"<Checkin user={self.user_id} date={self.checkin_date}>"

    def to_dict(self) -> dict:
        """Convert checkin to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "date": self.checkin_date.isoformat(),
            "mood": self.mood,
            "energy": self.energy,
            "wins": self.wins,
            "challenges": self.challenges,
            "tomorrow_plan": self.tomorrow_plan,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
