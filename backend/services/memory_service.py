"""Memory service for user-specific pattern storage.

Manages persistent user facts and pattern learning.
"""

import logging
from datetime import datetime, date, timedelta
from typing import Optional, Dict, List, Any

from backend.models.user_fact import UserFact
from backend.models.checkin import Checkin
from backend.models.goal import Goal
from backend.models.insight import Insight
from backend.infra.database import db

logger = logging.getLogger(__name__)


class MemoryService:
    """Service for managing user memory and patterns."""

    def save_fact(self, user_id: int, key: str, value: str) -> None:
        """Save or update a fact for a user.

        Args:
            user_id: User ID
            key: Fact key
            value: Fact value
        """
        try:
            fact = UserFact.query.filter_by(user_id=user_id, key=key).first()
            if fact:
                fact.value = value
            else:
                fact = UserFact(user_id=user_id, key=key, value=value)
                db.session.add(fact)

            db.session.commit()
            logger.debug(f"Saved fact for user {user_id}: {key}")
        except Exception as e:
            logger.error(f"Error saving fact: {e}")
            db.session.rollback()

    def get_fact(self, user_id: int, key: str) -> Optional[str]:
        """Retrieve a specific fact for a user.

        Args:
            user_id: User ID
            key: Fact key

        Returns:
            Fact value or None
        """
        try:
            fact = UserFact.query.filter_by(user_id=user_id, key=key).first()
            return fact.value if fact else None
        except Exception as e:
            logger.error(f"Error retrieving fact: {e}")
            return None

    def get_all_facts(self, user_id: int) -> Dict[str, str]:
        """Retrieve all facts for a user.

        Args:
            user_id: User ID

        Returns:
            Dictionary of key-value pairs
        """
        try:
            facts = UserFact.query.filter_by(user_id=user_id).all()
            return {fact.key: fact.value for fact in facts}
        except Exception as e:
            logger.error(f"Error retrieving all facts: {e}")
            return {}

    def save_checkin(self, user_id: int, data: Dict[str, Any]) -> int:
        """Save a daily checkin.

        Args:
            user_id: User ID
            data: Checkin data with mood, energy, wins, challenges, tomorrow_plan

        Returns:
            Checkin ID
        """
        try:
            checkin_date = date.today()
            if "date" in data:
                try:
                    checkin_date = date.fromisoformat(data["date"])
                except (ValueError, TypeError):
                    pass

            mood = int(data.get("mood", 3))
            energy = int(data.get("energy", 3))

            # Check for existing checkin today
            existing = Checkin.query.filter_by(user_id=user_id, checkin_date=checkin_date).first()
            if existing:
                # Update existing
                existing.mood = mood
                existing.energy = energy
                existing.wins = data.get("wins", "")
                existing.challenges = data.get("challenges", "")
                existing.tomorrow_plan = data.get("tomorrow_plan", "")
                db.session.commit()
                logger.info(f"Checkin updated for user {user_id} on {checkin_date}")
                return existing.id

            checkin = Checkin(
                user_id=user_id,
                checkin_date=checkin_date,
                mood=mood,
                energy=energy,
                wins=data.get("wins", ""),
                challenges=data.get("challenges", ""),
                tomorrow_plan=data.get("tomorrow_plan", ""),
            )
            db.session.add(checkin)
            db.session.commit()

            logger.info(f"Checkin saved for user {user_id} on {checkin_date}")
            return checkin.id
        except Exception as e:
            logger.error(f"Error saving checkin: {e}")
            db.session.rollback()
            raise

    def get_recent_checkins(self, user_id: int, days: int = 7) -> List[Dict[str, Any]]:
        """Get recent checkins for a user.

        Args:
            user_id: User ID
            days: Number of days to look back

        Returns:
            List of checkin dictionaries
        """
        try:
            start_date = date.today() - timedelta(days=days)
            checkins = Checkin.query.filter(
                Checkin.user_id == user_id,
                Checkin.checkin_date >= start_date
            ).order_by(Checkin.checkin_date.desc()).all()

            return [c.to_dict() for c in checkins]
        except Exception as e:
            logger.error(f"Error retrieving recent checkins: {e}")
            return []

    def save_goal(self, user_id: int, data: Dict[str, Any]) -> int:
        """Save a goal for a user.

        Args:
            user_id: User ID
            data: Goal data with title, description, category, target_date

        Returns:
            Goal ID
        """
        try:
            goal = Goal(
                user_id=user_id,
                title=data["title"],
                description=data.get("description", ""),
                category=data.get("category", "personal"),
                status=data.get("status", "active"),
                created_at=datetime.utcnow(),
            )

            if "target_date" in data:
                try:
                    goal.target_date = datetime.fromisoformat(data["target_date"])
                except (ValueError, TypeError):
                    pass

            db.session.add(goal)
            db.session.commit()

            logger.info(f"Goal saved for user {user_id}: {goal.id}")
            return goal.id
        except Exception as e:
            logger.error(f"Error saving goal: {e}")
            db.session.rollback()
            raise

    def get_active_goals(self, user_id: int) -> List[Dict[str, Any]]:
        """Get active goals for a user.

        Args:
            user_id: User ID

        Returns:
            List of goal dictionaries
        """
        try:
            goals = Goal.query.filter_by(user_id=user_id, status="active").order_by(Goal.created_at.desc()).all()
            return [g.to_dict() for g in goals]
        except Exception as e:
            logger.error(f"Error retrieving active goals: {e}")
            return []

    def update_goal_status(self, goal_id: int, status: str) -> None:
        """Update a goal's status.

        Args:
            goal_id: Goal ID
            status: New status
        """
        try:
            goal = Goal.query.get(goal_id)
            if goal:
                goal.status = status
                db.session.commit()
                logger.info(f"Goal {goal_id} status updated to {status}")
            else:
                logger.warning(f"Goal {goal_id} not found")
        except Exception as e:
            logger.error(f"Error updating goal status: {e}")
            db.session.rollback()

    def save_insight(self, user_id: int, insight_type: str, content: str) -> None:
        """Save an insight for a user.

        Args:
            user_id: User ID
            insight_type: Type of insight
            content: Insight content
        """
        try:
            insight = Insight(
                user_id=user_id,
                insight_type=insight_type,
                content=content,
                is_read=False,
            )
            db.session.add(insight)
            db.session.commit()
            logger.info(f"Insight saved for user {user_id}")
        except Exception as e:
            logger.error(f"Error saving insight: {e}")
            db.session.rollback()

    def get_unread_insights(self, user_id: int) -> List[Dict[str, Any]]:
        """Get unread insights for a user.

        Args:
            user_id: User ID

        Returns:
            List of insight dictionaries
        """
        try:
            insights = Insight.query.filter_by(user_id=user_id, is_read=False).order_by(Insight.created_at.desc()).all()
            return [i.to_dict() for i in insights]
        except Exception as e:
            logger.error(f"Error retrieving unread insights: {e}")
            return []

    def mark_insight_read(self, insight_id: int) -> None:
        """Mark an insight as read.

        Args:
            insight_id: Insight ID
        """
        try:
            insight = Insight.query.get(insight_id)
            if insight:
                insight.is_read = True
                db.session.commit()
                logger.debug(f"Insight {insight_id} marked as read")
        except Exception as e:
            logger.error(f"Error marking insight read: {e}")
            db.session.rollback()

    def get_user_summary(self, user_id: int) -> Dict[str, Any]:
        """Get a summary of the user's activity.

        Args:
            user_id: User ID

        Returns:
            Dictionary with facts, active_goals, recent_checkins, streak
        """
        try:
            # Get facts
            facts = self.get_all_facts(user_id)

            # Get active goals
            active_goals = self.get_active_goals(user_id)

            # Get recent checkins (last 7 days)
            recent_checkins = self.get_recent_checkins(user_id, days=7)

            # Calculate streak
            streak = self._calculate_streak(user_id)

            return {
                "facts": facts,
                "active_goals": active_goals,
                "recent_checkins": recent_checkins,
                "streak": streak,
            }
        except Exception as e:
            logger.error(f"Error getting user summary: {e}")
            return {
                "facts": {},
                "active_goals": [],
                "recent_checkins": [],
                "streak": 0,
            }

    def _calculate_streak(self, user_id: int) -> int:
        """Calculate current check-in streak.

        Args:
            user_id: User ID

        Returns:
            Number of consecutive days with checkins
        """
        streak = 0
        current_date = date.today()

        try:
            while True:
                checkin = Checkin.query.filter_by(
                    user_id=user_id, checkin_date=current_date
                ).first()
                if not checkin:
                    break
                streak += 1
                current_date -= timedelta(days=1)
        except Exception as e:
            logger.error(f"Error calculating streak: {e}")

        return streak


# Global service instance
memory_service = MemoryService()
