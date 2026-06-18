from unittest.mock import AsyncMock, MagicMock

import pytest

from databricks_client import DatabricksClient


@pytest.mark.asyncio
async def test_send_message_non_streaming_returns_text():
    client = DatabricksClient()
    fake_completion = MagicMock()
    fake_completion.choices = [
        MagicMock(message=MagicMock(content="Hello there"))
    ]
    client.llm.chat.completions.create = AsyncMock(return_value=fake_completion)

    out = await client.send_message(
        [{"role": "user", "content": "hi"}],
        stream=False,
    )
    assert out == "Hello there"
    # ignores request model, uses configured endpoint
    _, kwargs = client.llm.chat.completions.create.call_args
    assert kwargs["model"] == client.settings.databricks_llm_endpoint
    assert kwargs["stream"] is False


@pytest.mark.asyncio
async def test_send_message_streaming_yields_tokens():
    client = DatabricksClient()

    async def fake_stream():
        for tok in ["Hel", "lo"]:
            chunk = MagicMock()
            chunk.choices = [MagicMock(delta=MagicMock(content=tok))]
            yield chunk

    client.llm.chat.completions.create = AsyncMock(return_value=fake_stream())

    gen = await client.send_message(
        [{"role": "user", "content": "hi"}],
        stream=True,
    )
    collected = [tok async for tok in gen]
    assert collected == ["Hel", "lo"]


@pytest.mark.asyncio
async def test_health_check_caches(monkeypatch):
    client = DatabricksClient()
    client.send_message = AsyncMock(return_value="ok")
    assert await client.health_check() is True
    # second call uses cache, send_message not called again
    client.send_message.reset_mock()
    assert await client.health_check() is True
    client.send_message.assert_not_called()
