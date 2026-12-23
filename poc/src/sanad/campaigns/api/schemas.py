from pydantic import BaseModel, Field


class ManagerMessage(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class Approval(BaseModel):
    version: int = Field(ge=1, description="The exact version that was reviewed")


class CampaignView(BaseModel):
    id: str
    category: str
    brief: dict
    draft: dict | None


class AgentReply(BaseModel):
    reply: str
    tools_used: list[str]
    campaign: CampaignView
