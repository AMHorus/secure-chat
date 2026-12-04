# These tests start the real server and connect real encrypted clients.

import threading
import time

import database
from client import ChatClient

PASSWORDS = {"admin": "Admin@12345", "mod": "Mod@123456", "alice": "Alice@12345", "bob": "Bob@123456"}


def login(port, username):
    client = ChatClient("127.0.0.1", port)
    answer = client.login(username, PASSWORDS[username])
    assert answer["type"] == "login_ok"
    client.socket.settimeout(5)     # so a test fails instead of waiting forever
    return client


def wait_for(client, kind):
    """Read from the server until a message of this type arrives."""
    while True:
        data = client.receive()
        if data is None or data["type"] == kind:
            return data


def test_login_ok(chat_server):
    client = login(chat_server, "alice")
    client.close()


def test_login_wrong_password(chat_server):
    client = ChatClient("127.0.0.1", chat_server)
    answer = client.login("alice", "wrong")
    assert answer["type"] == "error"
    client.close()


def test_banned_user_cannot_login(chat_server):
    database.set_banned("bob", True)
    client = ChatClient("127.0.0.1", chat_server)
    assert client.login("bob", PASSWORDS["bob"])["text"] == "You are banned"
    client.close()


def test_message_goes_to_everyone_and_is_saved(chat_server):
    alice = login(chat_server, "alice")
    bob = login(chat_server, "bob")
    alice.send_message("hello bob")
    assert wait_for(bob, "message")["text"] == "hello bob"
    assert database.get_messages()[-1]["text"] == "hello bob"
    alice.close()
    bob.close()


def test_user_cannot_ban(chat_server):
    alice = login(chat_server, "alice")
    alice.send_message("/ban bob")
    assert wait_for(alice, "error")["text"] == "You are not allowed to ban users"
    alice.close()


def test_moderator_can_delete_any_message(chat_server):
    alice = login(chat_server, "alice")
    mod = login(chat_server, "mod")
    alice.send_message("bad message")
    message = wait_for(mod, "message")
    mod.send_message("/delete " + str(message["id"]))
    assert wait_for(alice, "deleted")["id"] == message["id"]
    alice.close()
    mod.close()


def test_user_cannot_delete_other_users_message(chat_server):
    alice = login(chat_server, "alice")
    bob = login(chat_server, "bob")
    bob.send_message("bob's message")
    message = wait_for(alice, "message")
    alice.send_message("/delete " + str(message["id"]))
    assert wait_for(alice, "error")["text"] == "You can only delete your own messages"
    alice.close()
    bob.close()


def test_admin_ban_disconnects_user(chat_server):
    admin = login(chat_server, "admin")
    bob = login(chat_server, "bob")
    admin.send_message("/ban bob")
    assert wait_for(bob, "never") is None       # bob's connection is closed
    assert database.get_user("bob")["banned"] == 1
    admin.close()


def test_admin_cannot_ban_admin(chat_server):
    admin = login(chat_server, "admin")
    admin.send_message("/ban admin")
    assert wait_for(admin, "error")["text"] == "You can only ban users with a lower role"
    admin.close()


def test_many_clients_at_the_same_time(chat_server):
    clients = []
    for i in range(5):
        clients.append(login(chat_server, "alice"))

    def send_five(client, number):
        for n in range(5):
            client.send_message("client " + str(number) + " message " + str(n))

    threads = []
    for i in range(5):
        thread = threading.Thread(target=send_five, args=(clients[i], i))
        threads.append(thread)
        thread.start()
    for thread in threads:
        thread.join()

    # wait until the server has saved all 25 messages
    for i in range(50):
        if len(database.get_messages()) == 25:
            break
        time.sleep(0.1)
    assert len(database.get_messages()) == 25
    for client in clients:
        client.close()
