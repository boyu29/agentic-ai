import asyncio
import logging
import time
from typing import AsyncGenerator, Dict, List, Optional

import httpx
from openai import AsyncOpenAI

from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MAX_TOKENS = 1000
TEMPERATURE = 0.7
HEALTH_CACHE_SECONDS = 300


class DatabricksClient:
    """Single service for Databricks generation, embeddings, and vector search."""

    def __init__(self):
        self.settings = settings
        # AsyncOpenAI construction does no network I/O.
        self.llm = AsyncOpenAI(
            api_key=settings.databricks_token or "placeholder",
            base_url=f"{settings.databricks_host}/serving-endpoints",
        )
        # Vector search client/index are created lazily (see Task 5).
        self._vs = None
        self._index = None
        self._last_health: Optional[bool] = None
        self._last_health_time: float = 0.0

    async def send_message(
        self,
        messages: List[Dict[str, str]],
        stream: bool = False,
    ) -> str | AsyncGenerator[str, None]:
        """Generate from a fully-resolved message array."""
        if stream:
            return self._stream(messages)
        resp = await self.llm.chat.completions.create(
            model=self.settings.databricks_llm_endpoint,
            messages=messages,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
            stream=False,
        )
        if not resp.choices:
            raise RuntimeError("No response from Databricks LLM")
        content = resp.choices[0].message.content
        if isinstance(content, list):
            # Thinking models (e.g. Qwen 3.5) return content as a list of
            # typed blocks; extract and join all "text" blocks.
            parts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(block.get("text", ""))
                elif hasattr(block, "type") and block.type == "text":
                    parts.append(getattr(block, "text", ""))
            content = "".join(parts)
        return content or ""

    async def _stream(
        self,
        messages: List[Dict[str, str]],
    ) -> AsyncGenerator[str, None]:
        stream = await self.llm.chat.completions.create(
            model=self.settings.databricks_llm_endpoint,
            messages=messages,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def health_check(self) -> bool:
        now = time.time()
        if (
            self._last_health is not None
            and now - self._last_health_time < HEALTH_CACHE_SECONDS
        ):
            return self._last_health
        try:
            await self.send_message(
                [{"role": "user", "content": "Hi"}],
                stream=False,
            )
            healthy = True
        except Exception as e:  # noqa: BLE001
            logger.error(f"Databricks health check failed: {e}")
            healthy = False
        self._last_health = healthy
        self._last_health_time = now
        return healthy

    async def embed(self, text: str) -> List[float]:
        """Embed a single string via the Databricks embedding serving endpoint."""
        url = (
            f"{self.settings.databricks_host}/serving-endpoints/"
            f"{self.settings.databricks_embedding_endpoint}/invocations"
        )
        async with httpx.AsyncClient(timeout=30.0) as http:
            resp = await http.post(
                url,
                headers={
                    "Authorization": f"Bearer {self.settings.databricks_token}"
                },
                json={"input": [text]},
            )
            resp.raise_for_status()
            data = resp.json()
        return data["data"][0]["embedding"]

    def _get_index(self):
        """Lazily build the Direct Vector Access Index handle."""
        if self._index is None:
            from databricks.vector_search.client import VectorSearchClient

            self._vs = VectorSearchClient(
                workspace_url=self.settings.databricks_host,
                personal_access_token=self.settings.databricks_token,
            )
            self._index = self._vs.get_index(
                endpoint_name=self.settings.databricks_vector_search_endpoint,
                index_name=self.settings.databricks_vector_index,
            )
        return self._index

    async def vector_search(
        self,
        vector: List[float],
        top_k: int = 5,
    ) -> List[Dict[str, str]]:
        def _query():
            return self._get_index().similarity_search(
                query_vector=vector,
                columns=["content", "source"],
                num_results=top_k,
            )

        raw = await asyncio.to_thread(_query)
        rows = (raw or {}).get("result", {}).get("data_array", []) or []
        return [{"content": row[0], "source": row[1]} for row in rows]

    async def vector_upsert(self, rows: List[Dict]) -> None:
        if not rows:
            return

        def _upsert():
            self._get_index().upsert(rows)

        await asyncio.to_thread(_upsert)

    async def vector_delete(self, ids: List[str]) -> None:
        if not ids:
            return

        def _delete():
            self._get_index().delete(ids)

        await asyncio.to_thread(_delete)


databricks_client = DatabricksClient()
