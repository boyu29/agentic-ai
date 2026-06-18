# Databricks Multi-Agent Chat

A locally hosted React and FastAPI chat application with a Databricks-backed
multi-agent architecture. A hub agent routes each prompt to either a general
chat agent or a policy agent that uses retrieval-augmented generation (RAG).

## Features

- Hub-routed general chat and company policy Q&A
- Databricks model serving for classification and generation
- Databricks embeddings and Vector Search for policy retrieval
- OpenAI-compatible streaming and non-streaming chat completions
- Agent names and policy sources in responses
- Startup indexing for local `.pdf` and `.txt` policy documents
- A frontend streaming toggle, enabled by default

## Prerequisites

- Python 3.10 or newer
- Node.js 16 or newer with npm
- A Databricks workspace and workspace personal access token
- LLM and embedding model serving endpoints
- A Vector Search endpoint
- A pre-created Direct Vector Access Index whose embedding dimension matches
  the configured embedding endpoint

## Setup

### Guided setup

On macOS or Linux:

```bash
chmod +x setup.sh
./setup.sh
```

On Windows:

```bat
setup.bat
```

The scripts install backend and frontend dependencies. Backend setup runs
`backend/setup_env.py`, which prompts for the Databricks configuration and
writes `backend/.env`.

### Manual setup

Set up and start the backend:

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python setup_env.py
uvicorn main:app --reload
```

On Windows, activate the environment with
`venv\Scripts\activate.bat`.

In another terminal, set up and start the frontend:

```bash
cd frontend
npm install
npm start
```

Open `http://localhost:3000`. The API documentation is available at
`http://localhost:8000/docs`.

## Configuration

The backend reads `backend/.env`. You can create it interactively with
`python setup_env.py` or copy `backend/.env.example` and set:

```env
DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
DATABRICKS_TOKEN=your_databricks_personal_access_token
DATABRICKS_LLM_ENDPOINT=your_chat_model_serving_endpoint
DATABRICKS_EMBEDDING_ENDPOINT=your_embedding_serving_endpoint
DATABRICKS_VECTOR_SEARCH_ENDPOINT=your_vector_search_endpoint
DATABRICKS_VECTOR_INDEX=your_catalog.your_schema.your_index

PORT=8000
HOST=0.0.0.0
DEBUG=true
CORS_ORIGINS_STR=http://localhost:3000,http://127.0.0.1:3000
```

`DATABRICKS_VECTOR_INDEX` must be the full `catalog.schema.index` name of a
Direct Vector Access Index hosted by `DATABRICKS_VECTOR_SEARCH_ENDPOINT`.
The model variables must name serving endpoints available in your workspace.
This implementation currently authenticates with `DATABRICKS_TOKEN`; keep the
token secret and use credentials scoped for the required workspace APIs.

Place policy files in `backend/documents/`. On startup, the backend indexes
new or changed `.pdf` and `.txt` files and skips files already recorded as
successfully indexed.

## API

### `POST /v1/chat/completions`

The chat endpoint accepts an OpenAI-compatible request. The final user message
is routed by `HubAgent`; the request's `model` value is accepted for
compatibility, while the response reports the configured Databricks LLM
endpoint.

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

Non-streaming responses contain the assistant message and a top-level
`agent_name`; policy responses can also contain `sources`.

Set `"stream": true` for a `text/event-stream` response. The first Server-Sent
Events chunk contains `agent_name` and optional `sources`, content arrives as
delta chunks, and the stream terminates with `data: [DONE]`.

The frontend exposes both modes through the “Enable streaming responses”
checkbox. It is checked by default.

### Other endpoints

- `GET /health` reports service status and `databricks_connection`.
- `GET /` returns service metadata and endpoint links.
- `GET /docs` serves the interactive FastAPI documentation.

## Architecture

```text
React frontend
  ├─ stream=true  ──> FastAPI /v1/chat/completions ──> SSE response
  └─ stream=false ──> FastAPI /v1/chat/completions ──> JSON response
                              │
                              ▼
                         HubAgent
                         (LLM router)
                         /         \
                        ▼           ▼
               VibeChatAgent   PolicyAgent
                                  │
                                  ├─ Databricks embedding endpoint
                                  └─ Databricks Vector Search
                        \         /
                         ▼       ▼
                  Databricks LLM endpoint
```

`HubAgent` classifies each prompt as general chat or policy-related.
`VibeChatAgent` builds conversational context directly. `PolicyAgent` embeds
the prompt, retrieves policy chunks from Vector Search, and builds grounded
context. The selected agent owns its resolved messages; FastAPI returns the
Databricks generation as JSON or SSE.

## Project Structure

```text
agentic-ai/
├── backend/
│   ├── agents/              # Hub, general chat, and policy agents
│   ├── documents/           # Local policy documents and index manifest
│   ├── rag/                 # Document loading, chunking, and indexing
│   ├── databricks_client.py # Generation, embeddings, and vector operations
│   └── main.py              # FastAPI application
├── frontend/                # React and TypeScript chat interface
├── setup.sh                 # macOS/Linux setup
└── setup.bat                # Windows setup
```

## Development

Frontend:

```bash
cd frontend
npm test -- --runInBand
npx tsc --noEmit
CI=true npm run build
```

Backend:

```bash
cd backend
venv/bin/pytest -q
```
