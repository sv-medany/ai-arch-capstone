"""What the API accepts and returns."""
from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    conversation: str = Field(default="main", min_length=1, max_length=64)


class TraceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question: str
    roads: list[str]
    confidence: float | None
    decided_by: str | None
    query: str | None
    policy_date: str | None
    sources: list[str]
    scores: list[float]
    deadlines: list[str]
    model: str | None
    problems: list[str]
    ms: int


class ChatResponse(BaseModel):
    answer: str
    trace: TraceView


class IngestionRunView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: str
    clauses: int
    embedded: int
    seconds: float
    note: str


class PolicyStatusView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    live: dict[str, int]
    runs: list[IngestionRunView]
