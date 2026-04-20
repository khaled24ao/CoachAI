"""AI service for Groq API integration.

Provides streaming and synchronous AI completions using Groq's API.
Handles rate limiting, timeouts, and error recovery.
"""

import json
import logging
from typing import Optional, Dict, Any

from groq import Groq, AsyncGroq

from config import Config


logger = logging.getLogger(__name__)


class AIService:
    """Service for AI interactions via Groq API."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        """Initialize AI service with Groq client.

        Args:
            api_key: Groq API key (defaults to Config)
            model: Model to use (defaults to Config)
        """
        # Ensure env is loaded (in case this is imported before app.py loads it)
        from dotenv import load_dotenv
        load_dotenv()
        
        self.api_key = api_key or Config.GROQ_API_KEY
        self.model = model or Config.GROQ_MODEL
        self.timeout = Config.GROQ_TIMEOUT
        self.client: Optional[Groq] = None
        self.async_client: Optional[AsyncGroq] = None

        if self.api_key:
            # Create Groq client - httpx is now handled internally
            self.client = Groq(api_key=self.api_key)
            self.async_client = AsyncGroq(api_key=self.api_key)
        else:
            logger.warning("Groq API key not set. AI service will not function.")

    def generate_completion(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """Generate a synchronous completion using Groq.

        Args:
            prompt: User prompt text
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text response

        Raises:
            ValueError: If API key not configured
            RuntimeError: If API call fails
        """
        if not self.client:
            raise ValueError("Groq API key not configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            logger.debug(f"Generating completion with model {self.model}")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content
            logger.debug("Completion generated successfully")
            return content or ""
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            raise RuntimeError(f"AI service error: {e}") from e

    def generate_completion_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> Any:
        """Generate a streaming completion using Groq (synchronous).

        Args:
            prompt: User prompt text
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate

        Yields:
            Text chunks as they are generated

        Raises:
            ValueError: If API key not configured
            RuntimeError: If API call fails
        """
        if not self.client:
            raise ValueError("Groq API key not configured")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            logger.debug(f"Generating streaming completion with model {self.model}")
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
            logger.debug("Streaming completion finished")
        except Exception as e:
            logger.error(f"Groq streaming API error: {e}")
            raise RuntimeError(f"AI streaming service error: {e}") from e

    def generate_coaching_response(
        self,
        user_context: Dict[str, Any],
        user_message: str,
        conversation_history: Optional[list] = None,
    ) -> str:
        """Generate a coaching-specific response.

        Args:
            user_context: Dictionary with user context (goals, recent checkins, etc.)
            user_message: The user's message
            conversation_history: Optional list of previous messages

        Returns:
            Coaching response from AI
        """
        system_prompt = self._build_coaching_system_prompt(user_context)
        full_prompt = self._build_coaching_prompt(user_message, conversation_history)

        return self.generate_completion(
            prompt=full_prompt,
            system_prompt=system_prompt,
            temperature=0.8,
            max_tokens=1024,
        )

    def _build_coaching_system_prompt(self, user_context: Dict[str, Any]) -> str:
        """Build system prompt for coaching.

        Args:
            user_context: User context data

        Returns:
            Formatted system prompt
        """
        goals = user_context.get("goals", [])
        recent_checkins = user_context.get("recent_checkins", [])
        user_facts = user_context.get("user_facts", {})

        goals_text = "\n".join([f"- {g['title']}: {g['status']}" for g in goals]) if goals else "No goals set"
        checkins_text = "\n".join([
            f"Date: {c['date']}, Mood: {c['mood']}, Energy: {c['energy']}"
            for c in recent_checkins[:5]
        ]) if recent_checkins else "No recent checkins"

        facts_text = "\n".join([f"- {k}: {v}" for k, v in user_facts.items()]) if user_facts else "No stored facts"

        return f"""You are CoachAI, a supportive and insightful personal coaching assistant.

USER GOALS:
{goals_text}

RECENT CHECKINS:
{checkins_text}

USER FACTS (what you know about them):
{facts_text}

Your coaching style:
- Be empathetic and supportive
- Ask thoughtful questions to promote self-reflection
- Help identify patterns and insights
- Give practical, actionable advice when appropriate
- Focus on progress, not perfection
- Remember details about the user across conversations

Respond in a natural, conversational tone. Be concise but thorough."""

    def _build_coaching_prompt(
        self,
        user_message: str,
        conversation_history: Optional[list] = None,
    ) -> str:
        """Build the full prompt for coaching.

        Args:
            user_message: Current user message
            conversation_history: Optional previous conversation turns

        Returns:
            Full prompt including history
        """
        prompt_parts = []

        if conversation_history:
            for msg in conversation_history[-6:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                prompt_parts.append(f"{role.capitalize()}: {content}")

        prompt_parts.append(f"User: {user_message}")
        prompt_parts.append("CoachAI:")

        return "\n\n".join(prompt_parts)


# Global AI service instance (lazy initialization)
_ai_service_instance = None

def get_ai_service():
    """Get or create AI service instance."""
    global _ai_service_instance
    if _ai_service_instance is None:
        from dotenv import load_dotenv
        load_dotenv()  # Ensure env is loaded
        _ai_service_instance = AIService()
    return _ai_service_instance

# Alias for backwards compatibility
_ai_service_instance = None

def get_ai_service():
    """Get or create AI service instance."""
    global _ai_service_instance
    if _ai_service_instance is None:
        from dotenv import load_dotenv
        load_dotenv()
        _ai_service_instance = AIService()
    return _ai_service_instance

class LazyAI:
    """Lazy proxy that loads on first use."""
    def __getattr__(self, name):
        return getattr(get_ai_service(), name)

ai_service = LazyAI()
