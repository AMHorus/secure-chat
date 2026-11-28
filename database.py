# All the database code (SQLite).
# Every function opens the database, does its job and closes it again,
# so it is safe to use from many threads at the same time.

import os
import sqlite3
from datetime import datetime

from passwords import check_password, hash_password

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat.db")
SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

# The 3 roles and what each one can do
ROLES = {"user": 1, "moderator": 2, "admin": 3}
ROLE_PERMISSIONS = {
    "user": ["send_message", "delete_own_message"],
    "moderator": ["send_message", "delete_own_message", "delete_any_message", "view_users"],
    "admin": ["send_message", "delete_own_message", "delete_any_message", "view_users",
              "ban_user", "change_role"],
}


def connect():
    conn = sqlite3.connect(DB_FILE, timeout=10)
    conn.row_factory = sqlite3.Row      # lets us use row["column_name"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def create_tables():
    """Create the tables and fill the roles and permissions."""
    conn = connect()
    with open(SCHEMA_FILE, encoding="utf-8") as f:
        conn.executescript(f.read())
    for role, level in ROLES.items():
        conn.execute("INSERT OR IGNORE INTO roles (name, level) VALUES (?, ?)", (role, level))
    for role, permissions in ROLE_PERMISSIONS.items():
        for permission in permissions:
            conn.execute("INSERT OR IGNORE INTO permissions (name) VALUES (?)", (permission,))
            conn.execute("""INSERT OR IGNORE INTO role_permissions (role_id, permission_id)
                            SELECT roles.id, permissions.id FROM roles, permissions
                            WHERE roles.name = ? AND permissions.name = ?""", (role, permission))
    conn.commit()
    conn.close()


# ---------- users ----------

def add_user(username, password, role="user"):
    """Add a new user. Returns False if the username is already used."""
    conn = connect()
    try:
        conn.execute("""INSERT INTO users (username, password_hash, role_id, created_at)
                        VALUES (?, ?, (SELECT id FROM roles WHERE name = ?), ?)""",
                     (username, hash_password(password), role, now()))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user(username):
    """Return the user as a dictionary, or None if not found."""
    conn = connect()
    row = conn.execute("""SELECT users.id, users.username, users.password_hash, users.banned,
                                 roles.name AS role, roles.level
                          FROM users JOIN roles ON users.role_id = roles.id
                          WHERE users.username = ?""", (username,)).fetchone()
    conn.close()
    if row is None:
        return None
    return dict(row)


def check_login(username, password):
    """Return the user if the username and password are right, else None."""
    user = get_user(username)
    if user is None:
        return None
    if not check_password(password, user["password_hash"]):
        return None
    return user


def get_all_users():
    conn = connect()
    rows = conn.execute("""SELECT users.username, users.banned, roles.name AS role, roles.level
                           FROM users JOIN roles ON users.role_id = roles.id
                           ORDER BY users.username""").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def set_banned(username, banned):
    conn = connect()
    conn.execute("UPDATE users SET banned = ? WHERE username = ?", (1 if banned else 0, username))
    conn.commit()
    conn.close()


def set_role(username, role):
    conn = connect()
    conn.execute("UPDATE users SET role_id = (SELECT id FROM roles WHERE name = ?) WHERE username = ?",
                 (role, username))
    conn.commit()
    conn.close()


def has_permission(role, permission):
    """Check in the database if a role has a permission."""
    conn = connect()
    row = conn.execute("""SELECT 1 FROM role_permissions
                          JOIN roles ON roles.id = role_permissions.role_id
                          JOIN permissions ON permissions.id = role_permissions.permission_id
                          WHERE roles.name = ? AND permissions.name = ?""", (role, permission)).fetchone()
    conn.close()
    return row is not None


def get_permissions(role):
    conn = connect()
    rows = conn.execute("""SELECT permissions.name FROM role_permissions
                           JOIN roles ON roles.id = role_permissions.role_id
                           JOIN permissions ON permissions.id = role_permissions.permission_id
                           WHERE roles.name = ?""", (role,)).fetchall()
    conn.close()
    return [row["name"] for row in rows]


# ---------- messages ----------

def save_message(username, text):
    """Save a message with the current date and time and return it."""
    user = get_user(username)
    time = now()
    conn = connect()
    cursor = conn.execute("INSERT INTO messages (user_id, text, sent_at) VALUES (?, ?, ?)",
                          (user["id"], text, time))
    conn.commit()
    message_id = cursor.lastrowid
    conn.close()
    return {"id": message_id, "sender": username, "text": text, "time": time}


def get_messages(limit=100):
    """Return the last messages that are not deleted, oldest first."""
    conn = connect()
    rows = conn.execute("""SELECT messages.id, users.username AS sender, messages.text,
                                  messages.sent_at AS time
                           FROM messages JOIN users ON messages.user_id = users.id
                           WHERE messages.deleted = 0
                           ORDER BY messages.id DESC LIMIT ?""", (limit,)).fetchall()
    conn.close()
    messages = [dict(row) for row in rows]
    messages.reverse()
    return messages


def get_message(message_id):
    conn = connect()
    row = conn.execute("""SELECT messages.id, users.username AS sender, messages.text, messages.deleted
                          FROM messages JOIN users ON messages.user_id = users.id
                          WHERE messages.id = ?""", (message_id,)).fetchone()
    conn.close()
    if row is None:
        return None
    return dict(row)


def delete_message(message_id, deleted_by):
    """Hide a message. We keep the row so the full history is saved."""
    user = get_user(deleted_by)
    conn = connect()
    conn.execute("UPDATE messages SET deleted = 1, deleted_by = ? WHERE id = ?", (user["id"], message_id))
    conn.commit()
    conn.close()


def add_demo_users():
    """Add one account for each role so the app can be tested."""
    add_user("admin", "Admin@12345", "admin")
    add_user("mod", "Mod@123456", "moderator")
    add_user("alice", "Alice@12345", "user")
    add_user("bob", "Bob@123456", "user")


if __name__ == "__main__":
    create_tables()
    add_demo_users()
    print("Database is ready:", DB_FILE)
