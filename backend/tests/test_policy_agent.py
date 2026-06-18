from unittest.mock import AsyncMock

import pytest

from agents.policy_agent import PolicyAgent


@pytest.mark.asyncio
async def test_non_streaming_retrieves_context_sources_and_generates():
    client = AsyncMock()
    client.embed = AsyncMock(return_value=[0.1, 0.2])
    client.vector_search = AsyncMock(
        return_value=[
            {"content": "PTO is 15 days", "source": "pto.txt"},
            {"content": "Sick leave is 10 days", "source": "leave.txt"},
        ]
    )
    client.send_message = AsyncMock(return_value="You get 15 days.")
    agent = PolicyAgent(client)
    history = [{"role": "assistant", "content": "What would you like to know?"}]

    response = await agent.handle("vacation policy?", history, stream=False)

    assert response.agent_name == "PolicyAgent"
    assert response.content == "You get 15 days."
    assert response.sources == ["pto.txt", "leave.txt"]
    assert "PTO is 15 days" in response.messages[0]["content"]
    assert "Sick leave is 10 days" in response.messages[0]["content"]
    assert response.messages[1] == history[0]
    assert response.messages[-1] == {
        "role": "user",
        "content": "vacation policy?",
    }
    client.embed.assert_awaited_once_with("vacation policy?")
    client.vector_search.assert_awaited_once_with([0.1, 0.2], top_k=5)
    client.send_message.assert_awaited_once_with(response.messages, stream=False)


@pytest.mark.asyncio
async def test_streaming_retrieves_context_without_generating():
    client = AsyncMock()
    client.embed = AsyncMock(return_value=[0.1])
    client.vector_search = AsyncMock(
        return_value=[{"content": "Policy context", "source": "policy.txt"}]
    )
    client.send_message = AsyncMock()
    agent = PolicyAgent(client)

    response = await agent.handle("question", [], stream=True)

    assert response.content == ""
    assert response.sources == ["policy.txt"]
    assert "Policy context" in response.messages[0]["content"]
    client.send_message.assert_not_called()


@pytest.mark.asyncio
async def test_retrieval_failure_falls_back_and_still_generates_non_streaming():
    client = AsyncMock()
    client.embed = AsyncMock(side_effect=RuntimeError("vector search down"))
    client.send_message = AsyncMock(return_value="I don't have context.")
    agent = PolicyAgent(client)

    response = await agent.handle("question", [], stream=False)

    assert response.agent_name == "PolicyAgent (no context)"
    assert response.sources == []
    assert response.content == "I don't have context."
    assert response.messages[0]["content"].endswith("Context:\n")
    client.send_message.assert_awaited_once_with(response.messages, stream=False)
