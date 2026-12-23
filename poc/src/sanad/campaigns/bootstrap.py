"""Composition root: the only file that connects this service's adapters to its use cases."""
from ..shared.config import Settings
from ..shared.llm.factory import model_factory
from ..shared.llm.gateway import LLMGateway
from .adapters.demo_data import DemoAudience, DemoCatalogue, DemoManagers
from .adapters.offline_planner import OfflinePlanner
from .adapters.session_repository import SqlSessionRepository
from .application.agent import CampaignAgent
from .application.release import ReleaseCampaign
from .application.tools import build_toolbox


def build_campaigns(settings: Settings) -> tuple[CampaignAgent, ReleaseCampaign]:
    sessions = SqlSessionRepository(settings.campaigns_database)
    gateway = LLMGateway(model_factory(settings).chat_hosts() or [OfflinePlanner()])
    return CampaignAgent(gateway, build_toolbox(DemoCatalogue(), DemoAudience()), sessions, DemoManagers()), ReleaseCampaign(sessions)
