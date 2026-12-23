"""What the API accepts and returns."""
from pydantic import BaseModel, ConfigDict, Field


class ManagerMessage(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class Approval(BaseModel):
    version: int = Field(ge=1, description="The exact version that was reviewed")


class FromDomain(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BriefView(FromDomain):
    goal: str
    segment: str
    discount: int
    must_include: list[str]
    must_leave_out: list[str]


class DraftView(FromDomain):
    version: int
    products: list[str]
    discount: int
    segment: str
    audience: int
    message_ar: str
    message_en: str
    status: str


class CampaignView(FromDomain):
    id: str
    category: str
    brief: BriefView
    draft: DraftView | None


class AgentReply(BaseModel):
    reply: str
    tools_used: list[str]
    campaign: CampaignView
