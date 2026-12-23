from typing import Annotated

from fastapi import APIRouter, Depends, Request

from ..dependencies import current_customer
from ..schemas import ChatRequest, ChatResponse

router = APIRouter(tags=["chat"])


@router.post("/chat")
def chat(body: ChatRequest, request: Request, customer_id: Annotated[str, Depends(current_customer)]) -> ChatResponse:
    return request.app.state.chat.reply(body, customer_id)
