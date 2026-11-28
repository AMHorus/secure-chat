# Encryption helpers.
#
# How a chat session gets its own one-time key:
#   1. The server has an RSA key pair and sends its PUBLIC key to the client.
#   2. The client makes a brand new random session key (Fernet / AES).
#   3. The client locks the session key with the server's public key and sends it.
#   4. Only the server can unlock it, with its PRIVATE key.
#   5. After that, every message in this session is encrypted with the session key.
# A new session key is made for every connection, so no two sessions share a key.

import base64
import json

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)


def make_rsa_keys():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def public_key_to_text(public_key):
    pem = public_key.public_bytes(serialization.Encoding.PEM,
                                  serialization.PublicFormat.SubjectPublicKeyInfo)
    return base64.b64encode(pem).decode()


def text_to_public_key(text):
    return serialization.load_pem_public_key(base64.b64decode(text))


def new_session_key():
    return Fernet.generate_key()


def lock_session_key(public_key, session_key):
    """Encrypt the session key with RSA so it can be sent safely."""
    return base64.b64encode(public_key.encrypt(session_key, OAEP)).decode()


def unlock_session_key(private_key, text):
    return private_key.decrypt(base64.b64decode(text), OAEP)


def send_encrypted(sock, fernet, data):
    """Turn a dictionary into JSON, encrypt it and send it as one line."""
    token = fernet.encrypt(json.dumps(data).encode("utf-8"))
    sock.sendall(token + b"\n")


def read_encrypted(reader, fernet):
    """Read one line, decrypt it and return the dictionary (None if closed)."""
    line = reader.readline()
    if not line:
        return None
    return json.loads(fernet.decrypt(line.strip()).decode("utf-8"))
