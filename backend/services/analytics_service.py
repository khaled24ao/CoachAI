"""Analytics service for progress tracking and metrics.

Provides statistical analysis of user progress, trends, and patterns.
"""

import logging
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional

from backend.models.checkin import Checkin
from backend.models.goal import Goal
from backend.models.insight import Insight
from backend.infra.database import db

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Service for analytics and progress tracking."""

    def calculate_streak(self, user_id: int) -> int:
        """Calculate current check-in streak (consecutive days).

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

    def get_mood_trend(self, user_id: int, days: int = 14) -> List[Dict[str, Any]]:
        """Get mood and energy trend over time.

        Args:
            user_id: User ID
            days: Number of days to look back (default 14)

        Returns:
            List of {date, mood, energy} dictionaries
        """
        try:
            start_date = date.today() - timedelta(days=days)
            checkins = Checkin.query.filter(
                Checkin.user_id == user_id,
                Checkin.checkin_date >= start_date
            ).order_by(Checkin.checkin_date).all()

            return [
                {
                    "date": c.checkin_date.isoformat(),
                    "mood": c.mood,
                    "energy": c.energy,
                }
                for c in checkins
            ]
        except Exception as e:
            logger.error(f"Error getting mood trend: {e}")
            return []

    def get_goal_progress(self, user_id: int) -> Dict[str, Any]:
        """Get goal progress summary.

        Args:
            user_id: User ID

        Returns:
            Dictionary with {total, completed, in_progress, overdue}
        """
        try:
            total = Goal.query.filter_by(user_id=user_id).count()
            completed = Goal.query.filter_by(user_id=user_id, status="completed").count()
            in_progress = Goal.query.filter_by(user_id=user_id, status="active").count()

            # Count overdue goals (target_date in the past and not completed)
            overdue = Goal.query.filter(
                Goal.user_id == user_id,
                Goal.status == "active",
                Goal.target_date < date.today()
            ).count() if total > 0 else 0

            return {
                "total": total,
                "completed": completed,
                "in_progress": in_progress,
                "overdue": overdue,
            }
        except Exception as e:
            logger.error(f"Error getting goal progress: {e}")
            return {"total": 0, "completed": 0, "in_progress": 0, "overdue": 0}

    def get_weekly_summary(self, user_id: int) -> Dict[str, Any]:
        """Generate weekly summary.

        Args:
            user_id: User ID

        Returns:
            Dictionary with {avg_mood, avg_energy, wins_count, challenges_count}
        """
        try:
            week_ago = date.today() - timedelta(days=7)
            checkins = Checkin.query.filter(
                Checkin.user_id == user_id,
                Checkin.checkin_date >= week_ago
            ).all()

            if not checkins:
                return {
                    "avg_mood": 0.0,
                    "avg_energy": 0.0,
                    "wins_count": 0,
                    "challenges_count": 0,
                }

            avg_mood = round(sum(c.mood for c in checkins) / len(checkins), 1)
            avg_energy = round(sum(c.energy for c in checkins) / len(checkins), 1)

            wins_count = sum(1 for c in checkins if c.wins and len(c.wins.strip()) > 0)
            challenges_count = sum(1 for c in checkins if c.challenges and len(c.challenges.strip()) > 0)

            return {
                "avg_mood": avg_mood,
                "avg_energy": avg_energy,
                "wins_count": wins_count,
                "challenges_count": challenges_count,
            }
        except Exception as e:
            logger.error(f"Error generating weekly summary: {e}")
            return {
                "avg_mood": 0.0,
                "avg_energy": 0.0,
                "wins_count": 0,
                "challenges_count": 0,
            }

    def detect_patterns(self, user_id: int) -> List[str]:
        """Detect behavioral patterns from user data.

        Args:
            user_id: User ID

        Returns:
            List of pattern observation strings
        """
        patterns = []

        try:
            checkins = Checkin.query.filter_by(user_id=user_id).order_by(
                Checkin.checkin_date.desc()
            ).limit(30).all()

            if len(checkins) < 5:
                return patterns

            # Weekday vs weekend pattern
            weekday_moods = {"weekday": [], "weekend": []}
            for c in checkins:
                weekday = c.checkin_date.weekday()
                if weekday < 5:  # Mon-Fri
                    weekday_moods["weekday"].append(c.mood)
                else:  # Sat-Sun
                    weekday_moods["weekend"].append(c.mood)

            if weekday_moods["weekday"] and weekday_moods["weekend"]:
                weekday_avg = sum(weekday_moods["weekday"]) / len(weekday_moods["weekday"])
                weekend_avg = sum(weekday_moods["weekend"]) / len(weekday_moods["weekend"])
                diff = abs(weekday_avg - weekend_avg)

                if diff >= 1.0:
                    if weekday_avg > weekend_avg:
                        patterns.append("You check in with higher mood on weekdays than weekends.")
                    else:
                        patterns.append("You check in with higher mood on weekends than weekdays.")

            # Consistency pattern
            total_days = 30
            checkin_days = len(checkins)
            consistency_rate = checkin_days / total_days * 100

            if consistency_rate >= 80:
                patterns.append("You have excellent check-in consistency (over 80% of days).")
            elif consistency_rate <= 40:
                patterns.append("Your check-in consistency could improve. Try to check in daily.")

            # Energy vs mood correlation
            if len(checkins) >= 10:
                avg_mood = sum(c.mood for c in checkins) / len(checkins)
                avg_energy = sum(c.energy for c in checkins) / len(checkins)

                if abs(avg_mood - avg_energy) >= 1.0:
                    if avg_mood > avg_energy:
                        patterns.append("Your mood tends to be higher than your energy levels.")
                    else:
                        patterns.append("Your energy levels tend to be higher than your mood.")

            # Trend analysis (last 7 vs previous 7)
            if len(checkins) >= 14:
                recent = checkins[:7]
                previous = checkins[7:14]

                recent_avg = sum(c.mood for c in recent) / len(recent)
                previous_avg = sum(c.mood for c in previous) / len(previous)

                if recent_avg - previous_avg >= 0.5:
                    patterns.append("Your mood has improved noticeably over the past week.")
                elif previous_avg - recent_avg >= 0.5:
                    patterns.append("Your mood has declined slightly compared to last week.")

            logger.debug(f"Detected {len(patterns)} patterns for user {user_id}")
        except Exception as e:
            logger.error(f"Error detecting patterns: {e}")

        return patterns

    def get_dashboard_metrics(self, user_id: int) -> Dict[str, Any]:
        """Get dashboard metrics for a user.

        Args:
            user_id: User ID

        Returns:
            Dictionary with key metrics
        """
        try:
            streak = self.calculate_streak(user_id)

            week_ago = date.today() - timedelta(days=7)
            week_checkins = Checkin.query.filter(
                Checkin.user_id == user_id,
                Checkin.checkin_date >= week_ago
            ).count()

            active_goals = Goal.query.filter_by(user_id=user_id, status="active").count()

            pending_insights = Insight.query.filter_by(
                user_id=user_id, is_read=False
            ).count()

            recent_checkins = Checkin.query.filter(
                Checkin.user_id == user_id,
                Checkin.checkin_date >= week_ago
            ).all()

            avg_mood = (
                sum(c.mood for c in recent_checkins) / len(recent_checkins)
                if recent_checkins else 0
            )

            return {
                "current_streak": streak,
                "week_checkins": week_checkins,
                "active_goals": active_goals,
                "unread_insights": pending_insights,
                "average_mood_week": round(avg_mood, 1),
                "checkin_today": self._has_checkin_today(user_id),
            }
        except Exception as e:
            logger.error(f"Error getting dashboard metrics: {e}")
            return {}

    def _has_checkin_today(self, user_id: int) -> bool:
        """Check if user has checked in today."""
        try:
            return Checkin.query.filter_by(
                user_id=user_id, checkin_date=date.today()
            ).first() is not None
        except Exception as e:
            logger.error(f"Error checking today's checkin: {e}")
            return False


# Global service instance
analytics_service = AnalyticsService()
