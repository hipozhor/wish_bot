import sqlite3

DB_NAME = "wish_bot.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                title TEXT,
                status TEXT DEFAULT 'active'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal_id INTEGER,
                text TEXT,
                done INTEGER DEFAULT 0
            )
        """)

def add_user(user_id, username, full_name):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("INSERT OR IGNORE INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
                     (user_id, username, full_name))

def add_goal(user_id, title):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute("INSERT INTO goals (user_id, title) VALUES (?, ?)", (user_id, title))
        return cursor.lastrowid

def add_step(goal_id, text):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("INSERT INTO steps (goal_id, text) VALUES (?, ?)", (goal_id, text))

def get_goals(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT id, title, status FROM goals WHERE user_id = ?", (user_id,)).fetchall()

def get_active_goals(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        goals = conn.execute("SELECT id, title, status FROM goals WHERE user_id = ?", (user_id,)).fetchall()
        active = []
        for goal_id, title, status in goals:
            progress = get_goal_progress(goal_id)
            if progress < 100:
                active.append((goal_id, title, status))
        return active

def get_steps(goal_id):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT id, text, done FROM steps WHERE goal_id = ?", (goal_id,)).fetchall()

def mark_step_done(step_id):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("UPDATE steps SET done = 1 WHERE id = ?", (step_id,))

def get_goal_progress(goal_id):
    with sqlite3.connect(DB_NAME) as conn:
        steps = conn.execute("SELECT done FROM steps WHERE goal_id = ?", (goal_id,)).fetchall()
        if not steps:
            return 0
        done = sum(step[0] for step in steps)
        return int(done / len(steps) * 100)