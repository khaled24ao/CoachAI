-- CoachAI Database Schema
-- SQLite with WAL mode support

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(80) UNIQUE NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(256) NOT NULL,
    timezone VARCHAR(50) DEFAULT 'UTC',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- Goals table
CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL,
    target_date TIMESTAMP,
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_goals_user_id ON goals(user_id);
CREATE INDEX IF NOT EXISTS idx_goals_status ON goals(status);
CREATE INDEX IF NOT EXISTS idx_goals_category ON goals(category);
CREATE INDEX IF NOT EXISTS idx_goals_created_at ON goals(created_at);

-- Checkins table
CREATE TABLE IF NOT EXISTS checkins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    checkin_date DATE NOT NULL,
    mood INTEGER NOT NULL CHECK (mood >= 1 AND mood <= 5),
    energy INTEGER NOT NULL CHECK (energy >= 1 AND energy <= 5),
    wins TEXT,
    challenges TEXT,
    tomorrow_plan TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(user_id, checkin_date)
);

CREATE INDEX IF NOT EXISTS idx_checkins_user_id ON checkins(user_id);
CREATE INDEX IF NOT EXISTS idx_checkins_date ON checkins(checkin_date);
CREATE INDEX IF NOT EXISTS idx_checkins_mood ON checkins(mood);
CREATE INDEX IF NOT EXISTS idx_checkins_energy ON checkins(energy);

-- Insights table
CREATE TABLE IF NOT EXISTS insights (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    insight_type VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_read BOOLEAN DEFAULT 0 NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_insights_user_id ON insights(user_id);
CREATE INDEX IF NOT EXISTS idx_insights_type ON insights(insight_type);
CREATE INDEX IF NOT EXISTS idx_insights_created_at ON insights(created_at);
CREATE INDEX IF NOT EXISTS idx_insights_is_read ON insights(is_read);

-- User facts table (persistent memory)
CREATE TABLE IF NOT EXISTS user_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    key VARCHAR(100) NOT NULL,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(user_id, key)
);

CREATE INDEX IF NOT EXISTS idx_user_facts_user_id ON user_facts(user_id);
CREATE INDEX IF NOT EXISTS idx_user_facts_key ON user_facts(key);
CREATE INDEX IF NOT EXISTS idx_user_facts_updated_at ON user_facts(updated_at);

-- Create trigger to update updated_at on user_facts changes
CREATE TRIGGER IF NOT EXISTS update_user_facts_updated_at
AFTER UPDATE ON user_facts
BEGIN
    UPDATE user_facts SET updated_at = CURRENT_TIMESTAMP WHERE id = old.id;
END;

-- View for user dashboard summary
CREATE VIEW IF NOT EXISTS user_dashboard_view AS
SELECT
    u.id as user_id,
    u.username,
    COUNT(DISTINCT g.id) as active_goals,
    COUNT(DISTINCT c.id) as total_checkins,
    COUNT(DISTINCT i.id) as unread_insights,
    MAX(c.checkin_date) as last_checkin,
    CASE
        WHEN COUNT(DISTINCT c.id) > 0
        THEN (SELECT mood FROM checkins WHERE user_id = u.id ORDER BY checkin_date DESC LIMIT 1)
        ELSE NULL
    END as latest_mood,
    CASE
        WHEN COUNT(DISTINCT c.id) > 0
        THEN (SELECT energy FROM checkins WHERE user_id = u.id ORDER BY checkin_date DESC LIMIT 1)
        ELSE NULL
    END as latest_energy
FROM users u
LEFT JOIN goals g ON u.id = g.user_id AND g.status = 'active'
LEFT JOIN checkins c ON u.id = c.user_id
LEFT JOIN insights i ON u.id = i.user_id AND i.is_read = 0
GROUP BY u.id;
