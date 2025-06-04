import asyncio
import logging
import time
from typing import List, Dict, Any, AsyncGenerator, Optional
import httpx
from openai import AsyncAzureOpenAI
from config import settings

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AzureAIClient:
    """Client for interacting with Azure AI Foundry models."""
    
    def __init__(self):
        """Initialize the Azure AI client."""
        settings.validate_azure_config()
        
        self.client = AsyncAzureOpenAI(
            api_key=settings.azure_api_key,
            api_version=settings.azure_api_version,
            azure_endpoint=settings.azure_endpoint
        )
        
        self.model_name = settings.azure_model_name
        
        # Health check caching to avoid rate limits
        self._last_health_check: Optional[bool] = None
        self._last_health_check_time: float = 0
        self._health_check_cache_duration: float = 300  # Cache for 30 seconds
        
    async def send_message(
        self, 
        message: str, 
        conversation_history: List[Dict[str, str]] = None,
        stream: bool = False
    ) -> str | AsyncGenerator[str, None]:
        """
        Send a message to the Azure AI model.
        
        Args:
            message: The user's message
            conversation_history: Optional conversation history for context
            stream: Whether to stream the response
            
        Returns:
            Either a complete response string or an async generator for streaming
        """
        try:
            # Prepare messages for the API
            messages = []
            
            # Add conversation history if provided
            if conversation_history:
                messages.extend(conversation_history)
            
            # Add the current user message
            messages.append({"role": "user", "content": message})
            
            # Ensure we have a system message at the beginning
            if not messages or messages[0]["role"] != "system":
                system_message = {
                    "role": "system", 
                    "content": "You are a helpful AI assistant. Provide clear, accurate, and helpful responses."
                }
                messages.insert(0, system_message)
            
            logger.info(f"Sending message to Azure AI: {len(messages)} messages in conversation")
            
            if stream:
                return self._stream_response(messages)
            else:
                return await self._get_complete_response(messages)
                
        except Exception as e:
            logger.error(f"Error communicating with Azure AI: {str(e)}")
            raise Exception(f"Failed to get response from AI model: {str(e)}")
    
    async def _get_complete_response(self, messages: List[Dict[str, str]]) -> str:
        """Get a complete response from the AI model."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=1000,
                temperature=0.7,
                stream=False
            )
            
            if response.choices and len(response.choices) > 0:
                return response.choices[0].message.content
            else:
                raise Exception("No response received from the AI model")
                
        except Exception as e:
            logger.error(f"Error getting complete response: {str(e)}")
            raise
    
    async def _stream_response(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        """Stream response from the AI model."""
        try:
            stream = await self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=1000,
                temperature=0.7,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield delta.content
                        
        except Exception as e:
            logger.error(f"Error streaming response: {str(e)}")
            raise
    
    async def health_check(self) -> bool:
        """
        Perform a health check to verify Azure AI connectivity.
        Uses caching to avoid hitting rate limits during frequent health checks.
        
        Returns:
            True if connection is successful, False otherwise
        """
        current_time = time.time()
        
        # Return cached result if still valid
        if (self._last_health_check is not None and 
            current_time - self._last_health_check_time < self._health_check_cache_duration):
            logger.debug(f"Using cached health check result: {self._last_health_check}")
            return self._last_health_check
        
        try:
            # Simple connectivity test with minimal tokens
            test_message = "Hi"
            response = await self.send_message(
                test_message, 
                conversation_history=[],
                stream=False
            )
            
            # Update cache
            health_status = isinstance(response, str) and len(response) > 0
            self._last_health_check = health_status
            self._last_health_check_time = current_time
            
            logger.info(f"Health check completed: {'✅ Healthy' if health_status else '❌ Unhealthy'}")
            return health_status
            
        except Exception as e:
            error_msg = str(e)
            
            # Check if it's a rate limit error
            if "429" in error_msg or "rate limit" in error_msg.lower():
                logger.warning("⚠️ Rate limit hit during health check - will retry later")
                # If we had a previous successful check, consider it still healthy for now
                if self._last_health_check is True:
                    logger.info("Using previous successful health status due to rate limiting")
                    return True
            
            # Update cache with failure
            self._last_health_check = False
            self._last_health_check_time = current_time
            
            logger.error(f"Health check failed: {error_msg}")
            return False

# Global client instance
azure_client = AzureAIClient() 