# SecureChat client for the terminal.
# The ChatClient class is also used by the website (app.py).
#
# Run: python client.py

import getpass
import socket
import sys
import threading

from cryptography.fernet import Fernet

from crypto_utils import lock_session_key, new_session_key, read_encrypted, send_encrypted, text_to_public_key

HOST = "127.0.0.1"
PORT = 5050


class ChatClient:
    def __init__(self, host=HOST, port=PORT):
        self.socket = socket.create_connection((host, port), timeout=10)
        self.reader = self.socket.makefile("rb")
        self.send_lock = threading.Lock()

        # Get the server's public key, make our own one-time session key
        # and send it locked with the server's public key.
        server_key = text_to_public_key(self.reader.readline().strip())
        session_key = new_session_key()
        self.socket.sendall((lock_session_key(server_key, session_key) + "\n").encode())
        self.fernet = Fernet(session_key)

    def send(self, data):
        with self.send_lock:
            send_encrypted(self.socket, self.fernet, data)

    def receive(self):
        return read_encrypted(self.reader, self.fernet)

    def login(self, username, password):
        """Returns the server's answer: type 'login_ok' or 'error'."""
        self.send({"type": "login", "username": username, "password": password})
        answer = self.receive()
        if answer is not None and answer["type"] == "login_ok":
            self.socket.settimeout(None)    # after login we wait for messages without a time limit
        return answer

    def send_message(self, text):
        self.send({"type": "message", "text": text})

    def close(self):
        # shutdown() ends the connection even if another thread is still reading
        try:
            self.socket.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.socket.close()


def show(data):
    """Print one message from the server."""
    if data["type"] == "message":
        print("[" + data["time"] + "] #" + str(data["id"]) + " " + data["sender"] + ": " + data["text"])
    elif data["type"] == "deleted":
        print("* message #" + str(data["id"]) + " was deleted")
    elif data["type"] == "error":
        print("! " + data["text"])
    else:
        print("* " + data["text"])


def listen(client):
    """Runs in a second thread so we can type and receive at the same time."""
    try:
        while True:
            data = client.receive()
            if data is None:
                break
            show(data)
    except Exception:
        pass
    print("Disconnected from the server. Press Enter to exit.")


def main():
    # Some Windows terminals cannot print emoji; replace them instead of crashing
    sys.stdout.reconfigure(errors="replace")
    try:
        client = ChatClient()
    except OSError:
        print("Cannot connect. Is the server running?")
        return

    username = input("Username: ")
    password = getpass.getpass("Password: ")
    answer = client.login(username, password)
    if answer is None or answer["type"] != "login_ok":
        print("Login failed:", answer["text"] if answer else "no answer")
        client.close()
        return

    print("Logged in as", answer["username"], "(" + answer["role"] + ")")
    print("Commands: /delete <id>, /users, /ban <name>, /unban <name>, /role <name> <role>, /quit")
    threading.Thread(target=listen, args=(client,), daemon=True).start()

    while True:
        text = input()
        if text == "/quit":
            break
        if text.strip() != "":
            try:
                client.send_message(text)
            except OSError:
                break
    client.close()


if __name__ == "__main__":
    main()
