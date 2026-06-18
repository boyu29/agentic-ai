#!/usr/bin/env python3
"""Interactive Databricks environment setup for the backend."""

import getpass
import os
import sys
from pathlib import Path

DEFAULT_LLM_ENDPOINT = "databricks-meta-llama-3-1-70b-instruct"
DEFAULT_EMBEDDING_ENDPOINT = "databricks-gte-large-en"
ENV_PATH = Path(".env")


def _required(prompt: str) -> str:
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This value is required.")


def _required_secret(prompt: str) -> str:
    while True:
        value = getpass.getpass(prompt).strip()
        if value:
            return value
        print("This value is required.")


def collect_databricks_config() -> dict[str, str]:
    """Collect the settings used by config.Settings."""
    print("Databricks backend configuration")
    print("=" * 34)
    print("Provide your workspace URL, access token, serving endpoints,")
    print("and the pre-provisioned Direct Vector Access Index.")

    host = _required("Databricks workspace URL: ").rstrip("/")
    while not host.startswith("https://"):
        print("The workspace URL must start with https://.")
        host = _required("Databricks workspace URL: ").rstrip("/")

    token = _required_secret("Databricks personal access token: ")
    llm_endpoint = (
        input(f"LLM serving endpoint [{DEFAULT_LLM_ENDPOINT}]: ").strip()
        or DEFAULT_LLM_ENDPOINT
    )
    embedding_endpoint = (
        input(
            f"Embedding serving endpoint [{DEFAULT_EMBEDDING_ENDPOINT}]: "
        ).strip()
        or DEFAULT_EMBEDDING_ENDPOINT
    )
    vector_search_endpoint = _required("Vector Search endpoint name: ")
    vector_index = _required(
        "Vector index (catalog.schema.index): "
    )

    return {
        "databricks_host": host,
        "databricks_token": token,
        "databricks_llm_endpoint": llm_endpoint,
        "databricks_embedding_endpoint": embedding_endpoint,
        "databricks_vector_search_endpoint": vector_search_endpoint,
        "databricks_vector_index": vector_index,
        "port": "8000",
        "host": "0.0.0.0",
        "debug": "true",
    }


def create_env_file(
    config: dict[str, str],
    env_path: Path = ENV_PATH,
) -> None:
    """Write a backend .env file from collected Databricks settings."""
    env_path.write_text(
        "\n".join(
            [
                "# Databricks workspace and credentials",
                f"DATABRICKS_HOST={config['databricks_host']}",
                f"DATABRICKS_TOKEN={config['databricks_token']}",
                "",
                "# Model serving endpoints",
                (
                    "DATABRICKS_LLM_ENDPOINT="
                    f"{config['databricks_llm_endpoint']}"
                ),
                (
                    "DATABRICKS_EMBEDDING_ENDPOINT="
                    f"{config['databricks_embedding_endpoint']}"
                ),
                "",
                "# Direct Vector Access Index",
                (
                    "DATABRICKS_VECTOR_SEARCH_ENDPOINT="
                    f"{config['databricks_vector_search_endpoint']}"
                ),
                f"DATABRICKS_VECTOR_INDEX={config['databricks_vector_index']}",
                "",
                "# Server configuration",
                f"PORT={config['port']}",
                f"HOST={config['host']}",
                f"DEBUG={config['debug']}",
                (
                    "CORS_ORIGINS_STR="
                    "http://localhost:3000,http://127.0.0.1:3000"
                ),
                "",
            ]
        ),
        encoding="utf-8",
    )
    if os.name == "posix":
        env_path.chmod(0o600)
    print(f"Configuration saved to {env_path}")


def test_configuration() -> bool:
    """Load and validate the current Databricks environment."""
    try:
        from config import settings

        print("Testing Databricks configuration...")
        return settings.validate_databricks_config()
    except Exception as exc:  # noqa: BLE001
        print(f"Configuration error: {exc}")
        return False


def main() -> None:
    if not Path("config.py").exists():
        print("config.py was not found. Run this script from backend/.")
        raise SystemExit(1)

    if ENV_PATH.exists():
        overwrite = input(".env already exists. Overwrite it? (y/N): ")
        if overwrite.strip().lower() != "y":
            print("Setup cancelled.")
            return

    try:
        create_env_file(collect_databricks_config())
    except KeyboardInterrupt:
        print("\nSetup cancelled.")
        return

    if test_configuration():
        print("Setup complete. Start the API with: uvicorn main:app --reload")
    else:
        print("The file was written, but validation failed.")
        raise SystemExit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        raise SystemExit(0 if test_configuration() else 1)
    main()
