from unittest.mock import AsyncMock

import pytest

from agents.hub_agent import CLASSIFY_PROMPT, HubAgent


def _client_classifying(label):
    client = AsyncMock()
    client.send_message = AsyncMock(return_value=label)
    return client


@pytest.mark.asyncio
async def test_classify_accepts_exact_policy_label():
    client = _client_classifying("policy")
    hub = HubAgent(client)

    result = await hub.classify("what is the leave policy?")

    assert result == "policy"
    client.send_message.assert_awaited_once_with(
        [
            {"role": "system", "content": CLASSIFY_PROMPT},
            {
                "role": "user",
                "content": "what is the leave policy?",
            },
        ],
        stream=False,
    )


@pytest.mark.asyncio
async def test_classify_normalizes_whitespace_and_case():
    hub = HubAgent(_client_classifying("  POLICY\n"))

    assert await hub.classify("question") == "policy"


@pytest.mark.asyncio
@pytest.mark.parametrize("label", ["chat", "banana", "policy.", "", None])
async def test_classify_defaults_to_chat_for_any_non_policy_label(label):
    hub = HubAgent(_client_classifying(label))

    assert await hub.classify("hello") == "chat"


@pytest.mark.asyncio
async def test_classify_defaults_to_chat_on_llm_failure():
    client = AsyncMock()
    client.send_message = AsyncMock(side_effect=RuntimeError("LLM down"))
    hub = HubAgent(client)

    assert await hub.classify("hello") == "chat"


@pytest.mark.asyncio
async def test_handle_delegates_to_policy_with_original_arguments():
    hub = HubAgent(_client_classifying("policy"))
    hub.policy.handle = AsyncMock(return_value="POLICY_RESULT")
    hub.vibe.handle = AsyncMock(return_value="CHAT_RESULT")
    history = [{"role": "user", "content": "earlier"}]

    result = await hub.handle("vacation?", history, stream=True)

    assert result == "POLICY_RESULT"
    hub.policy.handle.assert_awaited_once_with("vacation?", history, True)
    hub.vibe.handle.assert_not_called()


@pytest.mark.asyncio
async def test_handle_delegates_to_chat():
    hub = HubAgent(_client_classifying("chat"))
    hub.policy.handle = AsyncMock(return_value="POLICY_RESULT")
    hub.vibe.handle = AsyncMock(return_value="CHAT_RESULT")

    result = await hub.handle("hello", [], stream=False)

    assert result == "CHAT_RESULT"
    hub.vibe.handle.assert_awaited_once_with("hello", [], False)
    hub.policy.handle.assert_not_called()
