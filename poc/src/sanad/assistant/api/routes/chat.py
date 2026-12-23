from typing import Annotated

from fastapi import APIRouter, Depends, Request

from ....shared.security.tokens import CUSTOMER, Identity
from ....shared.web.access import require
from ..schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["chat"])


@router.post("/chat")
def chat(body: ChatRequest, request: Request, customer: Annotated[Identity, Depends(require(CUSTOMER))]) -> ChatResponse:
    return request.app.state.chat.reply(body, customer.id)
