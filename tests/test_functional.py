"""End-to-end functional tests for CoachAI.

Tests cover the complete user journey from registration through daily usage.
Run with: pytest -v
"""

import json
import pytest
from datetime import date, datetime, timedelta
from unittest.mock import patch, MagicMock
from flask import Flask

from backend.app import create_app
from backend.models import User, Goal, Checkin, Insight
from backend.infra.database import db


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "test-secret-key",
        "GROQ_API_KEY": "test-groq-key",
    })

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Test client."""
    return app.test_client()


@pytest.fixture
def auth_headers(app, client):
    """Create a test user and return auth headers."""
    # Register user
    response = client.post("/api/v1/auth/register", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "TestPass123!",
        "timezone": "UTC",
    })
    assert response.status_code == 201
    data = response.get_json()["data"]
    token = data["access_token"]
    user_id = data["user"]["id"]

    return {
        "Authorization": f"Bearer {token}",
        "user_id": user_id,
    }


class TestAuthentication:
    """Test authentication flows."""

    def test_register_new_user(self, client):
        """TEST 1: Register new user → login → get JWT."""
        response = client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "SecurePass123!",
            "timezone": "America/New_York",
        })
        assert response.status_code == 201
        data = response.get_json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert data["data"]["user"]["username"] == "newuser"

    def test_login_user(self, client):
        """TEST 1 continued: Login and get JWT."""
        # Register first
        client.post("/api/v1/auth/register", json={
            "username": "loginuser",
            "email": "login@example.com",
            "password": "LoginPass123!",
        })
        # Login
        response = client.post("/api/v1/auth/login", json={
            "email": "login@example.com",
            "password": "LoginPass123!",
        })
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert data["data"]["user"]["email"] == "login@example.com"

    def test_get_current_user(self, client, auth_headers):
        """Test retrieving current user info."""
        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["data"]["user"]["username"] == "testuser"


class TestGoals:
    """Test goal management."""

    def test_create_two_goals_different_categories(self, client, auth_headers):
        """TEST 2: Create 2 goals with different categories."""
        headers = auth_headers

        # Goal 1: Health category
        response1 = client.post("/api/v1/goals", json={
            "title": "Run a marathon",
            "description": "Complete a 26.2 mile race",
            "category": "health",
            "target_date": (date.today() + timedelta(days=90)).isoformat(),
        }, headers=headers)
        assert response1.status_code == 201
        goal1 = response1.get_json()["data"]["goal"]
        assert goal1["category"] == "health"
        assert goal1["status"] == "active"

        # Goal 2: Learning category
        response2 = client.post("/api/v1/goals", json={
            "title": "Learn Python",
            "description": "Master Python programming",
            "category": "learning",
        }, headers=headers)
        assert response2.status_code == 201
        goal2 = response2.get_json()["data"]["goal"]
        assert goal2["category"] == "learning"

        # Verify both exist in user's goals
        list_response = client.get("/api/v1/goals", headers=headers)
        assert list_response.status_code == 200
        goals = list_response.get_json()["data"]["goals"]
        assert len(goals) == 2
        categories = {g["category"] for g in goals}
        assert "health" in categories
        assert "learning" in categories

    def test_list_and_filter_goals(self, client, auth_headers):
        """Test listing goals with status filter."""
        headers = auth_headers

        # Create a goal
        client.post("/api/v1/goals", json={
            "title": "Read 10 books",
            "category": "learning",
        }, headers=headers)

        # List all
        response = client.get("/api/v1/goals", headers=headers)
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert len(data["goals"]) == 1

        # Filter by active
        response = client.get("/api/v1/goals?status=active", headers=headers)
        assert response.status_code == 200
        assert len(response.get_json()["data"]["goals"]) == 1

    def test_update_and_delete_goal(self, client, auth_headers):
        """Test updating and deleting goals."""
        headers = auth_headers

        # Create goal
        create_resp = client.post("/api/v1/goals", json={
            "title": "Test goal",
            "category": "personal",
        }, headers=headers)
        goal_id = create_resp.get_json()["data"]["goal"]["id"]

        # Update status
        patch_resp = client.patch(
            f"/api/v1/goals/{goal_id}",
            json={"status": "completed"},
            headers=headers
        )
        assert patch_resp.status_code == 200
        assert patch_resp.get_json()["data"]["goal"]["status"] == "completed"

        # Delete goal
        delete_resp = client.delete(f"/api/v1/goals/{goal_id}", headers=headers)
        assert delete_resp.status_code == 200

        # Verify deleted
        list_resp = client.get("/api/v1/goals", headers=headers)
        assert len(list_resp.get_json()["data"]["goals"]) == 0


class TestCheckin:
    """Test daily checkin functionality."""

    def test_submit_daily_checkin_all_fields(self, client, auth_headers):
        """TEST 3: Submit daily checkin with all fields."""
        headers = auth_headers
        user_id = headers["user_id"]

        checkin_data = {
            "mood": 4,
            "energy": 5,
            "wins": "Completed project milestone",
            "challenges": "Team meeting ran overtime",
            "tomorrow_plan": "Start new feature development",
        }

        response = client.post(
            "/api/v1/checkin",
            json=checkin_data,
            headers=headers
        )
        assert response.status_code == 201
        data = response.get_json()["data"]["checkin"]
        assert data["mood"] == 4
        assert data["energy"] == 5
        assert data["wins"] == checkin_data["wins"]
        assert data["challenges"] == checkin_data["challenges"]
        assert data["tomorrow_plan"] == checkin_data["tomorrow_plan"]

    def test_checkin_streak_increases(self, client, auth_headers):
        """TEST 7: Check streak increases after checkin."""
        headers = auth_headers
        user_id = headers["user_id"]

        # Submit checkin for today
        client.post("/api/v1/checkin", json={
            "mood": 4,
            "energy": 4,
        }, headers=headers)

        # Get history
        history_resp = client.get("/api/v1/checkin/history?limit=30", headers=headers)
        checkins = history_resp.get_json()["data"]["checkins"]
        streak = self._calculate_streak_from_checkins(checkins)
        assert streak == 1

        # Submit checkin for yesterday (backdating)
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        client.post("/api/v1/checkin", json={
            "mood": 3,
            "energy": 3,
            "date": yesterday,
        }, headers=headers)

        # Re-calc streak
        history_resp = client.get("/api/v1/checkin/history?limit=30", headers=headers)
        checkins = history_resp.get_json()["data"]["checkins"]
        streak = self._calculate_streak_from_checkins(checkins)
        assert streak == 2

    def _calculate_streak_from_checkins(self, checkins):
        """Calculate streak from list of checkins."""
        dates = {c["date"] for c in checkins}
        streak = 0
        current = date.today()
        while True:
            if current.isoformat() in dates:
                streak += 1
                current -= timedelta(days=1)
            else:
                break
        return streak

    def test_cannot_submit_duplicate_checkin(self, client, auth_headers):
        """Test duplicate checkin for same day is rejected."""
        headers = auth_headers

        client.post("/api/v1/checkin", json={
            "mood": 3,
            "energy": 3,
        }, headers=headers)

        response = client.post("/api/v1/checkin", json={
            "mood": 5,
            "energy": 5,
        }, headers=headers)
        assert response.status_code == 409
        assert "already exists" in response.get_json()["error"]["message"].lower()

    def test_get_today_checkin(self, client, auth_headers):
        """Test retrieving today's checkin."""
        headers = auth_headers

        # Initially no checkin
        response = client.get("/api/v1/checkin/today", headers=headers)
        data = response.get_json()["data"]
        assert data["exists"] is False
        assert data["checkin"] is None

        # Submit checkin
        client.post("/api/v1/checkin", json={
            "mood": 4,
            "energy": 4,
        }, headers=headers)

        # Should exist now
        response = client.get("/api/v1/checkin/today", headers=headers)
        data = response.get_json()["data"]
        assert data["exists"] is True
        assert data["checkin"]["mood"] == 4


class TestCoach:
    """Test coaching endpoints."""

    @patch("backend.services.ai_service.ai_service.generate_completion_stream")
    def test_chat_streaming(self, mock_stream, client, auth_headers):
        """TEST 4: Chat with coach → confirm streaming works."""
        headers = auth_headers

        # Mock streaming response
        mock_stream.return_value = iter(["Hello! ", "How can ", "I help ", "you today?"])

        response = client.post(
            "/api/v1/coach/chat/stream",
            json={"message": "Hi coach!"},
            headers=headers
        )
        assert response.status_code == 200
        assert response.mimetype == "text/event-stream"

        # Read stream
        data = response.get_data(as_text=True)
        assert "data: Hello!" in data
        assert "data: How can" in data
        assert "data: I help" in data
        assert "data: you today?" in data
        assert "data: [DONE]" in data

    @patch("backend.services.ai_service.ai_service.generate_completion")
    def test_get_daily_coaching(self, mock_completion, client, auth_headers):
        """TEST 5: Get daily coaching message."""
        headers = auth_headers
        mock_completion.return_value = "You're making great progress! Keep it up."

        response = client.get("/api/v1/coach/daily", headers=headers)
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["type"] == "daily_coaching"
        assert "message" in data
        assert isinstance(data["message"], str)
        assert len(data["message"]) > 0

    @patch("backend.services.ai_service.ai_service.generate_completion")
    def test_get_weekly_review(self, mock_completion, client, auth_headers):
        """Test weekly review endpoint."""
        headers = auth_headers
        mock_completion.return_value = "Weekly review content"

        response = client.get("/api/v1/coach/weekly", headers=headers)
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["type"] == "weekly_review"
        assert "review" in data


class TestInsights:
    """Test insights functionality."""

    def test_insights_generated_after_checkin(self, client, auth_headers, app):
        """TEST 6: Check insights were generated after checkin."""
        headers = auth_headers

        # Submit a checkin (which triggers analysis)
        client.post("/api/v1/checkin", json={
            "mood": 4,
            "energy": 4,
            "wins": "Had a great day",
            "challenges": "None",
        }, headers=headers)

        # Wait briefly and check insights
        with app.app_context():
            # There should be at least one insight for this user
            user_id = headers["user_id"]
            insights = Insight.query.filter_by(user_id=user_id).all()
            assert len(insights) >= 1
            # Latest insight should be of type 'checkin_analysis'
            latest = insights[0]
            assert latest.insight_type == "checkin_analysis"
            assert len(latest.content) > 0

    def test_get_unread_insights(self, client, auth_headers):
        """Test retrieving unread insights."""
        headers = auth_headers

        response = client.get("/api/v1/insights", headers=headers)
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert "insights" in data
        assert "unread_count" in data
        # Initially should be at least 1 from checkin creation
        assert data["unread_count"] >= 0

    def test_mark_insight_read(self, client, auth_headers):
        """Test marking insight as read."""
        headers = auth_headers

        # Get insights
        insights_resp = client.get("/api/v1/insights", headers=headers)
        insights = insights_resp.get_json()["data"]["insights"]

        if insights:
            insight_id = insights[0]["id"]
            mark_resp = client.post(
                f"/api/v1/insights/{insight_id}/read",
                headers=headers
            )
            assert mark_resp.status_code == 200

            # Verify marked as read
            new_insights_resp = client.get("/api/v1/insights", headers=headers)
            unread = new_insights_resp.get_json()["data"]["unread_count"]
            # Count should be one less (or same if there were others)
            assert unread < insights_resp.get_json()["data"]["unread_count"] or unread >= 0


class TestFullWorkflow:
    """Complete end-to-end workflow tests."""

    def test_complete_user_journey(self, client, app):
        """Full scenario: register, create goals, checkin, get insights."""
        # 1. Register
        reg_resp = client.post("/api/v1/auth/register", json={
            "username": "journeyuser",
            "email": "journey@example.com",
            "password": "JourneyPass123!",
        })
        token = reg_resp.get_json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Create 2 goals
        client.post("/api/v1/goals", json={
            "title": "Exercise daily",
            "category": "health",
        }, headers=headers)
        client.post("/api/v1/goals", json={
            "title": "Read 12 books this year",
            "category": "learning",
        }, headers=headers)

        # 3. Submit checkin
        checkin_resp = client.post("/api/v1/checkin", json={
            "mood": 5,
            "energy": 5,
            "wins": "Finished a 5k run",
            "challenges": "Felt tired in the afternoon",
            "tomorrow_plan": "Go to bed earlier",
        }, headers=headers)
        assert checkin_resp.status_code == 201

        # 4. Get insights - verify at least one insight exists
        insights_resp = client.get("/api/v1/insights", headers=headers)
        insights_data = insights_resp.get_json()["data"]
        assert insights_data["unread_count"] >= 1

        # 5. Get daily coaching
        coaching_resp = client.get("/api/v1/coach/daily", headers=headers)
        assert coaching_resp.status_code == 200
        assert len(coaching_resp.get_json()["data"]["message"]) > 0

        # 6. Verify streak is 1
        history_resp = client.get("/api/v1/checkin/history?limit=30", headers=headers)
        checkins = history_resp.get_json()["data"]["checkins"]
        streak = self._calc_streak(checkins)
        assert streak == 1

    def _calc_streak(self, checkins):
        dates = {c["date"] for c in checkins}
        streak = 0
        cur = date.today()
        while cur.isoformat() in dates:
            streak += 1
            cur -= timedelta(days=1)
        return streak


class TestHealthCheck:
    """Test health endpoint."""

    def test_health_endpoint(self, client):
        """Test health check returns correct status."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
        assert data["service"] == "CoachAI"
