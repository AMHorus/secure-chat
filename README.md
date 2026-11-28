# SecureChat

KH4021SCN Introduction to Programming coursework.
A chat application with a socket server, a Flask website and a SQLite database.
All files are in one folder.

## Files

| File | What it does |
|---|---|
| `server.py` | Chat server. One thread per client. Handles login, messages and commands |
| `client.py` | Terminal chat client (the `ChatClient` class is also used by the website) |
| `crypto_utils.py` | One-time session key for every connection (RSA + Fernet) |
| `database.py` | All database functions. Run it to create the database |
| `passwords.py` | Password hashing (PBKDF2 with salt) and strength checker |
| `app.py` | Flask website and REST API |
| `schema.sql` | Database tables |
| `login.html`, `signup.html`, `chat.html` | Web pages |
| `style.css`, `signup.js`, `chat.js` | Page design and JavaScript |
| `conftest.py`, `test_*.py` | pytest tests |

## How to run

```
pip install -r requirements.txt
python database.py      # create chat.db with the demo users
python server.py        # terminal 1
python app.py           # terminal 2, then open http://127.0.0.1:8000
python client.py        # optional terminal client
```

Demo users: `admin / Admin@12345` (admin), `mod / Mod@123456` (moderator),
`alice / Alice@12345` and `bob / Bob@123456` (user).

Terminal commands: `/delete <id>`, `/users`, `/ban <name>`, `/unban <name>`, `/role <name> <role>`, `/quit`

## Tests

```
python -m pytest
```
