"""The only place this service writes SQL. SQLite here; PostgreSQL in production."""
import json
import sqlite3

from ..domain.models import Session


class SqlSessionRepository:
    def __init__(self, path: str = ":memory:"):
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.connection.execute("CREATE TABLE IF NOT EXISTS campaign_session (id TEXT PRIMARY KEY, manager_id TEXT NOT NULL, data TEXT NOT NULL)")

    def get(self, session_id: str) -> Session | None:
        row = self.connection.execute("SELECT data FROM campaign_session WHERE id = ?", (session_id,)).fetchone()
        return Session.from_dict(json.loads(row[0])) if row else None

    def save(self, session: Session) -> None:
        with self.connection:
            self.connection.execute("INSERT INTO campaign_session (id, manager_id, data) VALUES (?, ?, ?) ON CONFLICT (id) DO UPDATE SET data = excluded.data",
                                    (session.id, session.manager_id, json.dumps(session.to_dict(), ensure_ascii=False)))
