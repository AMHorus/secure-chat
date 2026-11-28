from passwords import check_password, hash_password, is_strong_enough, password_strength


def test_hash_is_not_the_password():
    assert "Secret@123" not in hash_password("Secret@123")


def test_correct_password_is_accepted():
    stored = hash_password("Secret@123")
    assert check_password("Secret@123", stored)


def test_wrong_password_is_rejected():
    stored = hash_password("Secret@123")
    assert not check_password("secret@123", stored)


def test_same_password_gives_different_hashes():
    # because every hash gets a new random salt
    assert hash_password("Secret@123") != hash_password("Secret@123")


def test_broken_hash_is_rejected():
    assert not check_password("Secret@123", "nothing")


def test_short_password_is_weak():
    score, label, tips = password_strength("Ab1!")
    assert not is_strong_enough("Ab1!")
    assert "Use at least 8 characters" in tips


def test_common_password_gets_zero():
    score, label, tips = password_strength("Password123")
    assert score == 0
    assert label == "Very weak"


def test_strong_password():
    score, label, tips = password_strength("Blue-Kite-2026")
    assert score == 5
    assert label == "Very strong"
    assert is_strong_enough("Blue-Kite-2026")


def test_medium_password_is_accepted():
    score, label, tips = password_strength("kitesurf9")   # length, small letters, number
    assert score == 3
    assert is_strong_enough("kitesurf9")


def test_only_small_letters_is_weak():
    assert not is_strong_enough("kitesurfing")
