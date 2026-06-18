import logging

from agents.base_agent import BaseAgent
from models import AgentResponse

logger = logging.getLogger(__name__)

TOP_K = 5


class PolicyAgent(BaseAgent):
    SYSTEM_TEMPLATE = (
        "You are a company policy assistant. Answer using only the context below.\n"
        "If the answer is not in the context, say you don't know.\n\n"
        "Context:\n{context}"
    )

    async def handle(
        self,
        prompt: str,
        history: list[dict],
        stream: bool = False,
    ) -> AgentResponse:
        context = ""
        sources: list[str] = []
        agent_name = "PolicyAgent"
        try:
            vector = await self.client.embed(prompt)
            chunks = await self.client.vector_search(vector, top_k=TOP_K)
            context = "\n---\n".join(chunk["content"] for chunk in chunks)
            sources = [chunk["source"] for chunk in chunks]
        except Exception as exc:  # noqa: BLE001
            agent_name = "PolicyAgent (no context)"
            logger.error("PolicyAgent retrieval failed: %s", exc)

        messages = [
            {
                "role": "system",
                "content": self.SYSTEM_TEMPLATE.format(context=context),
            },
            *history,
            {"role": "user", "content": prompt},
        ]
        content = ""
        if not stream:
            content = await self.client.send_message(messages, stream=False)

        return AgentResponse(
            agent_name=agent_name,
            messages=messages,
            content=content,
            sources=sources,
        )
