"""What the API accepts and returns."""
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation: str = Field(default="main", min_length=1, max_length=64)


class ChatResponse(BaseModel):
    answer: str
    trace: dict


class TokenResponse(BaseModel):
    token: str
