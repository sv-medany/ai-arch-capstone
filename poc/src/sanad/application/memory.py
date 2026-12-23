"""Hybrid compaction: store every turn, send little."""
from ..domain.models import Memory
from ..domain.ports import ConversationRepository, TurnRepository


class ConversationMemory:
    def __init__(self, conversations: ConversationRepository, turns: TurnRepository, recent: int = 4, summary_limit: int = 1200):
        self.conversations, self.turns, self.recent, self.summary_limit = conversations, turns, recent, summary_limit

    def recall(self, conversation: str, customer_id: str) -> Memory:
        pinned, summary = self.conversations.get(conversation, customer_id)
        return Memory(pinned, summary, self.turns.latest(conversation, customer_id, self.recent))

    def remember(self, conversation: str, customer_id: str, question: str, answer: str, pinned: dict) -> None:
        self.turns.add(conversation, customer_id, question, answer)
        older = self.turns.questions_before_latest(conversation, customer_id, self.recent)
        summary = "The customer asked earlier: " + "; ".join(older) if older else ""
        self.conversations.save(conversation, customer_id, pinned, summary[-self.summary_limit:])

    def forget(self, customer_id: str) -> None:
        """A deletion request removes turns, summaries and pinned facts."""
        self.turns.delete_customer(customer_id)
        self.conversations.delete_customer(customer_id)
