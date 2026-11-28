# SecureChat website (Flask backend + REST API).
#
# How the website is connected to the chat server:
#   When a user logs in on the website, the backend opens an encrypted
#   connection to server.py for that user (using the ChatClient class).
#   Every message from the browser is sent through that connection,
#   so the website and the terminal clients use the same chat server.
#   The browser reads the messages from the database.
#
# Run: python server.py   (first)
#      python app.py      then open http://127.0.0.1:8000

import os
import threading

from flask import Flask, abort, jsonify, redirect, render_template, request, send_from_directory, session

import database
from client import ChatClient
from passwords import is_strong_enough, password_strength

CHAT_HOST = "127.0.0.1"
CHAT_PORT = 5050

# All files are in one folder, so the HTML pages are read from this folder
FOLDER = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=FOLDER, static_folder=None)
app.secret_key = "change-this-secret-key-before-using-it-for-real"

# Only these files can be downloaded by the browser (not app.py etc.)
STATIC_FILES = ["style.css", "signup.js", "chat.js"]

chat_connections = {}      # username -> ChatClient


def keep_reading(client):
    """Read (and ignore) what the server sends to this connection.
    If nobody reads, the connection gets full and the server would get stuck.
    The browser gets the messages from the database instead."""
    try:
        while client.receive() is not None:
            pass
    except Exception:
        pass


def close_chat_connection(username):
    client = chat_connections.pop(username, None)
    if client is not None:
        client.close()


def current_user():
    """Return the logged-in user from the database, or None.
    We read the database every time, so a banned user is logged out at once."""
    if "username" not in session:
        return None
    user = database.get_user(session["username"])
    if user is None or user["banned"]:
        close_chat_connection(session["username"])
        session.clear()
        return None
    return user


def valid_username(username):
    if len(username) < 3 or len(username) > 20:
        return False
    for ch in username:
        if not (ch.isalnum() or ch == "_"):
            return False
    return True


def send_to_chat_server(username, text):
    """Send a message or command through the user's encrypted connection."""
    client = chat_connections.get(username)
    if client is None:
        return False
    try:
        client.send_message(text)
        return True
    except OSError:
        close_chat_connection(username)
        return False


# ---------- pages ----------

@app.route("/static/<filename>")
def static_file(filename):
    if filename not in STATIC_FILES:
        abort(404)
    return send_from_directory(FOLDER, filename)


@app.route("/")
def home():
    if current_user() is None:
        return redirect("/login")
    return redirect("/chat")


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/signup")
def signup_page():
    return render_template("signup.html")


@app.route("/chat")
def chat_page():
    if current_user() is None:
        return redirect("/login")
    return render_template("chat.html")


# ---------- REST API ----------

@app.route("/api/check-password", methods=["POST"])
def check_password_api():
    password = request.json.get("password", "")
    score, label, tips = password_strength(password)
    return jsonify({"score": score, "label": label, "tips": tips})


@app.route("/api/signup", methods=["POST"])
def signup():
    username = request.json.get("username", "").strip()
    password = request.json.get("password", "")
    if not valid_username(username):
        return jsonify({"error": "Username must be 3-20 letters, numbers or _"}), 400
    if not is_strong_enough(password):
        return jsonify({"error": "Password is too weak"}), 400
    if not database.add_user(username, password):
        return jsonify({"error": "Username already taken"}), 400
    return jsonify({"ok": True})


@app.route("/api/login", methods=["POST"])
def login():
    username = request.json.get("username", "").strip()
    password = request.json.get("password", "")
    user = database.check_login(username, password)
    if user is None:
        return jsonify({"error": "Wrong username or password"}), 401
    if user["banned"]:
        return jsonify({"error": "You are banned"}), 403

    # Open the encrypted connection to the chat server for this user
    try:
        client = ChatClient(CHAT_HOST, CHAT_PORT)
        answer = client.login(username, password)
    except OSError:
        return jsonify({"error": "The chat server is not running"}), 503
    if answer is None or answer["type"] != "login_ok":
        client.close()
        return jsonify({"error": "The chat server refused the login"}), 401

    close_chat_connection(user["username"])
    chat_connections[user["username"]] = client
    threading.Thread(target=keep_reading, args=(client,), daemon=True).start()
    session["username"] = user["username"]
    return jsonify({"ok": True})


@app.route("/api/logout", methods=["POST"])
def logout():
    if "username" in session:
        close_chat_connection(session["username"])
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/me")
def me():
    user = current_user()
    if user is None:
        return jsonify({"error": "Not logged in"}), 401
    return jsonify({"username": user["username"], "role": user["role"], "level": user["level"],
                    "permissions": database.get_permissions(user["role"])})


@app.route("/api/messages", methods=["GET"])
def get_messages():
    if current_user() is None:
        return jsonify({"error": "Not logged in"}), 401
    return jsonify(database.get_messages())


@app.route("/api/messages", methods=["POST"])
def send_message():
    user = current_user()
    if user is None:
        return jsonify({"error": "Not logged in"}), 401
    text = request.json.get("text", "").strip()
    if text == "":
        return jsonify({"error": "Message is empty"}), 400
    if text.startswith("/"):
        return jsonify({"error": "Commands only work in the terminal client"}), 400
    if not send_to_chat_server(user["username"], text):
        session.clear()
        return jsonify({"error": "Lost connection to the chat server, please login again"}), 503
    return jsonify({"ok": True})


@app.route("/api/messages/<int:message_id>", methods=["DELETE"])
def delete_message(message_id):
    user = current_user()
    if user is None:
        return jsonify({"error": "Not logged in"}), 401
    message = database.get_message(message_id)
    if message is None or message["deleted"]:
        return jsonify({"error": "Message not found"}), 404
    is_mine = message["sender"] == user["username"]
    if not (database.has_permission(user["role"], "delete_any_message") or
            (is_mine and database.has_permission(user["role"], "delete_own_message"))):
        return jsonify({"error": "You can only delete your own messages"}), 403
    send_to_chat_server(user["username"], "/delete " + str(message_id))
    return jsonify({"ok": True})


@app.route("/api/users")
def get_users():
    user = current_user()
    if user is None:
        return jsonify({"error": "Not logged in"}), 401
    if not database.has_permission(user["role"], "view_users"):
        return jsonify({"error": "You are not allowed to see the users"}), 403
    return jsonify(database.get_all_users())


@app.route("/api/users/<username>/ban", methods=["POST"])
def ban_user(username):
    user = current_user()
    if user is None:
        return jsonify({"error": "Not logged in"}), 401
    if not database.has_permission(user["role"], "ban_user"):
        return jsonify({"error": "You are not allowed to ban users"}), 403
    target = database.get_user(username)
    if target is None:
        return jsonify({"error": "User not found"}), 404
    if target["level"] >= user["level"]:
        return jsonify({"error": "You can only ban users with a lower role"}), 403
    command = "/ban " if request.json.get("banned") else "/unban "
    send_to_chat_server(user["username"], command + target["username"])
    return jsonify({"ok": True})


@app.route("/api/users/<username>/role", methods=["POST"])
def change_role(username):
    user = current_user()
    if user is None:
        return jsonify({"error": "Not logged in"}), 401
    if not database.has_permission(user["role"], "change_role"):
        return jsonify({"error": "You are not allowed to change roles"}), 403
    target = database.get_user(username)
    new_role = request.json.get("role", "")
    if target is None or new_role not in database.ROLES:
        return jsonify({"error": "Wrong user or role"}), 400
    if target["level"] >= user["level"]:
        return jsonify({"error": "You can only change users with a lower role"}), 403
    send_to_chat_server(user["username"], "/role " + target["username"] + " " + new_role)
    return jsonify({"ok": True})


if __name__ == "__main__":
    database.create_tables()
    app.run(host="127.0.0.1", port=8000, threaded=True)
