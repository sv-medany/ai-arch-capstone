from datetime import date

from ...application.assistant import Assistant
from ..schemas import ChatRequest, ChatResponse


class ChatController:
    def __init__(self, assistant: Assistant):
        self.assistant = assistant

    def reply(self, request: ChatRequest, customer_id: str) -> ChatResponse:
        reply = self.assistant.chat(request.message, customer_id=customer_id, conversation=request.conversation, today=date.today().isoformat())
        return ChatResponse(answer=reply.answer, trace=reply.trace)
