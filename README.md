# CoachAI 🧠

**Your Personal AI-Powered Life Coach**

CoachAI is a production-ready Flask backend that provides intelligent, personalized coaching through daily check-ins, goal tracking, and conversational AI. Built with modern Python practices and comprehensive testing.

---

## 📸 Screenshots

| Dashboard | Chat with AI |
|-----------|-------------|
| ![Dashboard](./assets/dashboard.jpeg) | ![Chat](./assets/chat.jpeg) |

| Goals | Daily Check-in |
|-------|----------------|
| ![Goals](./assets/goals.jpeg) | ![Check-in](./assets/checkin.jpeg) |

---

## ✨ Features

- **🔐 Secure Authentication** – JWT-based login with password hashing
- **🎯 Goal Management** – Create, track, and update personal goals across categories
- **📝 Daily Check-ins** – Record mood, energy, wins, challenges, and plans
- **💬 AI Coaching Chat** – Real-time streaming conversations with an AI coach (Groq LLM)
- **📊 Intelligent Insights** – Automatic analysis of check-ins to detect patterns
- **🔥 Streak Tracking** – Motivational streak counters for consistency
- **📈 Progress Analytics** – Weekly reviews and personalized recommendations
- **🧠 Persistent Memory** – AI remembers key facts about you across conversations
- **📱 Responsive Frontend** – Clean SPA interface with vanilla JavaScript

---

## 🛠️ Tech Stack

| Layer | Technologies |
|-------|--------------|
| **Backend** | Flask 3.0, SQLAlchemy 2.0, Flask-JWT-Extended |
| **AI/LLM** | Groq API (Llama 3.3 70B Versatile) |
| **Database** | SQLite with WAL mode (production-ready concurrency) |
| **Frontend** | Vanilla JavaScript, HTML5, CSS3 |
| **DevOps** | pytest, black, flake8, structured JSON logging |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- pip
- (Optional) Virtual environment tool (`venv` or `conda`)
- A Groq API key – [get one here](https://console.groq.com)

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd coachai

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your settings:

```env
# Flask
FLASK_DEBUG=false
HOST=127.0.0.1
PORT=5000

# Secrets (CHANGE THESE for production!)
SECRET_KEY=your-random-flask-secret
JWT_SECRET_KEY=your-random-jwt-secret

# Database
DATABASE_URL=sqlite:///storage/db/coachai.db

# AI
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

# CORS
CORS_ORIGINS=*
```

### 3. Initialize Database

The database is created automatically on first run.

### 4. Run the Application

```bash
python app.py
```

Visit: **http://127.0.0.1:5000**

---

## 🧪 Running Tests

```bash
# Install dev dependencies (pytest, black, flake8)
pip install -r requirements.txt

# Run full test suite
pytest -v

# Run specific test file
pytest tests/test_functional.py -v

# Lint and format
flake8 backend/
black backend/
```

---

## 📚 API Endpoints

All API routes are prefixed with `/api/v1`.

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register new user |
| POST | `/auth/login` | Login & get tokens |
| GET | `/auth/me` | Get current user |

### Goals
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/goals` | Create a goal |
| GET | `/goals` | List all goals |
| PATCH | `/goals/<id>` | Update goal status |
| DELETE | `/goals/<id>` | Delete goal |

### Check-ins
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/checkin` | Submit daily check-in |
| GET | `/checkin/today` | Get today's check-in |
| GET | `/checkin/history` | Get check-in history |

### Coaching
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/coach/chat/stream` | Chat with AI coach (SSE) |
| GET | `/coach/daily` | Get daily coaching message |
| GET | `/coach/weekly` | Get weekly review |

### Insights
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/insights` | List unread insights |
| POST | `/insights/<id>/read` | Mark insight as read |

---

## 📁 Project Structure

```
coachai/
├── app.py                     # Entry point
├── config.py                  # Configuration from env
├── requirements.txt           # Python dependencies
├── .env.example               # Environment template
├── README.md                 # This file
├── .gitignore                # Git ignore rules
│
├── backend/
│   ├── app.py                # Flask app factory
│   ├── models/               # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── goal.py
│   │   ├── checkin.py
│   │   ├── insight.py
│   │   └── user_fact.py
│   │
│   ├── routes/               # API blueprints
│   │   ├── auth.py
│   │   ├── goals.py
│   │   ├── checkin.py
│   │   ├── coach.py
│   │   └── insights.py
│   │
│   ├── services/             # Business logic
│   │   ├── ai_service.py      # Groq API integration
│   │   ├── coach_service.py   # Coaching logic
│   │   ├── memory_service.py  # User facts persistence
│   │   └── analytics_service.py
│   │
│   ├── infra/                # Database
│   │   ├── database.py
│   │   └── schema.sql
│   │
│   └── utils/                # Helpers
│       ├── responses.py
│       ├── validators.py
│       └── logger.py
│
├── templates/                # HTML
├── static/                   # CSS & JS
├── tests/                    # Test suite
│   └── test_functional.py
└── storage/                  # Local data
    └── db/
```

---

## 🔒 Security & Best Practices

- **No hardcoded secrets** – all configuration via environment variables
- **Input validation** – all user inputs validated server-side
- **Password hashing** – Werkzeug's secure password hashing
- **JWT authentication** – stateless, signed tokens
- **Structured logging** – JSON logs for monitoring
- **SQL injection prevention** – SQLAlchemy ORM with parameterized queries
- **CORS configurable** – restrict origins in production
- **Rate limiting ready** – easy to add Flask-Limiter

---

## 🧩 Development Tips

### Adding a New Route

1. Create or edit a file in `backend/routes/`
2. Use the `@blueprint.route()` decorator
3. Add `@jwt_required()` if auth needed
4. Write docstring and type hints
5. Use `success_response()` / `error_response()` helpers

### Extending AI Behavior

Edit the system prompts in `backend/services/coach_service.py` (method `build_system_prompt`) to change the AI's coaching style.

### Database Migrations

For schema changes:
- Update `backend/models/*.py`
- Run the app – `db.create_all()` auto-creates tables
- For production, consider Flask-Migrate

---

## 📄 License

MIT

---

## 🙌 Credits

Built with modern Python and AI. Special thanks to the Groq team for blazing-fast LLM inference.
