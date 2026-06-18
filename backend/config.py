from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Databricks configuration
    databricks_host: str = ""
    databricks_token: str = ""
    databricks_llm_endpoint: str = "databricks-meta-llama-3-1-70b-instruct"
    databricks_embedding_endpoint: str = "databricks-gte-large-en"
    databricks_vector_search_endpoint: str = ""
    databricks_vector_index: str = ""

    # Server configuration
    port: int = 8000
    host: str = "0.0.0.0"
    debug: bool = True

    # CORS configuration - comma-separated string
    cors_origins_str: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:3001,http://127.0.0.1:3001"
    )

    @property
    def cors_origins(self) -> List[str]:
        if not self.cors_origins_str:
            return []
        return [origin.strip() for origin in self.cors_origins_str.split(",")]

    def validate_databricks_config(self) -> bool:
        """Validate that required Databricks configuration is present."""
        missing = []
        if not self.databricks_host:
            missing.append("DATABRICKS_HOST")
        if not self.databricks_token:
            missing.append("DATABRICKS_TOKEN")
        if missing:
            print(f"❌ Missing required configuration: {', '.join(missing)}")
            return False
        print("✅ Databricks configuration validated successfully!")
        print(f"   Host: {self.databricks_host}")
        print(f"   LLM endpoint: {self.databricks_llm_endpoint}")
        print(f"   Vector index: {self.databricks_vector_index}")
        return True

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


settings = Settings()
