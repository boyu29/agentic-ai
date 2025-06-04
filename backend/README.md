# Local AI Chat Agent - Backend

FastAPI backend server for the Local AI Chat Agent, integrated with Azure AI Foundry.

## Features

- 🚀 FastAPI with async support
- 🔗 Azure AI Foundry integration
- 🌊 Streaming responses support
- 📊 Health check endpoints
- 🔒 Secure credential management
- 🌐 CORS enabled for local development

## Quick Start

### 1. Install Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

You can either:

**Option A: Use the setup script (recommended)**
```bash
python setup_env.py
```

**Option B: Create .env file manually**
```bash
# Copy the example and edit
cp .env.example .env
# Edit .env with your Azure credentials
```

Required environment variables:
- `AZURE_ENDPOINT`: Your Azure AI Foundry endpoint URL
- `AZURE_API_KEY`: Your Azure API key
- `AZURE_MODEL_NAME`: Model name (default: gpt-4)

### 3. Start the Server

```bash
# Development mode (with auto-reload)
uvicorn main:app --reload

# Production mode
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 4. Test the API

- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health
- Basic Info: http://localhost:8000/

## API Endpoints

### Core Endpoints

- `GET /` - Basic API information
- `GET /health` - Health check and Azure connection status
- `POST /api/chat` - Send chat message (with optional streaming)
- `POST /api/chat/stream` - Send chat message with streaming response

### Example Chat Request

```json
{
  "message": "Hello, how are you?",
  "conversation_history": [
    {
      "role": "user",
      "content": "Previous message",
      "timestamp": "2024-01-01T12:00:00Z"
    }
  ],
  "stream": false
}
```

### Example Chat Response

```json
{
  "reply": "Hello! I'm doing well, thank you for asking. How can I help you today?",
  "timestamp": "2024-01-01T12:00:01Z",
  "model_used": "gpt-4"
}
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `AZURE_ENDPOINT` | Azure AI Foundry endpoint URL | - | ✅ |
| `AZURE_API_KEY` | Azure API key | - | ✅ |
| `AZURE_MODEL_NAME` | Model name | `gpt-4` | ❌ |
| `AZURE_API_VERSION` | Azure API version | `2024-02-15-preview` | ❌ |
| `PORT` | Server port | `8000` | ❌ |
| `HOST` | Server host | `0.0.0.0` | ❌ |
| `DEBUG` | Debug mode | `True` | ❌ |

### Testing Configuration

```bash
# Test your configuration
python setup_env.py test

# Check health programmatically
curl http://localhost:8000/health
```

## Development

### Project Structure

```
backend/
├── main.py              # FastAPI application
├── config.py            # Configuration management
├── models.py            # Pydantic models
├── azure_client.py      # Azure AI client
├── setup_env.py         # Environment setup script
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

### Adding New Features

1. Add new models to `models.py`
2. Implement business logic in appropriate modules
3. Add new endpoints to `main.py`
4. Update tests if needed

### Error Handling

The API includes comprehensive error handling:
- Azure connection errors
- Invalid request validation
- Rate limiting (handled by Azure)
- Network timeouts

## Troubleshooting

### Common Issues

**Azure Connection Failed**
- Check your endpoint URL format
- Verify API key is correct
- Ensure your Azure subscription is active

**Server Won't Start**
- Check if port 8000 is available
- Verify all dependencies are installed
- Check environment variables are set

**Streaming Not Working**
- Ensure client supports Server-Sent Events (SSE)
- Check firewall settings
- Verify Azure model supports streaming

### Logs

The server logs include:
- Request/response information
- Azure API calls
- Error details
- Health check results

### Getting Help

1. Check the logs for error details
2. Verify your Azure AI Foundry setup
3. Test with the API documentation interface
4. Check network connectivity to Azure 