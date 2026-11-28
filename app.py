# Milestone 2 - Stage 2: Flask backend with dummy data.
# Run: python app.py   then open http://127.0.0.1:8000

from datetime import datetime

from flask import Flask, jsonify, redirect, render_template, request, session

from passwords import is_strong_enough, password_strength

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

# Dummy data (Milestone 3 will use the real database instead)
users = {
    "admin": {"password": "Admin@12345", "role": "admin"},
    "alice": {"password": "Alice@12345", "role": "user"},
}
messages = [
    {"id": 1, "sender": "admin", "text": "Welcome to SecureChat!", "time": "2026-10-01 09:00:00"},
    {"id": 2, "sender": "alice", "text": "Hi everyone", "time": "2026-10-01 09:01:30"},
]


@app.route("/")
def home():
    if "username" in session:
        return redirect("/chat")
    return redirect("/login")


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/signup")
def signup_page():
    return render_template("signup.html")


@app.route("/chat")
def chat_page():
    if "username" not in session:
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
    if len(username) < 3:
        return jsonify({"error": "Username is too short"}), 400
    if not is_strong_enough(password):
        return jsonify({"error": "Password is too weak"}), 400
    if username in users:
        return jsonify({"error": "Username already taken"}), 400
    users[username] = {"password": password, "role": "user"}
    return jsonify({"ok": True})


@app.route("/api/login", methods=["POST"])
def login():
    username = request.json.get("username", "").strip()
    password = request.json.get("password", "")
    if username not in users or users[username]["password"] != password:
        return jsonify({"error": "Wrong username or password"}), 401
    session["username"] = username
    return jsonify({"ok": True})


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/me")
def me():
    if "username" not in session:
        return jsonify({"error": "Not logged in"}), 401
    username = session["username"]
    return jsonify({"username": username, "role": users[username]["role"], "permissions": []})


@app.route("/api/messages", methods=["GET"])
def get_messages():
    if "username" not in session:
        return jsonify({"error": "Not logged in"}), 401
    return jsonify(messages)


@app.route("/api/messages", methods=["POST"])
def send_message():
    if "username" not in session:
        return jsonify({"error": "Not logged in"}), 401
    text = request.json.get("text", "").strip()
    if text == "":
        return jsonify({"error": "Message is empty"}), 400
    new_message = {
        "id": len(messages) + 1,
        "sender": session["username"],
        "text": text,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    messages.append(new_message)
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
