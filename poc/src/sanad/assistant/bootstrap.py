"""Composition root: the only file that connects this service's adapters to its use cases."""
from ..shared.config import Settings
from ..shared.llm.factory import model_factory
from ..shared.llm.gateway import LLMGateway
from .adapters.persistence.conversation_repository import SqlConversationRepository
from .adapters.persistence.database import connect
from .adapters.persistence.turn_repository import SqlTurnRepository
from .adapters.ranking.coverage import CoverageReranker
from .adapters.ranking.model import ModelReranker
from .adapters.tools.demo_orders import DemoOrders
from .adapters.vector.qdrant_index import QdrantIndex
from .application.assistant import Assistant
from .application.ingestion import IngestPolicies
from .application.memory import ConversationMemory
from .application.retrieval import Retrieve


def build_assistant(settings: Settings) -> Assistant:
    models, index, database = model_factory(settings), QdrantIndex(), connect(settings.assistant_database)
    embedder, gateway = models.embedder(), LLMGateway(models.chat_hosts())
    reranker = ModelReranker(gateway, backup=CoverageReranker()) if gateway.hosts else CoverageReranker()
    IngestPolicies(embedder, index).run([p.read_text(encoding="utf-8") for p in sorted(settings.policies.glob("*.md"))])
    return Assistant(
        retrieve=Retrieve(embedder, index, reranker),
        orders=DemoOrders(),
        memory=ConversationMemory(SqlConversationRepository(database), SqlTurnRepository(database)),
        gateway=gateway,
    )
