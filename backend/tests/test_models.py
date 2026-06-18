import models

from models import (
    AgentResponse,
    ChatCompletionRequest,
    HealthCheckResponse,
    OpenAIMessage,
)


def test_agent_response_defaults():
    r = AgentResponse(
        agent_name="VibeChatAgent",
        messages=[{"role": "user", "content": "hi"}],
    )
    assert r.content == ""
    assert r.sources is None
    assert r.agent_name == "VibeChatAgent"


def test_chat_completion_request_parses():
    req = ChatCompletionRequest(
        model="anything",
        messages=[{"role": "user", "content": "What is the vacation policy?"}],
        stream=True,
    )
    assert req.stream is True
    assert isinstance(req.messages[0], OpenAIMessage)
    assert req.messages[0].content == "What is the vacation policy?"


def test_chat_completion_request_defaults():
    req = ChatCompletionRequest(messages=[{"role": "user", "content": "hi"}])
    assert req.model == "default"
    assert req.stream is False
    assert req.temperature == 0.7


def test_health_response_has_databricks_field():
    h = HealthCheckResponse(status="healthy", databricks_connection=True)
    assert h.databricks_connection is True
    assert h.version == "2.0.0"


def test_legacy_chat_models_are_removed():
    assert not hasattr(models, "ChatMessage")
    assert not hasattr(models, "ChatRequest")
    assert not hasattr(models, "ChatResponse")
    assert not hasattr(models, "ErrorResponse")
