from typing import Annotated

from fastapi import APIRouter, Depends, Request

from ....shared.security.tokens import CATEGORY_MANAGER, MARKETING_LEAD, Identity
from ....shared.web.access import require
from ..schemas import AgentReply, Approval, CampaignView, ManagerMessage

router = APIRouter(prefix="/campaigns", tags=["campaigns"])
Manager = Annotated[Identity, Depends(require(CATEGORY_MANAGER))]
Lead = Annotated[Identity, Depends(require(MARKETING_LEAD))]


@router.post("", status_code=201)
def start(request: Request, manager: Manager) -> CampaignView:
    return request.app.state.campaigns.start(manager.id)


@router.get("/{session_id}")
def show(session_id: str, request: Request, manager: Manager) -> CampaignView:
    return request.app.state.campaigns.show(session_id, manager.id)


@router.post("/{session_id}/messages")
def message(session_id: str, body: ManagerMessage, request: Request, manager: Manager) -> AgentReply:
    return request.app.state.campaigns.message(session_id, manager.id, body)


@router.post("/{session_id}/approval")
def approve(session_id: str, body: Approval, request: Request, manager: Manager) -> CampaignView:
    return request.app.state.campaigns.approve_as_manager(session_id, manager.id, body)


@router.post("/{session_id}/lead-approval")
def approve_as_lead(session_id: str, body: Approval, request: Request, _lead: Lead) -> CampaignView:
    return request.app.state.campaigns.approve_as_lead(session_id, body)
