from dataclasses import asdict

from ...application.agent import CampaignAgent
from ...application.release import ReleaseCampaign
from ...domain.models import Session
from ..schemas import AgentReply, Approval, CampaignView, ManagerMessage


class CampaignController:
    def __init__(self, agent: CampaignAgent, release: ReleaseCampaign):
        self.agent, self.release = agent, release

    def start(self, manager_id: str) -> CampaignView:
        return self._view(self.agent.start(manager_id))

    def show(self, session_id: str, manager_id: str) -> CampaignView:
        return self._view(self.agent.open(session_id, manager_id))

    def message(self, session_id: str, manager_id: str, body: ManagerMessage) -> AgentReply:
        reply, session, used = self.agent.turn(session_id, manager_id, body.message)
        return AgentReply(reply=reply, tools_used=used, campaign=self._view(session))

    def approve_as_manager(self, session_id: str, manager_id: str, body: Approval) -> CampaignView:
        return self._view(self.release.approve_as_manager(session_id, manager_id, body.version))

    def approve_as_lead(self, session_id: str, body: Approval) -> CampaignView:
        return self._view(self.release.approve_as_lead(session_id, body.version))

    @staticmethod
    def _view(session: Session) -> CampaignView:
        return CampaignView(id=session.id, category=session.category, brief=asdict(session.brief), draft=asdict(session.draft) if session.draft else None)
