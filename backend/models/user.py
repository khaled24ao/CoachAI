"""User model definition.

Represents a user in the system with authentication details and preferences.
"""

from datetime import datetime
from typing import Optional

from backend.infra.database import db


class User(db.Model):
    """User model for authentication and profile data."""

    __tablename__ = "users"

    id: int = db.Column(db.Integer, primary_key=True)
    username: str = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email: str = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash: str = db.Column(db.String(256), nullable=False)
    timezone: str = db.Column(db.String(50), default="UTC")
    created_at: datetime = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    goals = db.relationship("Goal", backref="user", lazy=True, cascade="all, delete-orphan")
    checkins = db.relationship("Checkin", backref="user", lazy=True, cascade="all, delete-orphan")
    insights = db.relationship("Insight", backref="user", lazy=True, cascade="all, delete-orphan")
    user_facts = db.relationship("UserFact", backref="user", lazy=True, cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation of User."""
        return f"<User {self.username}>"

    def to_dict(self) -> dict:
        """Convert user to dictionary for API responses."""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "timezone": self.timezone,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
