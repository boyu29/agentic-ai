# Multi-Agent Chat Backend

FastAPI service exposing an OpenAI-compatible chat completions API backed by
Databricks model serving, embeddings, and Vector Search.

## Features

- `HubAgent` routing between general chat and policy Q&A
- Databricks Foundation Model API generation
- Policy retrieval from a Direct Vector Access Index
- OpenAI-compatible JSON and Server-Sent Events responses
- Agent names and optional policy sources in completion responses
- Startup document indexing with failure isolation
- Databricks connectivity health checks

## Quick start

Create and activate a virtual environment, then install dependencies:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate with `venv\Scripts\activate`.

Configure the backend interactively:

```bash
python setup_env.py
```

Or copy `.env.example` to `.env` and set:

| Variable | Purpose |
| --- | --- |
| `DATABRICKS_HOST` | Workspace URL, without a trailing slash |
| `DATABRICKS_TOKEN` | Personal access token |
| `DATABRICKS_LLM_ENDPOINT` | Chat model serving endpoint |
| `DATABRICKS_EMBEDDING_ENDPOINT` | Embedding model serving endpoint |
| `DATABRICKS_VECTOR_SEARCH_ENDPOINT` | Vector Search endpoint name |
| `DATABRICKS_VECTOR_INDEX` | Full `catalog.schema.index` name |

The vector index must already exist as a Direct Vector Access Index, and its
embedding dimension must match the configured embedding endpoint.

Start the API:

```bash
uvicorn main:app --reload
```

Interactive API documentation is available at
`http://localhost:8000/docs`.

## API

### `POST /v1/chat/completions`

The endpoint accepts the OpenAI chat completions request shape. The final
message with role `user` is the active prompt. The request `model` is accepted
for compatibility but does not control routing; response `model` reports the
configured `DATABRICKS_LLM_ENDPOINT`.

Non-streaming request:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "default",
    "messages": [
      {"role": "user", "content": "What is the vacation policy?"}
    ],
    "stream": false
  }'
```

Example response:

```json
{
  "id": "chatcmpl-...",
  "object": "chat.completion",
  "created": 1781740800,
  "model": "databricks-meta-llama-3-1-70b-instruct",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "..."
      },
      "finish_reason": "stop"
    }
  ],
  "agent_name": "PolicyAgent",
  "sources": ["employee-handbook.pdf"]
}
```

`sources` is omitted when the selected agent has no source metadata.

For streaming, send `"stream": true`. The response content type is
`text/event-stream`; the first SSE chunk includes `agent_name` and optional
`sources`, token chunks follow, a final chunk reports `finish_reason: "stop"`
with an empty delta, and the stream ends with `data: [DONE]`.

### `GET /health`

Returns service status and Databricks connectivity:

```json
{
  "status": "healthy",
  "databricks_connection": true,
  "timestamp": "2026-06-18T12:00:00",
  "version": "2.0.0"
}
```

### `GET /`

Returns basic service information and endpoint links.

## Document indexing

Place `.pdf` or `.txt` policy files in `documents/`. At startup the backend:

1. hashes each supported file;
2. skips files unchanged since the last successful index;
3. chunks changed files and requests embeddings;
4. upserts deterministic chunk IDs to the configured vector index; and
5. records successful results in `documents/.index_manifest.json`.

An individual indexing or health-check failure is logged without crashing
application startup.

## Tests

Run the backend suite from this directory:

```bash
venv/bin/pytest -q
```

## Project structure

```text
backend/
├── agents/                  # Hub, chat, and policy agents
├── documents/               # Local policy documents
├── rag/document_loader.py   # Startup indexing
├── databricks_client.py     # Generation, embedding, and vector operations
├── config.py                # Environment-backed settings
├── main.py                  # FastAPI application
├── models.py                # Request and internal response models
├── setup_env.py             # Interactive environment setup
└── tests/
```

## Troubleshooting

- A degraded `/health` response usually indicates invalid workspace
  credentials, an unavailable LLM endpoint, or network connectivity problems.
- Retrieval failures fall back to policy generation without retrieved context
  and are logged by `PolicyAgent`.
- Verify that the Vector Search endpoint hosts the configured index and that
  the index embedding dimension matches the embedding model output.
