"""Composition root: the only file that connects this service's adapters to its services."""
import json
from dataclasses import dataclass
from pathlib import Path

from ..shared.config import Settings
from ..shared.dates import today_in_riyadh
from ..shared.llm.factory import model_factory
from ..shared.llm.gateway import LLMGateway
from ..shared.persistence.database import Database
from .adapters.persistence.conversation_repository import SqlConversationRepository
from .adapters.persistence.ingestion_run_repository import SqlIngestionRunRepository
from .adapters.persistence.turn_repository import SqlTurnRepository
from .adapters.policy_folder import PolicyFolder
from .adapters.ranking.coverage import CoverageReranker
from .adapters.ranking.model import ModelReranker
from .adapters.tools.demo_orders import DemoOrders
from .adapters.vector.qdrant_index import QdrantIndex
from .domain.models import IndexCheck
from .services.assistant_service import AssistantService
from .services.ingestion_service import IngestionService
from .services.intent_router import IntentRouter
from .services.memory_service import MemoryService
from .services.policy_status_service import PolicyStatusService
from .services.retrieval_service import RetrievalService

MIGRATIONS = Path(__file__).parent / "adapters" / "persistence" / "migrations"


@dataclass(frozen=True)
class AssistantServices:
    assistant: AssistantService
    ingestion: IngestionService
    policies: PolicyStatusService


def build_services(settings: Settings) -> AssistantServices:
    models, index = model_factory(settings), QdrantIndex(settings.qdrant_url)
    database = Database(settings.assistant_database, MIGRATIONS)
    embedder, gateway, runs = models.embedder(), LLMGateway(models.chat_hosts()), SqlIngestionRunRepository(database)
    reranker = ModelReranker(gateway, backup=CoverageReranker()) if gateway.hosts else CoverageReranker()
    checks = [IndexCheck(**check) for check in json.loads((settings.policies.parent / "index_checks.json").read_text(encoding="utf-8"))]
    return AssistantServices(
        AssistantService(
            router=IntentRouter(gateway),
            retrieve=RetrievalService(embedder, index, reranker, settings.minimum_relevance),
            orders=DemoOrders(),
            memory=MemoryService(SqlConversationRepository(database), SqlTurnRepository(database)),
            gateway=gateway),
        # The gate uses the simple re-ranker, so testing an index never competes with customers for the chat model.
        IngestionService(PolicyFolder(settings.policies), embedder, index, RetrievalService(embedder, index, CoverageReranker(), settings.minimum_relevance), runs, checks),
        PolicyStatusService(index, runs))


def build_assistant(settings: Settings) -> AssistantService:
    return with_policies(build_services(settings), settings).assistant


def with_policies(services: AssistantServices, settings: Settings) -> AssistantServices:
    """Without a Qdrant server there is no separate worker, so load the policies here."""
    if settings.qdrant_url == ":memory:":
        services.ingestion.run_if_changed(today_in_riyadh())
    return services
