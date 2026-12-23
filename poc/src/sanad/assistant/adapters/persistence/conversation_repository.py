import json
import sqlite3


class SqlConversationRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def get(self, conversation: str, customer_id: str) -> tuple[dict, str]:
        row = self.connection.execute("SELECT pinned, summary FROM conversation WHERE id = ? AND customer_id = ?", (conversation, customer_id)).fetchone()
        return (json.loads(row[0]), row[1]) if row else ({}, "")

    def save(self, conversation: str, customer_id: str, pinned: dict, summary: str) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO conversation (id, customer_id, pinned, summary) VALUES (?, ?, ?, ?) "
                "ON CONFLICT (id, customer_id) DO UPDATE SET pinned = excluded.pinned, summary = excluded.summary",
                (conversation, customer_id, json.dumps(pinned, ensure_ascii=False), summary))

    def delete_customer(self, customer_id: str) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM conversation WHERE customer_id = ?", (customer_id,))
