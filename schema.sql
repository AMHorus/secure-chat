-- SecureChat database schema (SQLite)

-- The 3 privilege levels: 1 = user, 2 = moderator, 3 = admin
CREATE TABLE IF NOT EXISTS roles (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE,
    level INTEGER NOT NULL
);

-- Things a role is allowed to do, for example 'send_message'
CREATE TABLE IF NOT EXISTS permissions (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Which role has which permission (many to many)
CREATE TABLE IF NOT EXISTS role_permissions (
    role_id       INTEGER NOT NULL REFERENCES roles(id),
    permission_id INTEGER NOT NULL REFERENCES permissions(id),
    PRIMARY KEY (role_id, permission_id)
);

-- Users. We never save the real password, only a salted hash of it.
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role_id       INTEGER NOT NULL REFERENCES roles(id),
    banned        INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL
);

-- Every chat message with its date and time.
-- Deleted messages stay in the table (deleted = 1) so the history is complete.
CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    text       TEXT NOT NULL,
    sent_at    TEXT NOT NULL,
    deleted    INTEGER NOT NULL DEFAULT 0,
    deleted_by INTEGER REFERENCES users(id)
);
