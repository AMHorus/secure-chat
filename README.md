# SecureChat

KH4021SCN Introduction to Programming coursework.
Student: Amr Mostafa (CU1202812)

A secure chat application with a socket server, a Flask website and a SQLite database.

| Folder | What is inside |
|---|---|
| [`Milestone2`](Milestone2) | Stage 1 sockets, Stage 2 website with dummy data, Stage 3 database schema |
| [`Milestone3`](Milestone3) | The full application: database, hashed passwords, encryption, RBAC, threads, tests |

Each folder has its own README with the steps to run it.

## Quick start (Milestone 3)

```
cd Milestone3
pip install -r requirements.txt
python database.py
python server.py        # terminal 1
python app.py           # terminal 2, then open http://127.0.0.1:8000
python -m pytest        # 46 tests
```
