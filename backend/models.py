from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class ChatMessage(BaseModel):
    """Model for individual chat messages."""
    role: str = Field(..., description="The role of the message sender (user, assistant, system)")
    content: str = Field(..., description="The content of the message")
    timestamp: Optional[datetime] = Field(default_factory=datetime.now, description="When the message was created")

class ChatRequest(BaseModel):
    """Model for incoming chat requests."""
    message: str = Field(..., min_length=1, max_length=4000, description="The user's message")
    conversation_history: Optional[List[ChatMessage]] = Field(
        default=[], 
        description="Previous messages in the conversation for context"
    )
    stream: Optional[bool] = Field(default=False, description="Whether to stream the response")

class ChatResponse(BaseModel):
    """Model for chat responses."""
    reply: str = Field(..., description="The AI's response")
    timestamp: datetime = Field(default_factory=datetime.now, description="When the response was generated")
    model_used: str = Field(..., description="The AI model that generated the response")

class ErrorResponse(BaseModel):
    """Model for error responses."""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.now, description="When the error occurred")

class HealthCheckResponse(BaseModel):
    """Model for health check responses."""
    status: str = Field(..., description="Health status (healthy/unhealthy)")
    azure_connection: bool = Field(..., description="Whether Azure AI connection is working")
    timestamp: datetime = Field(default_factory=datetime.now, description="When the health check was performed")
    version: str = Field(default="1.0.0", description="API version") 