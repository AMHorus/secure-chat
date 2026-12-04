# Password hashing and password strength checker.

import hashlib
import hmac
import os

ITERATIONS = 100000   # more rounds = slower to guess passwords


def hash_password(password):
    """Return 'salt$hash'. A new random salt is made for every password."""
    salt = os.urandom(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return salt.hex() + "$" + hashed.hex()


def check_password(password, stored):
    """Hash the typed password with the saved salt and compare."""
    parts = stored.split("$")
    if len(parts) != 2:
        return False
    salt = bytes.fromhex(parts[0])
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    # compare_digest is safer than == because it always takes the same time
    return hmac.compare_digest(hashed.hex(), parts[1])


COMMON_PASSWORDS = ["123456", "12345678", "123456789", "password", "password1",
                    "password123", "qwerty", "qwerty123", "abc123", "111111",
                    "123123", "admin", "admin123", "letmein", "welcome", "iloveyou"]

LABELS = ["Very weak", "Very weak", "Weak", "Medium", "Strong", "Very strong"]


def password_strength(password):
    """Give the password a score from 0 to 5 and a list of tips."""
    score = 0
    tips = []

    if len(password) >= 8:
        score = score + 1
    else:
        tips.append("Use at least 8 characters")

    has_upper = False
    has_lower = False
    has_digit = False
    has_symbol = False
    for ch in password:
        if ch.isupper():
            has_upper = True
        elif ch.islower():
            has_lower = True
        elif ch.isdigit():
            has_digit = True
        else:
            has_symbol = True

    if has_upper:
        score = score + 1
    else:
        tips.append("Add a capital letter")
    if has_lower:
        score = score + 1
    else:
        tips.append("Add a small letter")
    if has_digit:
        score = score + 1
    else:
        tips.append("Add a number")
    if has_symbol:
        score = score + 1
    else:
        tips.append("Add a symbol like ! @ # $")

    # A very common password is weak even if it passes the rules
    if password.lower() in COMMON_PASSWORDS:
        score = 0
        tips.insert(0, "This password is too common")

    return score, LABELS[score], tips


def is_strong_enough(password):
    """We accept passwords with score 3 (Medium) or more and length 8 or more."""
    score, label, tips = password_strength(password)
    return score >= 3 and len(password) >= 8
