"""Core coaching logic service.

Provides coaching-specific business logic including conversation management,
pattern recognition, and personalized guidance.
"""

import logging
import json
import re
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any

from backend.services.ai_service import get_ai_service
from backend.services.memory_service import memory_service
from backend.services.analytics_service import analytics_service
from backend.models.goal import Goal
from backend.models.insight import Insight
from backend.models.checkin import Checkin
from backend.infra.database import db

logger = logging.getLogger(__name__)


class CoachService:
    """Service for core coaching functionality."""

    def build_system_prompt(self, user_id: int) -> str:
        """Build personalized system prompt from user facts, goals, and patterns.

        Args:
            user_id: User ID

        Returns:
            Formatted system prompt string
        """
        try:
            # Get user context
            facts = memory_service.get_all_facts(user_id)
            goals = memory_service.get_active_goals(user_id)
            patterns = analytics_service.detect_patterns(user_id)

            # Format facts
            facts_text = "\n".join([f"- {k}: {v}" for k, v in facts.items()]) if facts else "No stored facts yet"

            # Format goals
            goals_text = "\n".join([f"- {g['title']} ({g['category']}): {g['status']}" for g in goals]) if goals else "No active goals"

            # Format patterns
            patterns_text = "\n".join([f"- {p}" for p in patterns]) if patterns else "No clear patterns detected yet"

            system_prompt = f"""You are CoachAI, a personal AI coaching assistant dedicated to helping this user achieve their goals and build better habits.

ABOUT THE USER:
What I know about them:
{facts_text}

Their current goals:
{goals_text}

Observed patterns:
{patterns_text}

COACHING PRINCIPLES:
- Be empathetic, supportive, and non-judgmental
- Ask reflective questions to promote self-discovery
- Connect conversations to their specific goals and patterns
- Provide actionable, concrete suggestions
- Celebrate small wins and progress
- Gently address inconsistencies or challenges
- Keep context from previous conversations
- Be concise but thorough

Your responses should feel personal and tailored to this individual's journey."""
            return system_prompt
        except Exception as e:
            logger.error(f"Error building system prompt: {e}")
            return "You are CoachAI, a supportive personal coaching assistant."

    def generate_daily_coaching(self, user_id: int) -> str:
        """Generate a daily coaching message.

        Args:
            user_id: User ID

        Returns:
            AI-generated coaching message
        """
        try:
            system_prompt = self.build_system_prompt(user_id)

            # Get today's context
            today_checkin = memory_service.get_recent_checkins(user_id, days=1)
            streak = analytics_service.calculate_streak(user_id)
            goals = memory_service.get_active_goals(user_id)

            context_summary = f"Current streak: {streak} days. "
            if today_checkin:
                c = today_checkin[0]
                context_summary += f"Today's mood: {c['mood']}/5, energy: {c['energy']}/5. "
            if goals:
                context_summary += f"Active goals: {len(goals)}."

            prompt = f"""Based on the user's current context, generate an inspiring and practical daily coaching message.

Context: {context_summary}

Focus on:
- Acknowledging their current state
- Encouraging consistency if they have a streak
- Gentle nudges if they've missed checkins
- Connection to their goals
- One actionable suggestion for today

Keep it concise (3-4 sentences) and motivating."""

            response = get_ai_service().generate_completion(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.8,
                max_tokens=300,
            )
            return response
        except Exception as e:
            logger.error(f"Error generating daily coaching: {e}")
            return "Ready for another great day! What's your focus today?"

    def analyze_checkin(self, user_id: int, checkin_data: Dict[str, Any]) -> str:
        """Analyze today's checkin and provide AI feedback.

        Args:
            user_id: User ID
            checkin_data: Checkin data dictionary

        Returns:
            AI analysis and feedback string
        """
        try:
            system_prompt = self.build_system_prompt(user_id)

            mood = checkin_data.get("mood", 3)
            energy = checkin_data.get("energy", 3)
            wins = checkin_data.get("wins", "")
            challenges = checkin_data.get("challenges", "")
            tomorrow_plan = checkin_data.get("tomorrow_plan", "")

            prompt = f"""Analyze this daily check-in and provide thoughtful feedback:

Mood: {mood}/5
Energy: {energy}/5
Wins: {wins if wins else 'None noted'}
Challenges: {challenges if challenges else 'None noted'}
Plan for tomorrow: {tomorrow_plan if tomorrow_plan else 'Not specified'}

Provide:
1. Acknowledgment of their current state
2. Reflection on any patterns you notice
3. Encouragement or gentle guidance
4. A follow-up question to promote self-reflection

Keep it supportive and concise (4-5 sentences)."""

            response = get_ai_service().generate_completion(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.7,
                max_tokens=400,
            )
            return response
        except Exception as e:
            logger.error(f"Error analyzing checkin: {e}")
            return "Thanks for checking in. Remember to be kind to yourself today."

    def generate_weekly_review(self, user_id: int) -> str:
        """Generate a deep weekly analysis with actionable advice.

        Args:
            user_id: User ID

        Returns:
            Comprehensive weekly review and recommendations
        """
        try:
            system_prompt = self.build_system_prompt(user_id)

            # Gather weekly data
            week_ago = date.today() - timedelta(days=7)
            checkins = Checkin.query.filter(
                Checkin.user_id == user_id,
                Checkin.checkin_date >= week_ago
            ).order_by(Checkin.checkin_date).all()

            goals = Goal.query.filter_by(user_id=user_id, status="active").all()
            insights = Insight.query.filter_by(user_id=user_id).order_by(Insight.created_at.desc()).limit(5).all()

            # Build summary
            checkin_summary = f"Check-ins this week: {len(checkins)}"
            if checkins:
                avg_mood = sum(c.mood for c in checkins) / len(checkins)
                avg_energy = sum(c.energy for c in checkins) / len(checkins)
                checkin_summary += f"\nAverage mood: {avg_mood:.1f}/5, energy: {avg_energy:.1f}/5"

                # Identify best/worst days
                if checkins:
                    best = max(checkins, key=lambda c: c.mood + c.energy)
                    worst = min(checkins, key=lambda c: c.mood + c.energy)
                    checkin_summary += f"\nBest day: {best.checkin_date.strftime('%A')}, Worst day: {worst.checkin_date.strftime('%A')}"

            goals_summary = f"Active goals: {len(goals)}"
            for g in goals[:3]:
                goals_summary += f"\n- {g.title}"

            insights_summary = f"Recent insights: {len(insights)}"
            for i in insights[:3]:
                insights_summary += f"\n- {i.content[:80]}..."

            prompt = f"""Generate a comprehensive weekly review for this user:

WEEKLY DATA:
{checkin_summary}

{goals_summary}

{insights_summary}

Provide:
1. **Celebration** - What went well this week?
2. **Observation** - What patterns do you notice?
3. **Adjustment** - One small change to try next week
4. **Focus** - What should be the priority?

Be specific, encouraging, and actionable. Keep it under 200 words."""

            response = get_ai_service().generate_completion(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=0.8,
                max_tokens=600,
            )
            return response
        except Exception as e:
            logger.error(f"Error generating weekly review: {e}")
            return "Unable to generate weekly review at this time. Keep checking in for progress!"

    def extract_facts_from_message(self, user_id: int, message: str) -> None:
        """Use AI to extract and save user facts from conversation.

        Args:
            user_id: User ID
            message: User message to extract facts from
        """
        try:
            # Use AI to identify factual statements
            prompt = """Extract factual information about the user from this message.
Look for:
- Habits (wake up time, exercise routine, work schedule)
- Preferences (food, activities, environments)
- Personal details (job, family, location)
- Goals and aspirations
- Challenges or constraints

Return only the facts as a JSON object with "facts" key containing an array of objects:
[{"key": "fact_category", "value": "specific fact"}, ...]

If no clear facts, return empty array.

Examples:
Message: "I wake up at 6am every day"
[{"key": "wake_up_time", "value": "6am daily"}]

Message: "I work as a software engineer in Boston"
[{"key": "occupation", "value": "software engineer"}, {"key": "location", "value": "Boston"}]

Message: "I try to meditate but struggle with consistency"
[{"key": "meditation_habit", "value": "inconsistent"}, {"key": "interest", "value": "meditation"}]

Now process this message:
""" + message

            response = get_ai_service().generate_completion(
                prompt=prompt,
                system_prompt="You are a fact extraction engine. Return only valid JSON.",
                temperature=0.3,
                max_tokens=300,
            )

            # Parse response
            import json
            try:
                data = json.loads(response)
                facts = data.get("facts", [])
            except json.JSONDecodeError:
                # Fallback: try to find JSON array in response
                import re
                match = re.search(r'\[.*\]', response, re.DOTALL)
                if match:
                    facts = json.loads(match.group())
                else:
                    facts = []

            # Save extracted facts
            for fact in facts:
                key = fact.get("key", "").strip().lower()
                value = fact.get("value", "").strip()
                if key and value:
                    memory_service.save_fact(user_id, key, value)
                    logger.info(f"Extracted fact for user {user_id}: {key} = {value}")

        except Exception as e:
            logger.error(f"Error extracting facts: {e}")

    def get_user_context(self, user_id: int) -> Dict[str, Any]:
        """Build comprehensive context for a user.

        Args:
            user_id: User ID

        Returns:
            Dictionary with user goals, recent checkins, and facts
        """
        try:
            goals = memory_service.get_active_goals(user_id)
            checkins = memory_service.get_recent_checkins(user_id, days=7)
            facts = memory_service.get_all_facts(user_id)

            return {
                "goals": goals,
                "recent_checkins": checkins,
                "user_facts": facts,
            }
        except Exception as e:
            logger.error(f"Error building user context: {e}")
            return {"goals": [], "recent_checkins": [], "user_facts": {}}


# Global service instance
coach_service = CoachService()
