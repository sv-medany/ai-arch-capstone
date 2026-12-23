"""Opens the database and creates its tables. SQLite here; PostgreSQL in production."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversation (
    id TEXT NOT NULL, customer_id TEXT NOT NULL, pinned TEXT NOT NULL, summary TEXT NOT NULL,
    PRIMARY KEY (id, customer_id));
CREATE TABLE IF NOT EXISTS turn (
    id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL, customer_id TEXT NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS turn_by_conversation ON turn (customer_id, conversation_id, id);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    connection = sqlite3.connect(path, check_same_thread=False)
    connection.executescript(SCHEMA)
    return connection
