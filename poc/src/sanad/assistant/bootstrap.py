"""Composition root: the only file that connects this service's adapters to its use cases."""
from pathlib import Path

from ..shared.config import Settings
from ..shared.llm.factory import model_factory
from ..shared.llm.gateway import LLMGateway
from ..shared.persistence.database import Database
from .adapters.persistence.conversation_repository import SqlConversationRepository
from .adapters.persistence.turn_repository import SqlTurnRepository
from .adapters.ranking.coverage import CoverageReranker
from .adapters.ranking.model import ModelReranker
from .adapters.tools.demo_orders import DemoOrders
from .adapters.vector.qdrant_index import QdrantIndex
from .services.assistant_service import AssistantService
from .services.ingestion_service import IngestionService
from .services.memory_service import MemoryService
from .services.retrieval_service import RetrievalService


MIGRATIONS = Path(__file__).parent / "adapters" / "persistence" / "migrations"


def build_assistant(settings: Settings) -> AssistantService:
    models, index = model_factory(settings), QdrantIndex(settings.qdrant_url)
    database = Database(settings.assistant_database, MIGRATIONS)
    embedder, gateway = models.embedder(), LLMGateway(models.chat_hosts())
    reranker = ModelReranker(gateway, backup=CoverageReranker()) if gateway.hosts else CoverageReranker()
    IngestionService(embedder, index).run([p.read_text(encoding="utf-8") for p in sorted(settings.policies.glob("*.md"))])
    return AssistantService(
        retrieve=RetrievalService(embedder, index, reranker),
        orders=DemoOrders(),
        memory=MemoryService(SqlConversationRepository(database), SqlTurnRepository(database)),
        gateway=gateway,
    )
