import pytest
from cryptography.fernet import Fernet, InvalidToken

from crypto_utils import (lock_session_key, make_rsa_keys, new_session_key, public_key_to_text,
                          text_to_public_key, unlock_session_key)


def test_session_key_can_be_sent_and_unlocked():
    private_key, public_key = make_rsa_keys()
    # the client only has the public key as text
    key_from_server = text_to_public_key(public_key_to_text(public_key))
    session_key = new_session_key()
    locked = lock_session_key(key_from_server, session_key)
    assert unlock_session_key(private_key, locked) == session_key


def test_every_session_key_is_different():
    keys = set()
    for i in range(20):
        keys.add(new_session_key())
    assert len(keys) == 20


def test_message_encrypt_and_decrypt():
    fernet = Fernet(new_session_key())
    token = fernet.encrypt(b"hello")
    assert b"hello" not in token
    assert fernet.decrypt(token) == b"hello"


def test_other_session_key_cannot_read_message():
    token = Fernet(new_session_key()).encrypt(b"secret")
    with pytest.raises(InvalidToken):
        Fernet(new_session_key()).decrypt(token)


def test_changed_message_is_rejected():
    fernet = Fernet(new_session_key())
    token = bytearray(fernet.encrypt(b"pay 10 pounds"))
    token[20] = token[20] ^ 1     # change one bit
    with pytest.raises(InvalidToken):
        fernet.decrypt(bytes(token))
