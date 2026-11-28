import database


def test_password_is_saved_as_hash(test_db):
    user = database.get_user("alice")
    assert user["password_hash"] != "Alice@12345"


def test_login_with_right_password(test_db):
    assert database.check_login("alice", "Alice@12345") is not None


def test_login_with_wrong_password(test_db):
    assert database.check_login("alice", "wrong") is None
    assert database.check_login("nobody", "Alice@12345") is None


def test_username_must_be_unique(test_db):
    assert database.add_user("ALICE", "Other@12345") is False


def test_three_roles_with_levels(test_db):
    assert database.get_user("alice")["level"] == 1
    assert database.get_user("mod")["level"] == 2
    assert database.get_user("admin")["level"] == 3


def test_permissions_of_each_role(test_db):
    assert database.has_permission("user", "send_message")
    assert not database.has_permission("user", "delete_any_message")
    assert database.has_permission("moderator", "delete_any_message")
    assert not database.has_permission("moderator", "ban_user")
    assert database.has_permission("admin", "ban_user")


def test_message_is_saved_with_time(test_db):
    message = database.save_message("alice", "hello")
    saved = database.get_messages()[-1]
    assert saved["text"] == "hello"
    assert saved["sender"] == "alice"
    assert saved["time"] == message["time"]


def test_deleted_message_is_hidden_but_kept(test_db):
    message = database.save_message("alice", "oops")
    database.delete_message(message["id"], "mod")
    assert database.get_messages() == []
    assert database.get_message(message["id"])["deleted"] == 1   # still in the history


def test_ban_and_role_change(test_db):
    database.set_banned("bob", True)
    database.set_role("alice", "moderator")
    assert database.get_user("bob")["banned"] == 1
    assert database.get_user("alice")["role"] == "moderator"


def test_sql_injection_does_nothing(test_db):
    assert database.get_user("' OR '1'='1") is None
    database.save_message("alice", "'); DROP TABLE users; --")
    assert database.get_user("alice") is not None
