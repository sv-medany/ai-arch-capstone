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
        reply = self.agent.turn(session_id, manager_id, body.message)
        return AgentReply(reply=reply.text, tools_used=reply.tools_used, campaign=self._view(reply.session))

    def approve_as_manager(self, session_id: str, manager_id: str, body: Approval) -> CampaignView:
        return self._view(self.release.approve_as_manager(session_id, manager_id, body.version))

    def approve_as_lead(self, session_id: str, body: Approval) -> CampaignView:
        return self._view(self.release.approve_as_lead(session_id, body.version))

    @staticmethod
    def _view(session: Session) -> CampaignView:
        return CampaignView.model_validate(session)
