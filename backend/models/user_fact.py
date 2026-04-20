"""User fact model definition.

Persistent memory storage for user-specific facts and patterns.
"""

from datetime import datetime
from typing import Optional

from backend.infra.database import db


class UserFact(db.Model):
    """UserFact model for persistent user memory."""

    __tablename__ = "user_facts"

    id: int = db.Column(db.Integer, primary_key=True)
    user_id: int = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    key: str = db.Column(db.String(100), nullable=False, index=True)
    value: str = db.Column(db.Text, nullable=False)
    updated_at: datetime = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Unique constraint on user_id + key
    __table_args__ = (
        db.UniqueConstraint('user_id', 'key', name='unique_user_fact'),
    )

    def __repr__(self) -> str:
        """String representation of UserFact."""
        return f"<UserFact user={self.user_id} key={self.key}>"

    def to_dict(self) -> dict:
        """Convert user fact to dictionary for API responses."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "key": self.key,
            "value": self.value,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
