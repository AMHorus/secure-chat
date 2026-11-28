# Things shared by all the tests: a fresh test database and a running server.

import os
import sys
import threading

import pytest

# Let the tests import our files from the main folder
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database
import server


@pytest.fixture
def test_db(tmp_path):
    """Use a new empty database for every test, with the 4 demo users."""
    database.DB_FILE = str(tmp_path / "test.db")
    database.create_tables()
    database.add_demo_users()


@pytest.fixture
def chat_server(test_db):
    """Start the chat server on a free port (port 0 = any free port)."""
    server_socket = server.start_server("127.0.0.1", 0)
    threading.Thread(target=server.accept_clients, args=(server_socket,), daemon=True).start()
    yield server_socket.getsockname()[1]
    server_socket.close()
