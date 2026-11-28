# Tests for the website and the REST API.

import time

import pytest

import app as web
import database


@pytest.fixture
def browser(chat_server):
    web.CHAT_PORT = chat_server
    web.app.testing = True
    return web.app.test_client()


def login(browser, username, password):
    return browser.post("/api/login", json={"username": username, "password": password})


def test_password_check_api(browser):
    answer = browser.post("/api/check-password", json={"password": "abc"}).get_json()
    assert answer["label"] == "Very weak"


def test_signup_with_weak_password(browser):
    answer = browser.post("/api/signup", json={"username": "carol", "password": "password"})
    assert answer.status_code == 400


def test_signup_with_bad_username(browser):
    answer = browser.post("/api/signup", json={"username": "a b", "password": "Carol@2026x"})
    assert answer.status_code == 400


def test_signup_then_login(browser):
    answer = browser.post("/api/signup", json={"username": "carol", "password": "Carol@2026x"})
    assert answer.status_code == 200
    assert login(browser, "carol", "Carol@2026x").status_code == 200


def test_login_wrong_password(browser):
    assert login(browser, "alice", "wrong").status_code == 401


def test_chat_needs_login(browser):
    assert browser.get("/api/messages").status_code == 401
    assert browser.get("/chat").status_code == 302      # redirect to login


def test_message_from_website_goes_through_server(browser):
    login(browser, "alice", "Alice@12345")
    assert browser.post("/api/messages", json={"text": "from the website"}).status_code == 200
    for i in range(30):
        if database.get_messages():
            break
        time.sleep(0.1)
    assert browser.get("/api/messages").get_json()[-1]["text"] == "from the website"


def test_user_cannot_see_users_list(browser):
    login(browser, "alice", "Alice@12345")
    assert browser.get("/api/users").status_code == 403


def test_admin_can_see_users_list(browser):
    login(browser, "admin", "Admin@12345")
    users = browser.get("/api/users").get_json()
    assert len(users) == 4
    assert "password_hash" not in users[0]


def test_moderator_cannot_ban(browser):
    login(browser, "mod", "Mod@123456")
    assert browser.post("/api/users/bob/ban", json={"banned": True}).status_code == 403


def test_admin_bans_user_from_website(browser):
    login(browser, "admin", "Admin@12345")
    assert browser.post("/api/users/bob/ban", json={"banned": True}).status_code == 200
    for i in range(30):
        if database.get_user("bob")["banned"]:
            break
        time.sleep(0.1)
    assert database.get_user("bob")["banned"] == 1
