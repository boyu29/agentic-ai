import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Azure AI Foundry Configuration
    azure_endpoint: str = ""
    azure_api_key: str = ""
    azure_model_name: str = "gpt-4"
    azure_api_version: str = "2024-02-15-preview"
    
    # Server Configuration
    port: int = 8000
    host: str = "0.0.0.0"
    debug: bool = True
    
    # CORS Configuration - use string that gets split
    cors_origins_str: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001"
    
    @property
    def cors_origins(self) -> List[str]:
        """Parse CORS origins from string."""
        if not self.cors_origins_str:
            return []
        return [origin.strip() for origin in self.cors_origins_str.split(",")]
    
    def validate_azure_config(self) -> bool:
        """Validate that all required Azure configuration is present."""
        missing_configs = []
        
        if not self.azure_endpoint:
            missing_configs.append("AZURE_ENDPOINT")
        if not self.azure_api_key:
            missing_configs.append("AZURE_API_KEY")
        if not self.azure_model_name:
            missing_configs.append("AZURE_MODEL_NAME")
            
        if missing_configs:
            print(f"❌ Missing required configuration: {', '.join(missing_configs)}")
            return False
        
        # Validate endpoint format for Azure AI Foundry
        if not ("models.ai.azure.com" in self.azure_endpoint or "openai.azure.com" in self.azure_endpoint):
            print("⚠️  Warning: Endpoint doesn't appear to be a valid Azure AI Foundry or Azure OpenAI endpoint")
            print(f"   Current endpoint: {self.azure_endpoint}")
            print("   Expected format: https://YOUR-PROJECT-NAME.REGION.models.ai.azure.com/")
            
        print("✅ Azure AI Foundry configuration validated successfully!")
        print(f"   Endpoint: {self.azure_endpoint}")
        print(f"   Model: {self.azure_model_name}")
        print(f"   API Version: {self.azure_api_version}")
        return True

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings() 