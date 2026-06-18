from agents.base_agent import BaseAgent
from models import AgentResponse


class VibeChatAgent(BaseAgent):
    SYSTEM_PROMPT = (
        "You are a friendly, helpful assistant. Be conversational and engaging."
    )

    async def handle(
        self,
        prompt: str,
        history: list[dict],
        stream: bool = False,
    ) -> AgentResponse:
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            *history,
            {"role": "user", "content": prompt},
        ]
        content = ""
        if not stream:
            content = await self.client.send_message(messages, stream=False)

        return AgentResponse(
            agent_name="VibeChatAgent",
            messages=messages,
            content=content,
        )
