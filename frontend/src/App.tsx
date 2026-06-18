import React, { useState } from 'react';
import { ChatProvider } from './context/ChatContext';
import ChatWindow from './components/ChatWindow';
import ChatInput from './components/ChatInput';
import useChat from './hooks/useChat';

// Header component
const Header: React.FC<{ 
  isConnected: boolean;
  isLoading: boolean;
  onClearChat: () => void;
  onCheckHealth: () => void;
}> = ({ isConnected, isLoading, onClearChat, onCheckHealth }) => {
  return (
    <div className="bg-white border-b border-gray-200 px-6 py-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
            <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
          </div>
          <div>
            <h1 className="text-lg font-semibold text-gray-900">Multi-Agent Chat</h1>
            <p className="text-sm text-gray-500">Powered by Databricks</p>
          </div>
        </div>
        
        <div className="flex items-center space-x-3">
          {/* Connection Status */}
          <div className={`flex items-center space-x-2 px-3 py-1 rounded-full text-sm ${
            isConnected 
              ? 'bg-green-100 text-green-800' 
              : 'bg-red-100 text-red-800'
          }`}>
            <div className={`w-2 h-2 rounded-full ${
              isConnected ? 'bg-green-500' : 'bg-red-500'
            }`}></div>
            <span>{isConnected ? 'Connected' : 'Disconnected'}</span>
          </div>
          
          {/* Action Buttons */}
          <button
            onClick={onCheckHealth}
            className="px-3 py-1 text-sm text-gray-600 hover:text-gray-800 hover:bg-gray-100 rounded-md transition-colors"
            title="Check Health"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
            </svg>
          </button>
          
          <button
            onClick={onClearChat}
            disabled={isLoading}
            className={`px-3 py-1 text-sm rounded-md transition-colors ${
              isLoading
                ? 'text-gray-300 cursor-not-allowed'
                : 'text-gray-600 hover:text-gray-800 hover:bg-gray-100'
            }`}
            title={
              isLoading
                ? 'Clear Chat unavailable while a response is loading'
                : 'Clear Chat'
            }
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  );
};

// Main Chat Component
const ChatApp: React.FC = () => {
  const { 
    isLoading, 
    isConnected, 
    sendMessage, 
    clearConversation, 
    checkHealth 
  } = useChat();

  const [streamingEnabled, setStreamingEnabled] = useState(true);

  const handleSendMessage = (message: string) => {
    sendMessage(message, streamingEnabled);
  };

  const handleClearChat = () => {
    if (isLoading) {
      return;
    }

    if (window.confirm('Are you sure you want to clear the conversation?')) {
      clearConversation();
    }
  };

  const handleCheckHealth = async () => {
    await checkHealth();
  };

  return (
    <div className="h-screen flex flex-col bg-gray-50">
      <Header 
        isConnected={isConnected}
        isLoading={isLoading}
        onClearChat={handleClearChat}
        onCheckHealth={handleCheckHealth}
      />
      
      <ChatWindow />
      
      <ChatInput 
        onSendMessage={handleSendMessage}
        disabled={isLoading}
        isConnected={isConnected}
        placeholder={
          !isConnected 
            ? "Cannot connect to server..." 
            : isLoading
            ? "Sending message..."
            : "Type your message..."
        }
      />
      
      <div className="px-6 py-2 bg-white border-t border-gray-200">
        <label className="flex items-center space-x-2 text-sm text-gray-600">
          <input
            type="checkbox"
            checked={streamingEnabled}
            onChange={(e) => setStreamingEnabled(e.target.checked)}
            className="rounded"
          />
          <span>Enable streaming responses</span>
        </label>
      </div>
    </div>
  );
};

// Root App Component
const App: React.FC = () => {
  return (
    <ChatProvider>
      <ChatApp />
    </ChatProvider>
  );
};

export default App;
