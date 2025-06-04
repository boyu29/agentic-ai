import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv

from config import settings
from models import ChatRequest, ChatResponse, ErrorResponse, HealthCheckResponse
from azure_client import azure_client

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting up Local AI Chat Agent...")
    try:
        # Validate Azure configuration on startup
        health_ok = await azure_client.health_check()
        if health_ok:
            logger.info("✅ Azure AI connection verified successfully")
        else:
            logger.warning("⚠️ Azure AI connection test failed - check configuration")
    except Exception as e:
        logger.error(f"❌ Startup health check failed: {str(e)}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Local AI Chat Agent...")

# Create FastAPI app
app = FastAPI(
    title="Local AI Chat Agent",
    description="A locally hosted AI chat application with Azure AI Foundry integration",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with basic information."""
    return {
        "message": "Local AI Chat Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthCheckResponse, tags=["Health"])
async def health_check():
    """Health check endpoint to verify service status."""
    try:
        azure_healthy = await azure_client.health_check()
        status_text = "healthy" if azure_healthy else "degraded"
        
        return HealthCheckResponse(
            status=status_text,
            azure_connection=azure_healthy
        )
    except Exception as e:
        logger.error(f"Health check error: {str(e)}")
        return HealthCheckResponse(
            status="unhealthy",
            azure_connection=False
        )

@app.post("/api/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest):
    """
    Send a message to the AI and get a response.
    
    This endpoint accepts a user message and optional conversation history,
    then returns the AI's response.
    """
    try:
        logger.info(f"Received chat request: {request.message[:50]}...")
        
        # Convert conversation history to the format expected by Azure client
        conversation_history = []
        if request.conversation_history:
            conversation_history = [
                {"role": msg.role, "content": msg.content} 
                for msg in request.conversation_history
            ]
        
        # Get response from Azure AI
        if request.stream:
            # For streaming, we'll return a different response type
            return StreamingResponse(
                stream_chat_response(request.message, conversation_history),
                media_type="text/plain"
            )
        else:
            response = await azure_client.send_message(
                message=request.message,
                conversation_history=conversation_history,
                stream=False
            )
            
            return ChatResponse(
                reply=response,
                model_used=settings.azure_model_name
            )
            
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat request: {str(e)}"
        )

@app.post("/api/chat/stream", tags=["Chat"])
async def chat_stream(request: ChatRequest):
    """
    Send a message to the AI and get a streaming response.
    
    This endpoint provides real-time streaming of the AI's response.
    """
    try:
        logger.info(f"Received streaming chat request: {request.message[:50]}...")
        
        # Convert conversation history
        conversation_history = []
        if request.conversation_history:
            conversation_history = [
                {"role": msg.role, "content": msg.content} 
                for msg in request.conversation_history
            ]
        
        async def generate_stream():
            try:
                async for chunk in await azure_client.send_message(
                    message=request.message,
                    conversation_history=conversation_history,
                    stream=True
                ):
                    yield f"data: {chunk}\n\n"
                yield "data: [DONE]\n\n"
            except Exception as e:
                logger.error(f"Streaming error: {str(e)}")
                yield f"data: ERROR: {str(e)}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
        
    except Exception as e:
        logger.error(f"Stream chat error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process streaming chat request: {str(e)}"
        )

async def stream_chat_response(message: str, conversation_history: list):
    """Helper function for streaming chat responses."""
    try:
        async for chunk in await azure_client.send_message(
            message=message,
            conversation_history=conversation_history,
            stream=True
        ):
            yield chunk
    except Exception as e:
        logger.error(f"Stream helper error: {str(e)}")
        yield f"Error: {str(e)}"

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {str(exc)}")
    return ErrorResponse(
        error="Internal server error",
        detail=str(exc) if settings.debug else "An unexpected error occurred"
    )

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting server on {settings.host}:{settings.port}")
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    ) 