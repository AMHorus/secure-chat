# SecureChat server.
# - Every client gets its own thread, so many people can chat at the same time.
# - Every connection gets its own one-time session key (see crypto_utils.py).
# - Users, roles and messages are saved in the database.
#
# Run: python server.py

import socket
import threading

from cryptography.fernet import Fernet

import database
from crypto_utils import make_rsa_keys, public_key_to_text, read_encrypted, send_encrypted, unlock_session_key

HOST = "127.0.0.1"
PORT = 5050
MAX_LENGTH = 500

private_key, public_key = make_rsa_keys()

clients = []               # every logged-in client: {"socket", "fernet", "username"}
lock = threading.Lock()    # only one thread can use the clients list (or send) at a time


def send_to(client, data):
    with lock:
        send_encrypted(client["socket"], client["fernet"], data)


def broadcast(data):
    """Send to every logged-in client. Each one gets it encrypted with its own key."""
    with lock:
        for client in clients:
            try:
                send_encrypted(client["socket"], client["fernet"], data)
            except OSError:
                pass


def disconnect(client_socket):
    # shutdown() really ends the connection. close() alone does not,
    # while the reader from makefile() is still using the socket.
    try:
        client_socket.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass
    client_socket.close()


def kick(username):
    """Close every connection of a user (used when they get banned)."""
    with lock:
        for client in clients:
            if client["username"] == username:
                disconnect(client["socket"])


def handle_command(client, user, text):
    """Commands start with '/'. Each one checks the user's permissions first."""
    parts = text.split()
    command = parts[0]
    role = user["role"]

    if command == "/delete" and len(parts) == 2 and parts[1].isdigit():
        message = database.get_message(int(parts[1]))
        if message is None or message["deleted"]:
            send_to(client, {"type": "error", "text": "Message not found"})
            return
        is_mine = message["sender"] == user["username"]
        if database.has_permission(role, "delete_any_message") or \
                (is_mine and database.has_permission(role, "delete_own_message")):
            database.delete_message(message["id"], user["username"])
            broadcast({"type": "deleted", "id": message["id"]})
        else:
            send_to(client, {"type": "error", "text": "You can only delete your own messages"})

    elif command == "/users":
        if not database.has_permission(role, "view_users"):
            send_to(client, {"type": "error", "text": "You are not allowed to see the users"})
            return
        names = [u["username"] + " (" + u["role"] + ")" for u in database.get_all_users()]
        send_to(client, {"type": "info", "text": "Users: " + ", ".join(names)})

    elif command in ("/ban", "/unban") and len(parts) == 2:
        if not database.has_permission(role, "ban_user"):
            send_to(client, {"type": "error", "text": "You are not allowed to ban users"})
            return
        target = database.get_user(parts[1])
        if target is None:
            send_to(client, {"type": "error", "text": "User not found"})
        elif target["level"] >= user["level"]:
            send_to(client, {"type": "error", "text": "You can only ban users with a lower role"})
        elif command == "/ban":
            database.set_banned(target["username"], True)
            broadcast({"type": "info", "text": target["username"] + " was banned"})
            kick(target["username"])
        else:
            database.set_banned(target["username"], False)
            broadcast({"type": "info", "text": target["username"] + " was unbanned"})

    elif command == "/role" and len(parts) == 3:
        if not database.has_permission(role, "change_role"):
            send_to(client, {"type": "error", "text": "You are not allowed to change roles"})
            return
        target = database.get_user(parts[1])
        new_role = parts[2]
        if target is None or new_role not in database.ROLES:
            send_to(client, {"type": "error", "text": "Use: /role <username> <user|moderator|admin>"})
        elif target["level"] >= user["level"]:
            send_to(client, {"type": "error", "text": "You can only change users with a lower role"})
        else:
            database.set_role(target["username"], new_role)
            broadcast({"type": "info", "text": target["username"] + " is now " + new_role})

    else:
        send_to(client, {"type": "error", "text": "Unknown command"})


def handle_message(client, text):
    # Read the user again from the database, so bans and role changes work at once
    user = database.get_user(client["username"])
    if user["banned"]:
        send_to(client, {"type": "error", "text": "You are banned"})
        disconnect(client["socket"])
        return

    text = text.strip()
    if text == "":
        send_to(client, {"type": "error", "text": "Message is empty"})
    elif len(text) > MAX_LENGTH:
        send_to(client, {"type": "error", "text": "Message is too long"})
    elif text.startswith("/"):
        handle_command(client, user, text)
    elif database.has_permission(user["role"], "send_message"):
        message = database.save_message(user["username"], text)
        broadcast({"type": "message", "id": message["id"], "sender": message["sender"],
                   "text": message["text"], "time": message["time"]})
    else:
        send_to(client, {"type": "error", "text": "You are not allowed to send messages"})


def handle_client(client_socket, address):
    """This function runs in its own thread for every client."""
    client = None
    try:
        reader = client_socket.makefile("rb")

        # Step 1: send the server's public key
        client_socket.sendall((public_key_to_text(public_key) + "\n").encode())

        # Step 2: receive the new session key (encrypted with our public key)
        session_key = unlock_session_key(private_key, reader.readline().strip())
        client = {"socket": client_socket, "fernet": Fernet(session_key), "username": None}

        # Step 3: login
        request = read_encrypted(reader, client["fernet"])
        if request is None or request.get("type") != "login":
            return
        user = database.check_login(request.get("username", ""), request.get("password", ""))
        if user is None:
            send_to(client, {"type": "error", "text": "Wrong username or password"})
            return
        if user["banned"]:
            send_to(client, {"type": "error", "text": "You are banned"})
            return
        client["username"] = user["username"]
        send_to(client, {"type": "login_ok", "username": user["username"], "role": user["role"]})

        # Step 4: send the chat history, then join the room
        for message in database.get_messages(50):
            send_to(client, {"type": "message", "id": message["id"], "sender": message["sender"],
                             "text": message["text"], "time": message["time"]})
        with lock:
            clients.append(client)
        print(user["username"], "joined from", address)
        broadcast({"type": "info", "text": user["username"] + " joined the chat"})

        # Step 5: handle messages until the client leaves
        while True:
            request = read_encrypted(reader, client["fernet"])
            if request is None:
                break
            handle_message(client, request.get("text", ""))

    except Exception as error:
        print("Connection with", address, "ended:", error)

    finally:
        was_in_chat = False
        with lock:
            if client in clients:
                clients.remove(client)
                was_in_chat = True
        disconnect(client_socket)
        if was_in_chat:
            print(client["username"], "left")
            broadcast({"type": "info", "text": client["username"] + " left the chat"})


def start_server(host, port):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen()
    return server


def accept_clients(server):
    while True:
        try:
            client_socket, address = server.accept()
        except OSError:
            break
        # A new thread for every client
        thread = threading.Thread(target=handle_client, args=(client_socket, address), daemon=True)
        thread.start()


def main():
    database.create_tables()
    server = start_server(HOST, PORT)
    print("Server is running on", HOST, PORT)
    try:
        accept_clients(server)
    except KeyboardInterrupt:
        print("Server stopped")


if __name__ == "__main__":
    main()
