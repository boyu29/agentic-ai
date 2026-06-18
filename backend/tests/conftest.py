import os
import sys
from pathlib import Path

# Make backend/ importable as top-level (matches how the app imports: `from config import settings`)
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Dummy Databricks env so config + module imports never touch the network in tests
os.environ.setdefault("DATABRICKS_HOST", "https://test.databricks.net")
os.environ.setdefault("DATABRICKS_TOKEN", "test-token")
os.environ.setdefault("DATABRICKS_VECTOR_SEARCH_ENDPOINT", "test-vs-endpoint")
os.environ.setdefault("DATABRICKS_VECTOR_INDEX", "cat.sch.idx")

import pytest


@pytest.fixture
def anyio_backend():
    return "asyncio"
