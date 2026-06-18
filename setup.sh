#!/bin/bash

# Databricks Multi-Agent Chat Setup Script
# This script helps set up both frontend and backend components

set -e

echo "🚀 Databricks Multi-Agent Chat Setup Script"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Python
    if command_exists python3; then
        PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
        print_success "Python 3 found: $PYTHON_VERSION"
    else
        print_error "Python 3 is required but not found. Please install Python 3.10 or higher."
        exit 1
    fi
    
    # Check Node.js
    if command_exists node; then
        NODE_VERSION=$(node --version)
        print_success "Node.js found: $NODE_VERSION"
    else
        print_error "Node.js is required but not found. Please install Node.js 16 or higher."
        exit 1
    fi
    
    # Check npm
    if command_exists npm; then
        NPM_VERSION=$(npm --version)
        print_success "npm found: $NPM_VERSION"
    else
        print_error "npm is required but not found."
        exit 1
    fi
    
    echo ""
}

# Setup backend
setup_backend() {
    print_status "Setting up backend..."
    
    cd backend
    
    # Create virtual environment
    print_status "Creating Python virtual environment..."
    python3 -m venv venv
    
    # Activate virtual environment
    print_status "Activating virtual environment..."
    source venv/bin/activate
    
    # Install dependencies
    print_status "Installing Python dependencies..."
    pip install -r requirements.txt
    
    print_success "Backend dependencies installed!"
    
    # Run environment setup
    print_status "Running environment configuration..."
    python setup_env.py
    
    cd ..
    echo ""
}

# Setup frontend
setup_frontend() {
    print_status "Setting up frontend..."
    
    cd frontend
    
    # Install dependencies
    print_status "Installing Node.js dependencies..."
    npm install
    
    print_success "Frontend dependencies installed!"
    
    cd ..
    echo ""
}

# Main setup function
main() {
    echo "This script will help you set up Databricks Multi-Agent Chat."
    echo "It will install dependencies for both frontend and backend."
    echo ""
    
    read -p "Continue with setup? (y/N): " -n 1 -r
    echo ""
    
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Setup cancelled."
        exit 0
    fi
    
    echo ""
    
    # Check prerequisites
    check_prerequisites
    
    # Setup components
    print_status "Starting setup process..."
    echo ""
    
    # Ask what to set up
    echo "What would you like to set up?"
    echo "1) Both frontend and backend (recommended)"
    echo "2) Backend only"
    echo "3) Frontend only"
    echo ""
    
    read -p "Enter your choice (1-3): " -n 1 -r
    echo ""
    echo ""
    
    case $REPLY in
        1)
            setup_backend
            setup_frontend
            ;;
        2)
            setup_backend
            ;;
        3)
            setup_frontend
            ;;
        *)
            print_error "Invalid choice. Exiting."
            exit 1
            ;;
    esac
    
    # Show next steps
    echo ""
    print_success "Setup completed!"
    echo ""
    echo "Next steps:"
    echo ""
    echo "1. Configure or review your Databricks workspace, model serving,"
    echo "   embedding, and Vector Search settings in backend/.env"
    echo ""
    echo "2. Start the backend server:"
    echo "   cd backend"
    echo "   source venv/bin/activate"
    echo "   uvicorn main:app --reload"
    echo ""
    echo "3. Start the frontend (in a new terminal):"
    echo "   cd frontend"
    echo "   npm start"
    echo ""
    echo "4. Open your browser to http://localhost:3000"
    echo ""
    print_status "Happy chatting! 🎉"
}

# Run main function
main
