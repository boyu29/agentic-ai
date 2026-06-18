import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from agents.hub_agent import HubAgent
from config import settings
from databricks_client import databricks_client
from models import (
    AgentResponse,
    ChatCompletionRequest,
    HealthCheckResponse,
    OpenAIMessage,
)
from rag.document_loader import index_documents

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

hub_agent = HubAgent(databricks_client)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Index local documents and check Databricks without blocking startup."""
    logger.info("Starting multi-agent chat backend")

    try:
        if not settings.validate_databricks_config():
            logger.warning("Databricks configuration validation failed")
    except Exception as exc:  # noqa: BLE001
        logger.error("Databricks configuration validation failed: %s", exc)

    try:
        await index_documents(databricks_client)
    except Exception as exc:  # noqa: BLE001
        logger.error("Document indexing failed during startup: %s", exc)

    try:
        healthy = await databricks_client.health_check()
        if healthy:
            logger.info("Databricks connection verified")
        else:
            logger.warning("Databricks health check reported a degraded connection")
    except Exception as exc:  # noqa: BLE001
        logger.error("Databricks health check failed during startup: %s", exc)

    yield
    logger.info("Shutting down multi-agent chat backend")


app = FastAPI(
    title="Multi-Agent Chat API",
    description="OpenAI-compatible multi-agent chat backed by Databricks",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Multi-Agent Chat API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
        "chat_completions": "/v1/chat/completions",
    }


@app.get("/health", response_model=HealthCheckResponse, tags=["Health"])
async def health_check():
    try:
        connected = await databricks_client.health_check()
        return HealthCheckResponse(
            status="healthy" if connected else "degraded",
            databricks_connection=connected,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Health check error: %s", exc)
        return HealthCheckResponse(
            status="unhealthy",
            databricks_connection=False,
        )


def split_messages(
    messages: list[OpenAIMessage],
) -> tuple[str, list[dict[str, str]]]:
    """Return the final user prompt and prior non-system history."""
    serialized_messages = [
        {"role": message.role, "content": message.content}
        for message in messages
    ]
    user_index = next(
        (
            index
            for index in range(len(serialized_messages) - 1, -1, -1)
            if serialized_messages[index]["role"] == "user"
        ),
        None,
    )
    if user_index is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one user message is required",
        )

    history = [
        message
        for message in serialized_messages[:user_index]
        if message["role"] != "system"
    ]
    return serialized_messages[user_index]["content"], history


def _base_completion(
    completion_id: str,
    object_name: str,
    created: int,
) -> dict:
    return {
        "id": completion_id,
        "object": object_name,
        "created": created,
        "model": settings.databricks_llm_endpoint,
    }


def build_completion_json(response: AgentResponse) -> dict:
    """Build an OpenAI-compatible non-streaming completion payload."""
    payload = {
        **_base_completion(
            f"chatcmpl-{uuid.uuid4().hex}",
            "chat.completion",
            int(time.time()),
        ),
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": response.content,
                },
                "finish_reason": "stop",
            }
        ],
        "agent_name": response.agent_name,
    }
    if response.sources:
        payload["sources"] = response.sources
    return payload


def _sse_data(payload: dict | str) -> str:
    if isinstance(payload, str):
        data = payload
    else:
        data = json.dumps(payload, separators=(",", ":"))
    return f"data: {data}\n\n"


async def stream_completion(response: AgentResponse):
    """Stream an AgentResponse using only its agent-resolved messages."""
    completion_id = f"chatcmpl-{uuid.uuid4().hex}"
    created = int(time.time())
    first_chunk = {
        **_base_completion(
            completion_id,
            "chat.completion.chunk",
            created,
        ),
        "choices": [
            {
                "index": 0,
                "delta": {"role": "assistant", "content": ""},
                "finish_reason": None,
            }
        ],
        "agent_name": response.agent_name,
    }
    if response.sources:
        first_chunk["sources"] = response.sources
    yield _sse_data(first_chunk)

    try:
        token_stream = await databricks_client.send_message(
            response.messages,
            stream=True,
        )
        async for token in token_stream:
            yield _sse_data(
                {
                    **_base_completion(
                        completion_id,
                        "chat.completion.chunk",
                        created,
                    ),
                    "choices": [
                        {
                            "index": 0,
                            "delta": {"content": token},
                            "finish_reason": None,
                        }
                    ],
                }
            )
    except Exception as exc:  # noqa: BLE001
        logger.error("Databricks streaming failed: %s", exc)
        yield _sse_data(
            {"error": {"message": "Streaming completion failed"}}
        )
        return

    yield _sse_data(
        {
            **_base_completion(
                completion_id,
                "chat.completion.chunk",
                created,
            ),
            "choices": [
                {
                    "index": 0,
                    "delta": {},
                    "finish_reason": "stop",
                }
            ],
        }
    )
    yield _sse_data("[DONE]")


@app.post("/v1/chat/completions", tags=["Chat"])
async def create_chat_completion(request: ChatCompletionRequest):
    prompt, history = split_messages(request.messages)

    try:
        response = await hub_agent.handle(
            prompt,
            history,
            stream=request.stream,
        )
        if not request.stream:
            return build_completion_json(response)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.error("Databricks completion failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Databricks completion service is unavailable",
        ) from exc

    return StreamingResponse(
        stream_completion(response),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info",
    )
