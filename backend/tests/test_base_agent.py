import pytest

from agents.base_agent import BaseAgent
from models import AgentResponse


def test_cannot_instantiate_abstract():
    with pytest.raises(TypeError):
        BaseAgent(client=object())


@pytest.mark.asyncio
async def test_concrete_subclass_stores_client_and_handles_prompt():
    class Dummy(BaseAgent):
        async def handle(self, prompt, history, stream=False):
            return AgentResponse(
                agent_name="Dummy",
                messages=[{"role": "user", "content": prompt}],
            )

    agent = Dummy(client="fake-client")

    assert agent.client == "fake-client"
    response = await agent.handle("hi", [])
    assert response.agent_name == "Dummy"
