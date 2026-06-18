from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


@dataclass
class AgentResponse:
    """Internal result returned by every agent's handle()."""

    agent_name: str
    messages: List[dict]
    content: str = ""
    sources: Optional[List[str]] = None


class OpenAIMessage(BaseModel):
    role: str = Field(..., description="user | assistant | system")
    content: str = Field(..., description="message text")


class ChatCompletionRequest(BaseModel):
    """OpenAI-compatible chat completion request."""

    model: str = Field(default="default", description="accepted but ignored for routing")
    messages: List[OpenAIMessage] = Field(..., min_length=1)
    stream: bool = Field(default=False)
    temperature: float = Field(default=0.7)


class HealthCheckResponse(BaseModel):
    status: str = Field(..., description="healthy/degraded/unhealthy")
    databricks_connection: bool = Field(
        ..., description="Whether Databricks connectivity works"
    )
    timestamp: datetime = Field(default_factory=datetime.now)
    version: str = Field(default="2.0.0")
