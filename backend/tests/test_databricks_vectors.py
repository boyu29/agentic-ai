from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from databricks_client import DatabricksClient


@pytest.mark.asyncio
async def test_embed_parses_openai_shape():
    client = DatabricksClient()

    class FakeResp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"data": [{"embedding": [0.1, 0.2, 0.3]}]}

    fake_http = AsyncMock()
    fake_http.post = AsyncMock(return_value=FakeResp())
    fake_http.__aenter__ = AsyncMock(return_value=fake_http)
    fake_http.__aexit__ = AsyncMock(return_value=False)

    with patch("databricks_client.httpx.AsyncClient", return_value=fake_http):
        vec = await client.embed("some text")
    assert vec == [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_vector_search_parses_data_array():
    client = DatabricksClient()
    fake_index = MagicMock()
    fake_index.similarity_search.return_value = {
        "result": {
            "data_array": [
                ["chunk A", "policy.txt", 0.9],
                ["chunk B", "policy.txt", 0.8],
            ]
        }
    }
    client._index = fake_index

    out = await client.vector_search([0.1, 0.2], top_k=2)
    assert out == [
        {"content": "chunk A", "source": "policy.txt"},
        {"content": "chunk B", "source": "policy.txt"},
    ]
    _, kwargs = fake_index.similarity_search.call_args
    assert kwargs["num_results"] == 2
    assert kwargs["columns"] == ["content", "source"]


@pytest.mark.asyncio
async def test_vector_upsert_and_delete_call_index():
    client = DatabricksClient()
    fake_index = MagicMock()
    client._index = fake_index

    await client.vector_upsert(
        [
            {
                "id": "f#0",
                "content": "x",
                "source": "f",
                "embedding": [0.1],
            }
        ]
    )
    fake_index.upsert.assert_called_once()

    await client.vector_delete(["f#0", "f#1"])
    fake_index.delete.assert_called_once_with(["f#0", "f#1"])


@pytest.mark.asyncio
async def test_vector_delete_noop_on_empty():
    client = DatabricksClient()
    fake_index = MagicMock()
    client._index = fake_index
    await client.vector_delete([])
    fake_index.delete.assert_not_called()
