#!/usr/bin/env python3
"""
Setup script for Local AI Chat Agent Backend

This script helps users set up their environment configuration
for connecting to Azure AI Foundry.
"""

import os
import sys
from pathlib import Path

def collect_azure_ai_foundry_config():
    """Collect Azure AI Foundry configuration from user input."""
    print("🚀 Azure AI Foundry Configuration Setup")
    print("=" * 50)
    
    print("\n📋 You'll need the following information from your Azure AI Foundry project:")
    print("   1. Project Endpoint (from your model deployment)")
    print("   2. API Key (from Keys and Endpoint section)")
    print("   3. Model Deployment Name")
    print("\n💡 To find these:")
    print("   • Go to Azure AI Foundry portal (ai.azure.com)")
    print("   • Navigate to your project → Deployments")
    print("   • Click on your model deployment")
    print("   • Copy the Endpoint and Key from the details page")
    
    # Azure AI Foundry Endpoint
    while True:
        azure_endpoint = input("\n🔗 Enter your Azure AI Foundry Endpoint: ").strip()
        if not azure_endpoint:
            print("❌ Endpoint cannot be empty. Please try again.")
            continue
        
        # Validate endpoint format
        if not (azure_endpoint.startswith("https://") and 
                ("models.ai.azure.com" in azure_endpoint or "openai.azure.com" in azure_endpoint)):
            print("⚠️  Warning: This doesn't look like a valid Azure AI Foundry endpoint.")
            print("   Expected format: https://YOUR-PROJECT-NAME.REGION.models.ai.azure.com/")
            confirm = input("   Continue anyway? (y/n): ").lower()
            if confirm != 'y':
                continue
        
        # Ensure endpoint ends with /
        if not azure_endpoint.endswith('/'):
            azure_endpoint += '/'
        break
    
    # API Key
    while True:
        azure_api_key = input("\n🔑 Enter your Azure AI Foundry API Key: ").strip()
        if not azure_api_key:
            print("❌ API Key cannot be empty. Please try again.")
            continue
        break
    
    # Model Deployment Name
    print("\n📝 Model Deployment Name (this is the name you gave when deploying the model)")
    print("   Common examples: gpt-4o, gpt-4o-deployment, my-gpt4o-model")
    azure_model_name = input("🤖 Enter your Model Deployment Name [gpt-4o]: ").strip()
    if not azure_model_name:
        azure_model_name = "gpt-4o"
    
    # API Version
    azure_api_version = "2024-04-01-preview"  # Latest stable version
    
    # Server Configuration
    port = "8000"
    host = "0.0.0.0"
    debug = "True"
    
    return {
        'azure_endpoint': azure_endpoint,
        'azure_api_key': azure_api_key,
        'azure_model_name': azure_model_name,
        'azure_api_version': azure_api_version,
        'port': port,
        'host': host,
        'debug': debug
    }

def create_env_file(config):
    """Create .env file with the provided configuration."""
    env_content = f"""# Azure AI Foundry Configuration
AZURE_ENDPOINT={config['azure_endpoint']}
AZURE_API_KEY={config['azure_api_key']}
AZURE_MODEL_NAME={config['azure_model_name']}
AZURE_API_VERSION={config['azure_api_version']}

# Server Configuration
PORT={config['port']}
HOST={config['host']}
DEBUG={config['debug']}

# CORS Configuration (for local development)
CORS_ORIGINS_STR=http://localhost:3000,http://127.0.0.1:3000
"""
    
    # Write to .env file
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print(f"\n✅ Configuration saved to .env file!")
    return True

def test_configuration():
    """Test the configuration by loading it."""
    try:
        from config import settings
        
        print("\n🧪 Testing configuration...")
        
        # Validate configuration
        if settings.validate_azure_config():
            print("✅ Configuration test passed!")
            return True
        else:
            print("❌ Configuration test failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error testing configuration: {e}")
        return False

def main():
    """Main setup function."""
    print("🔧 Azure AI Foundry Backend Setup")
    print("=" * 40)
    
    # Check if we're in the right directory
    if not os.path.exists('config.py'):
        print("❌ Error: config.py not found. Make sure you're in the backend directory.")
        sys.exit(1)
    
    # Check for existing .env file
    if os.path.exists('.env'):
        response = input("\n⚠️  .env file already exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("Setup cancelled.")
            sys.exit(0)
    
    try:
        # Collect configuration
        config = collect_azure_ai_foundry_config()
        
        # Create .env file
        create_env_file(config)
        
        # Test configuration
        if test_configuration():
            print("\n🎉 Setup completed successfully!")
            print("\n📋 Next steps:")
            print("   1. Start the backend: uvicorn main:app --reload")
            print("   2. Visit http://localhost:8000/health to verify it's working")
            print("   3. Check http://localhost:8000/docs for API documentation")
        else:
            print("\n⚠️  Setup completed but configuration test failed.")
            print("   Please check your credentials and try again.")
        
    except KeyboardInterrupt:
        print("\n\n🛑 Setup cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Check if this is a test run
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_configuration()
    else:
        main() 