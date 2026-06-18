import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import setup_env


class SetupEnvironmentTests(unittest.TestCase):
    @staticmethod
    def config() -> dict[str, str]:
        return {
            "databricks_host": "https://workspace.databricks.com",
            "databricks_token": "secret-token",
            "databricks_llm_endpoint": "llm-endpoint",
            "databricks_embedding_endpoint": "embedding-endpoint",
            "databricks_vector_search_endpoint": "vector-search",
            "databricks_vector_index": "catalog.schema.index",
            "port": "8000",
            "host": "0.0.0.0",
            "debug": "true",
        }

    def test_collect_databricks_config_reads_pat_without_echoing(self):
        responses = [
            "https://workspace.databricks.com",
            "echoed-token",
            "",
            "",
            "vector-search",
            "catalog.schema.index",
        ]

        with (
            patch("builtins.input", side_effect=responses),
            patch("getpass.getpass", return_value="hidden-token") as getpat,
        ):
            config = setup_env.collect_databricks_config()

        self.assertEqual("hidden-token", config["databricks_token"])
        getpat.assert_called_once_with("Databricks personal access token: ")

    @unittest.skipUnless(os.name == "posix", "POSIX permissions only")
    def test_create_env_file_sets_owner_only_permissions_on_posix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"
            env_path.write_text("old contents", encoding="utf-8")
            env_path.chmod(0o666)

            setup_env.create_env_file(self.config(), env_path)

            mode = stat.S_IMODE(env_path.stat().st_mode)
            self.assertEqual(0o600, mode)

    def test_create_env_file_skips_posix_permissions_on_non_posix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / ".env"

            with (
                patch("os.name", "nt"),
                patch.object(
                    Path,
                    "chmod",
                    side_effect=AssertionError("chmod must not be called"),
                ),
            ):
                setup_env.create_env_file(self.config(), env_path)

            self.assertTrue(env_path.exists())


if __name__ == "__main__":
    unittest.main()
