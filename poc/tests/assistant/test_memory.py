import pytest

from sanad.assistant.adapters.persistence.conversation_repository import SqlConversationRepository
from sanad.assistant.adapters.persistence.database import connect
from sanad.assistant.adapters.persistence.turn_repository import SqlTurnRepository
from sanad.assistant.application.memory import ConversationMemory


@pytest.fixture()
def memory():
    database = connect()
    return ConversationMemory(SqlConversationRepository(database), SqlTurnRepository(database), recent=2)


def fill(memory, turns=5):
    for n in range(turns):
        memory.remember("chat", "c1", f"question {n}", "answer", {"order_id": "1042"})


def test_old_turns_are_summarized_and_recent_ones_kept(memory):
    fill(memory)
    recalled = memory.recall("chat", "c1")
    assert [q for q, _ in recalled.recent] == ["question 3", "question 4"]
    assert "question 0" in recalled.summary and "question 3" not in recalled.summary
    assert recalled.pinned == {"order_id": "1042"}


def test_customers_never_share_a_conversation(memory):
    fill(memory)
    assert memory.recall("chat", "c2") == type(memory.recall("chat", "c2"))()


def test_deletion_removes_everything(memory):
    fill(memory)
    memory.forget("c1")
    recalled = memory.recall("chat", "c1")
    assert (recalled.pinned, recalled.summary, recalled.recent) == ({}, "", [])
