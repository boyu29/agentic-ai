import logging

from agents.base_agent import BaseAgent
from agents.policy_agent import PolicyAgent
from agents.vibe_chat_agent import VibeChatAgent
from models import AgentResponse

logger = logging.getLogger(__name__)

CLASSIFY_PROMPT = (
    "You are a router. Classify the following user message as exactly one of:\n"
    '- "policy": questions about company rules, HR, benefits, leave, procedures, '
    "compliance\n"
    '- "chat": everything else\n'
    "Reply with only the label, nothing else."
)


class HubAgent(BaseAgent):
    def __init__(self, client):
        super().__init__(client)
        self.vibe = VibeChatAgent(client)
        self.policy = PolicyAgent(client)

    async def classify(self, prompt: str) -> str:
        messages = [
            {"role": "system", "content": CLASSIFY_PROMPT},
            {"role": "user", "content": prompt},
        ]
        try:
            raw_label = await self.client.send_message(messages, stream=False)
            label = (raw_label or "").strip().lower()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Classification failed, defaulting to chat: %s", exc)
            return "chat"

        if label != "policy":
            logger.info("Classifier returned %r, routing as chat", label)
            return "chat"
        return "policy"

    async def handle(
        self,
        prompt: str,
        history: list[dict],
        stream: bool = False,
    ) -> AgentResponse:
        label = await self.classify(prompt)
        agent = self.policy if label == "policy" else self.vibe
        return await agent.handle(prompt, history, stream)
