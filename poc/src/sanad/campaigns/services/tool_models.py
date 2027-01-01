"""Data classes for the agent's tools: what a tool may see, what it accepts and what it returns."""
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from ..domain.models import Brief, Draft


@dataclass
class ToolContext:
    """Everything a tool may see. It comes from the campaign, never from the model."""
    manager_id: str
    category: str
    brief: Brief
    draft: Draft | None


class ToolError(StrEnum):
    """Why a tool didn't do it. The model and the logs see the same code."""
    INVALID_INPUT = "invalid_input"
    NOT_FOUND = "not_found"
    NOT_ALLOWED = "not_allowed"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class ToolResult:
    text: str
    error: ToolError | None = None

    @property
    def for_model(self) -> str:
        return f"{self.text} (error: {self.error})" if self.error else self.text


class ToolInput(BaseModel):
    """Checks what the model sent. Unknown fields are rejected."""
    model_config = ConfigDict(extra="forbid")


class UpdateBriefInput(ToolInput):
    goal: str | None = None
    segment: str | None = None
    discount: int | None = Field(default=None, ge=0, le=70, description="Percent off")
    must_include: list[str] | None = Field(default=None, description="Product codes. Replaces the old list")
    must_leave_out: list[str] | None = Field(default=None, description="Product codes. Replaces the old list")


class FindProductsInput(ToolInput):
    words: str = Field(default="", description="Leave empty to list everything")


class CountAudienceInput(ToolInput):
    segment: str


class SaveDraftInput(ToolInput):
    products: list[str]
    message_ar: str = Field(min_length=1)
    message_en: str = Field(min_length=1)
