# Local AI Chat Agent

A locally hosted AI chat application with React frontend and Python backend, integrated with Azure AI Foundry.

## Project Structure

```
agentic-ai/
├── frontend/          # React chat interface
├── backend/           # Python FastAPI server
├── README.md          # This file
└── .gitignore         # Git ignore rules
```

## Quick Start

### Prerequisites

- Node.js (LTS version)
- Python 3.8+
- Azure AI Foundry access with deployed chat model
- Git

### Setup

1. Clone and navigate to the project:
```bash
git clone <repository-url>
cd agentic-ai
```

2. Set up the backend:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Azure credentials
uvicorn main:app --reload
```

3. Set up the frontend (in a new terminal):
```bash
cd frontend
npm install
npm start
```

4. Open your browser to `http://localhost:3000`

### Configuration

The backend requires Azure AI Foundry credentials in a `.env` file:

```env
AZURE_ENDPOINT=your_azure_endpoint_url
AZURE_API_KEY=your_azure_api_key
AZURE_MODEL_NAME=your_model_name
```

## Features

- 🗨️ Real-time chat interface
- 🔄 Streaming responses (if supported by model)
- ⚡ Fast and responsive UI
- 🛡️ Secure credential management
- 🔧 Easy local development setup
- 📱 Mobile-friendly design

## Technology Stack

### Frontend
- React 18+ with TypeScript
- Tailwind CSS for styling
- Axios for HTTP requests
- Modern hooks and context

### Backend
- FastAPI for high-performance API
- Azure AI SDK integration
- Pydantic for data validation
- CORS enabled for local development

## Development

### Frontend Development
```bash
cd frontend
npm run dev  # Development server with hot reload
npm run build  # Production build
npm run test  # Run tests
```

### Backend Development
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API documentation available at: `http://localhost:8000/docs`

## Architecture

```
Browser (React) → Local Backend (FastAPI) → Azure AI Foundry → Response
```

The application follows a clean separation of concerns with the frontend handling UI/UX and the backend managing AI model communication and business logic. 