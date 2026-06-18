from abc import ABC, abstractmethod

from models import AgentResponse


class BaseAgent(ABC):
    """Base class for agents that build their own resolved message context."""

    def __init__(self, client):
        self.client = client

    @abstractmethod
    async def handle(
        self,
        prompt: str,
        history: list[dict],
        stream: bool = False,
    ) -> AgentResponse:
        """Build messages and generate content only for non-streaming calls."""
        ...
