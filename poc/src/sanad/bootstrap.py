"""Composition root: the only file that connects adapters to use cases."""
from .adapters.llm.factory import model_factory
from .adapters.persistence.conversation_repository import SqlConversationRepository
from .adapters.persistence.database import connect
from .adapters.persistence.turn_repository import SqlTurnRepository
from .adapters.tools.demo_orders import DemoOrders
from .adapters.vector.qdrant_index import QdrantIndex
from .application.assistant import Assistant
from .application.gateway import LLMGateway
from .application.ingestion import IngestPolicies
from .application.memory import ConversationMemory
from .application.retrieval import Retrieve
from .config import Settings


def build_assistant(settings: Settings) -> Assistant:
    models, index, database = model_factory(settings), QdrantIndex(), connect(settings.database)
    embedder = models.embedder()
    IngestPolicies(embedder, index).run([p.read_text(encoding="utf-8") for p in sorted(settings.policies.glob("*.md"))])
    return Assistant(
        retrieve=Retrieve(embedder, index, models.reranker()),
        orders=DemoOrders(),
        memory=ConversationMemory(SqlConversationRepository(database), SqlTurnRepository(database)),
        gateway=LLMGateway(models.chat_hosts()),
    )
