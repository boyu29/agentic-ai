import json
import types
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
import pytest_asyncio
from fastapi import HTTPException

from models import AgentResponse, ChatCompletionRequest

import main as main_module


@pytest_asyncio.fixture
async def client():
    transport = httpx.ASGITransport(
        app=main_module.app,
        raise_app_exceptions=False,
    )
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as test_client:
        yield test_client


def configure_endpoint(
    monkeypatch,
    *,
    agent_response,
    stream_tokens=(),
    model="configured-databricks-endpoint",
):
    hub = types.SimpleNamespace(
        handle=AsyncMock(return_value=agent_response),
    )

    async def token_stream():
        for token in stream_tokens:
            yield token

    databricks = types.SimpleNamespace(
        send_message=AsyncMock(return_value=token_stream()),
        health_check=AsyncMock(return_value=True),
    )
    monkeypatch.setattr(main_module, "hub_agent", hub, raising=False)
    monkeypatch.setattr(
        main_module,
        "databricks_client",
        databricks,
        raising=False,
    )
    monkeypatch.setattr(
        main_module.settings,
        "databricks_llm_endpoint",
        model,
    )
    return hub, databricks


def test_split_messages_is_public_and_excludes_system_history():
    request = ChatCompletionRequest(
        messages=[
            {"role": "system", "content": "caller system prompt"},
            {"role": "user", "content": "earlier question"},
            {"role": "assistant", "content": "earlier answer"},
            {"role": "user", "content": "latest question"},
        ]
    )

    prompt, history = main_module.split_messages(request.messages)

    assert prompt == "latest question"
    assert history == [
        {"role": "user", "content": "earlier question"},
        {"role": "assistant", "content": "earlier answer"},
    ]


def test_build_completion_json_is_public_and_uses_actual_model(monkeypatch):
    monkeypatch.setattr(
        main_module.settings,
        "databricks_llm_endpoint",
        "configured-databricks-endpoint",
    )

    body = main_module.build_completion_json(
        AgentResponse(
            agent_name="PolicyAgent",
            messages=[{"role": "user", "content": "question"}],
            content="answer",
            sources=["policy.pdf"],
        )
    )

    assert body["object"] == "chat.completion"
    assert body["model"] == "configured-databricks-endpoint"
    assert body["agent_name"] == "PolicyAgent"
    assert body["sources"] == ["policy.pdf"]
    assert body["choices"][0]["message"]["content"] == "answer"
    assert body["choices"][0]["finish_reason"] == "stop"


def test_build_completion_json_omits_empty_sources():
    body = main_module.build_completion_json(
        AgentResponse(
            agent_name="PolicyAgent",
            messages=[{"role": "user", "content": "question"}],
            content="answer without retrieved context",
            sources=[],
        )
    )

    assert "sources" not in body


@pytest.mark.asyncio
async def test_stream_completion_is_public_and_uses_response_messages(
    monkeypatch,
):
    resolved_messages = [
        {"role": "system", "content": "agent-owned context"},
        {"role": "user", "content": "question"},
    ]

    async def token_stream():
        yield "answer"

    databricks = types.SimpleNamespace(
        send_message=AsyncMock(return_value=token_stream()),
    )
    monkeypatch.setattr(main_module, "databricks_client", databricks)

    chunks = [
        chunk
        async for chunk in main_module.stream_completion(
            AgentResponse(
                agent_name="PolicyAgent",
                messages=resolved_messages,
                sources=["policy.pdf"],
            )
        )
    ]

    databricks.send_message.assert_awaited_once_with(
        resolved_messages,
        stream=True,
    )
    final_chunk = json.loads(chunks[-2].removeprefix("data: "))
    assert final_chunk["choices"] == [
        {"index": 0, "delta": {}, "finish_reason": "stop"}
    ]
    assert chunks[-1] == "data: [DONE]\n\n"


@pytest.mark.asyncio
async def test_stream_completion_emits_safe_error_when_stream_initialization_fails(
    monkeypatch,
):
    upstream_message = "token secret-token-123 was rejected"

    databricks = types.SimpleNamespace(
        send_message=AsyncMock(side_effect=RuntimeError(upstream_message)),
    )
    monkeypatch.setattr(main_module, "databricks_client", databricks)

    chunks = [
        chunk
        async for chunk in main_module.stream_completion(
            AgentResponse(
                agent_name="PolicyAgent",
                messages=[{"role": "user", "content": "question"}],
            )
        )
    ]

    error_payload = json.loads(chunks[-1].removeprefix("data: "))
    assert error_payload == {
        "error": {"message": "Streaming completion failed"}
    }
    assert upstream_message not in "".join(chunks)
    assert all('"finish_reason":"stop"' not in chunk for chunk in chunks)
    assert "data: [DONE]\n\n" not in chunks


@pytest.mark.asyncio
async def test_stream_completion_emits_safe_error_when_token_iteration_fails(
    monkeypatch,
):
    upstream_message = "workspace secret-token-456 disconnected"

    async def failing_token_stream():
        yield "partial answer"
        raise RuntimeError(upstream_message)

    databricks = types.SimpleNamespace(
        send_message=AsyncMock(return_value=failing_token_stream()),
    )
    monkeypatch.setattr(main_module, "databricks_client", databricks)

    chunks = [
        chunk
        async for chunk in main_module.stream_completion(
            AgentResponse(
                agent_name="PolicyAgent",
                messages=[{"role": "user", "content": "question"}],
            )
        )
    ]

    error_payload = json.loads(chunks[-1].removeprefix("data: "))
    assert error_payload == {
        "error": {"message": "Streaming completion failed"}
    }
    assert any("partial answer" in chunk for chunk in chunks)
    assert upstream_message not in "".join(chunks)
    assert all('"finish_reason":"stop"' not in chunk for chunk in chunks)
    assert "data: [DONE]\n\n" not in chunks


@pytest.mark.asyncio
async def test_stream_completion_omits_empty_sources_from_first_chunk(
    monkeypatch,
):
    async def token_stream():
        if False:
            yield ""

    databricks = types.SimpleNamespace(
        send_message=AsyncMock(return_value=token_stream()),
    )
    monkeypatch.setattr(main_module, "databricks_client", databricks)

    chunks = [
        chunk
        async for chunk in main_module.stream_completion(
            AgentResponse(
                agent_name="PolicyAgent",
                messages=[{"role": "user", "content": "question"}],
                sources=[],
            )
        )
    ]

    first_chunk = json.loads(chunks[0].removeprefix("data: "))
    assert "sources" not in first_chunk


@pytest.mark.asyncio
async def test_non_streaming_completion_uses_last_user_and_actual_model(
    client,
    monkeypatch,
):
    resolved_messages = [
        {"role": "system", "content": "agent-owned system prompt"},
        {"role": "user", "content": "earlier question"},
        {"role": "assistant", "content": "earlier answer"},
        {"role": "user", "content": "latest question"},
    ]
    hub, _ = configure_endpoint(
        monkeypatch,
        agent_response=AgentResponse(
            agent_name="VibeChatAgent",
            messages=resolved_messages,
            content="final answer",
        ),
    )

    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "request-model-is-ignored",
            "messages": [
                {"role": "system", "content": "caller system prompt"},
                {"role": "user", "content": "earlier question"},
                {"role": "assistant", "content": "earlier answer"},
                {"role": "user", "content": "latest question"},
            ],
            "stream": False,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["object"] == "chat.completion"
    assert body["model"] == "configured-databricks-endpoint"
    assert body["agent_name"] == "VibeChatAgent"
    assert body["choices"] == [
        {
            "index": 0,
            "message": {"role": "assistant", "content": "final answer"},
            "finish_reason": "stop",
        }
    ]
    assert "sources" not in body
    hub.handle.assert_awaited_once_with(
        "latest question",
        [
            {"role": "user", "content": "earlier question"},
            {"role": "assistant", "content": "earlier answer"},
        ],
        stream=False,
    )


@pytest.mark.asyncio
async def test_non_streaming_completion_includes_sources_when_present(
    client,
    monkeypatch,
):
    configure_endpoint(
        monkeypatch,
        agent_response=AgentResponse(
            agent_name="PolicyAgent",
            messages=[{"role": "user", "content": "policy question"}],
            content="policy answer",
            sources=["pto.pdf"],
        ),
    )

    response = await client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": "policy question"}],
        },
    )

    assert response.status_code == 200
    assert response.json()["sources"] == ["pto.pdf"]


@pytest.mark.asyncio
async def test_completion_without_user_message_returns_422(client):
    response = await client.post(
        "/v1/chat/completions",
        json={
            "messages": [
                {"role": "system", "content": "system"},
                {"role": "assistant", "content": "assistant"},
            ]
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "At least one user message is required"


@pytest.mark.asyncio
async def test_streaming_completion_uses_resolved_messages_and_sse(
    client,
    monkeypatch,
):
    resolved_messages = [
        {"role": "system", "content": "retrieved policy context"},
        {"role": "assistant", "content": "earlier answer"},
        {"role": "user", "content": "latest policy question"},
    ]
    hub, databricks = configure_endpoint(
        monkeypatch,
        agent_response=AgentResponse(
            agent_name="PolicyAgent",
            messages=resolved_messages,
            sources=["policy.pdf"],
        ),
        stream_tokens=("You get ", "15 days."),
    )

    response = await client.post(
        "/v1/chat/completions",
        json={
            "model": "ignored",
            "messages": [
                {"role": "system", "content": "caller system prompt"},
                {"role": "assistant", "content": "earlier answer"},
                {"role": "user", "content": "latest policy question"},
            ],
            "stream": True,
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    data_lines = [
        line.removeprefix("data: ")
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    first_chunk = json.loads(data_lines[0])
    token_chunks = [json.loads(line) for line in data_lines[1:-2]]
    final_chunk = json.loads(data_lines[-2])

    assert first_chunk["object"] == "chat.completion.chunk"
    assert first_chunk["model"] == "configured-databricks-endpoint"
    assert first_chunk["agent_name"] == "PolicyAgent"
    assert first_chunk["sources"] == ["policy.pdf"]
    assert first_chunk["choices"][0]["delta"] == {
        "role": "assistant",
        "content": "",
    }
    assert [
        chunk["choices"][0]["delta"]["content"] for chunk in token_chunks
    ] == ["You get ", "15 days."]
    assert final_chunk["choices"] == [
        {"index": 0, "delta": {}, "finish_reason": "stop"}
    ]
    assert data_lines[-1] == "[DONE]"
    hub.handle.assert_awaited_once_with(
        "latest policy question",
        [{"role": "assistant", "content": "earlier answer"}],
        stream=True,
    )
    databricks.send_message.assert_awaited_once_with(
        resolved_messages,
        stream=True,
    )


@pytest.mark.asyncio
async def test_streaming_completion_terminates_with_done(client, monkeypatch):
    configure_endpoint(
        monkeypatch,
        agent_response=AgentResponse(
            agent_name="VibeChatAgent",
            messages=[{"role": "user", "content": "hello"}],
        ),
    )

    response = await client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": "hello"}],
            "stream": True,
        },
    )

    assert response.text.endswith("data: [DONE]\n\n")


@pytest.mark.asyncio
async def test_streaming_endpoint_returns_safe_error_without_success_tail(
    client,
    monkeypatch,
):
    upstream_message = "secret-token-789 expired upstream"
    _, databricks = configure_endpoint(
        monkeypatch,
        agent_response=AgentResponse(
            agent_name="VibeChatAgent",
            messages=[{"role": "user", "content": "hello"}],
        ),
    )
    databricks.send_message.side_effect = RuntimeError(upstream_message)

    response = await client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": "hello"}],
            "stream": True,
        },
    )

    data_lines = [
        line.removeprefix("data: ")
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]

    assert response.status_code == 200
    assert json.loads(data_lines[-1]) == {
        "error": {"message": "Streaming completion failed"}
    }
    assert upstream_message not in response.text
    assert all('"finish_reason":"stop"' not in line for line in data_lines)
    assert "[DONE]" not in data_lines


@pytest.mark.asyncio
async def test_streaming_endpoint_delegates_generation_to_stream_completion(
    client,
    monkeypatch,
):
    hub, databricks = configure_endpoint(
        monkeypatch,
        agent_response=AgentResponse(
            agent_name="VibeChatAgent",
            messages=[{"role": "user", "content": "hello"}],
        ),
    )

    async def fake_stream_completion(response):
        assert response.agent_name == "VibeChatAgent"
        yield "data: [DONE]\n\n"

    monkeypatch.setattr(
        main_module,
        "stream_completion",
        fake_stream_completion,
    )

    response = await client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": "hello"}],
            "stream": True,
        },
    )

    assert response.status_code == 200
    assert response.text == "data: [DONE]\n\n"
    hub.handle.assert_awaited_once()
    databricks.send_message.assert_not_awaited()


@pytest.mark.asyncio
async def test_databricks_failure_returns_503_with_chained_exception(
    monkeypatch,
):
    failure = RuntimeError("Databricks unavailable")
    hub = types.SimpleNamespace(handle=AsyncMock(side_effect=failure))
    monkeypatch.setattr(main_module, "hub_agent", hub, raising=False)
    request = ChatCompletionRequest(
        messages=[{"role": "user", "content": "hello"}]
    )

    with pytest.raises(HTTPException) as exc_info:
        await main_module.create_chat_completion(request)

    assert exc_info.value.status_code == 503
    assert exc_info.value.__cause__ is failure


@pytest.mark.asyncio
async def test_health_uses_databricks_connection_field(client, monkeypatch):
    databricks = types.SimpleNamespace(
        health_check=AsyncMock(return_value=False),
    )
    monkeypatch.setattr(
        main_module,
        "databricks_client",
        databricks,
        raising=False,
    )

    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["databricks_connection"] is False
    assert "azure_connection" not in response.json()


@pytest.mark.asyncio
async def test_startup_indexes_and_health_checks_without_crashing(
    monkeypatch,
):
    validate_config = MagicMock(side_effect=RuntimeError("invalid config"))
    index_documents = AsyncMock(side_effect=RuntimeError("index unavailable"))
    databricks = types.SimpleNamespace(
        health_check=AsyncMock(side_effect=RuntimeError("health unavailable")),
    )
    monkeypatch.setattr(
        type(main_module.settings),
        "validate_databricks_config",
        validate_config,
    )
    monkeypatch.setattr(
        main_module,
        "index_documents",
        index_documents,
        raising=False,
    )
    monkeypatch.setattr(
        main_module,
        "databricks_client",
        databricks,
        raising=False,
    )

    async with main_module.lifespan(main_module.app):
        pass

    validate_config.assert_called_once_with()
    index_documents.assert_awaited_once_with(databricks)
    databricks.health_check.assert_awaited_once_with()
