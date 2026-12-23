from datetime import date

from ...application.assistant import Assistant
from ...domain.models import ChatContext
from ..schemas import ChatRequest, ChatResponse, TraceView


class ChatController:
    def __init__(self, assistant: Assistant):
        self.assistant = assistant

    def reply(self, request: ChatRequest, customer_id: str) -> ChatResponse:
        reply = self.assistant.chat(request.message, ChatContext(customer_id, request.conversation, date.today().isoformat()))
        return ChatResponse(answer=reply.answer, trace=TraceView.model_validate(reply.trace))
