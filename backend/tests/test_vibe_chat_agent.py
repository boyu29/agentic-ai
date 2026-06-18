from unittest.mock import AsyncMock

import pytest

from agents.vibe_chat_agent import VibeChatAgent


@pytest.mark.asyncio
async def test_non_streaming_builds_messages_and_fills_content():
    client = AsyncMock()
    client.send_message = AsyncMock(return_value="Hey friend!")
    agent = VibeChatAgent(client)
    history = [{"role": "user", "content": "earlier"}]

    response = await agent.handle("hello", history, stream=False)

    assert response.agent_name == "VibeChatAgent"
    assert response.content == "Hey friend!"
    assert response.messages[0]["role"] == "system"
    assert "friendly" in response.messages[0]["content"].lower()
    assert response.messages[1] == history[0]
    assert response.messages[-1] == {"role": "user", "content": "hello"}
    client.send_message.assert_awaited_once_with(response.messages, stream=False)


@pytest.mark.asyncio
async def test_streaming_builds_messages_without_generating():
    client = AsyncMock()
    client.send_message = AsyncMock()
    agent = VibeChatAgent(client)

    response = await agent.handle("hello", [], stream=True)

    assert response.content == ""
    assert response.messages[-1] == {"role": "user", "content": "hello"}
    client.send_message.assert_not_called()
