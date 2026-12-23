"""Human release steps. No model runs here, and the agent can't call them."""
from ..domain.models import Session
from ..domain.ports import SessionRepository
from ..domain.rules import NotAllowed, approve_as_lead, approve_as_manager


class ReleaseCampaign:
    def __init__(self, sessions: SessionRepository):
        self.sessions = sessions

    def approve_as_manager(self, session_id: str, manager_id: str, version: int) -> Session:
        session = self._get(session_id)
        if session.manager_id != manager_id:
            raise NotAllowed("Campaign not found")
        session.draft.status = approve_as_manager(session.draft, version)
        return self._save(session)

    def approve_as_lead(self, session_id: str, version: int) -> Session:
        session = self._get(session_id)
        session.draft.status = approve_as_lead(session.draft, version)
        return self._save(session)

    def _get(self, session_id: str) -> Session:
        session = self.sessions.get(session_id)
        if session is None or session.draft is None:
            raise NotAllowed("Campaign not found" if session is None else "There is no draft to approve")
        return session

    def _save(self, session: Session) -> Session:
        self.sessions.save(session)
        return session
