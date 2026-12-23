import sqlite3

from ...domain.models import Turn


class SqlTurnRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def add(self, conversation: str, customer_id: str, turn: Turn) -> None:
        with self.connection:
            self.connection.execute("INSERT INTO turn (conversation_id, customer_id, question, answer) VALUES (?, ?, ?, ?)", (conversation, customer_id, turn.question, turn.answer))

    def latest(self, conversation: str, customer_id: str, limit: int) -> list[Turn]:
        rows = self.connection.execute(
            "SELECT question, answer FROM turn WHERE conversation_id = ? AND customer_id = ? ORDER BY id DESC LIMIT ?", (conversation, customer_id, limit)).fetchall()
        return [Turn(question, answer) for question, answer in rows[::-1]]

    def questions_before_latest(self, conversation: str, customer_id: str, limit: int) -> list[str]:
        rows = self.connection.execute(
            "SELECT question FROM turn WHERE conversation_id = ? AND customer_id = ? ORDER BY id DESC LIMIT -1 OFFSET ?", (conversation, customer_id, limit)).fetchall()
        return [question for (question,) in rows[::-1]]

    def delete_customer(self, customer_id: str) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM turn WHERE customer_id = ?", (customer_id,))
