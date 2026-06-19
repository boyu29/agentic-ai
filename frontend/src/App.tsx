import React, { useState } from 'react';
import { ChatProvider } from './context/ChatContext';
import ChatWindow from './components/ChatWindow';
import ChatInput from './components/ChatInput';
import useChat from './hooks/useChat';

const Header: React.FC<{
  isConnected: boolean;
  isLoading: boolean;
  onClearChat: () => void;
  onCheckHealth: () => void;
  streamingEnabled: boolean;
  onStreamingChange: (enabled: boolean) => void;
}> = ({ isConnected, isLoading, onClearChat, onCheckHealth, streamingEnabled, onStreamingChange }) => {
  return (
    <div className="bg-canvas border-b border-ui-02 px-4 flex items-center justify-between" style={{ height: '48px', flexShrink: 0 }}>
      <div className="flex items-center space-x-3">
        <div className="w-6 h-6 bg-interactive-01 flex items-center justify-center">
          <span className="text-white text-xs font-semibold">AI</span>
        </div>
        <h1 className="text-base font-semibold text-text-01">Multi-Agent Assistant</h1>
      </div>

      <div className="flex items-center space-x-4">
        <label className="flex items-center space-x-2 text-xs text-text-02 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={streamingEnabled}
            onChange={(e) => onStreamingChange(e.target.checked)}
            className="sr-only"
          />
          <div
            className={`relative inline-flex h-4 w-7 items-center transition-colors ${streamingEnabled ? 'bg-interactive-01' : 'bg-ui-02'}`}
          >
            <span className={`inline-block h-3 w-3 bg-white transition-transform ${streamingEnabled ? 'translate-x-3.5' : 'translate-x-0.5'}`} />
          </div>
          <span>Stream</span>
        </label>

        <div className="flex items-center space-x-1.5 text-xs">
          <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-support-success' : 'bg-support-error'}`} />
          <span className={isConnected ? 'text-support-success' : 'text-support-error'}>
            {isConnected ? 'Connected' : 'Disconnected'}
          </span>
        </div>

        <button
          onClick={onCheckHealth}
          className="w-8 h-8 flex items-center justify-center text-text-02 hover:bg-ui-01 transition-colors"
          title="Check Health"
          aria-label="Check Health"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
          </svg>
        </button>

        <button
          onClick={onClearChat}
          disabled={isLoading}
          className={`w-8 h-8 flex items-center justify-center transition-colors ${
            isLoading ? 'text-ui-02 cursor-not-allowed' : 'text-text-02 hover:bg-ui-01'
          }`}
          title={isLoading ? 'Clear Chat unavailable while a response is loading' : 'Clear Chat'}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </button>
      </div>
    </div>
  );
};

const ChatApp: React.FC = () => {
  const { isLoading, isConnected, sendMessage, clearConversation, checkHealth } = useChat();
  const [streamingEnabled, setStreamingEnabled] = useState(true);

  const handleSendMessage = (message: string) => {
    sendMessage(message, streamingEnabled);
  };

  const handleClearChat = () => {
    if (isLoading) return;
    if (window.confirm('Are you sure you want to clear the conversation?')) {
      clearConversation();
    }
  };

  return (
    <div className="h-screen flex flex-col bg-ui-01">
      <Header
        isConnected={isConnected}
        isLoading={isLoading}
        onClearChat={handleClearChat}
        onCheckHealth={checkHealth}
        streamingEnabled={streamingEnabled}
        onStreamingChange={setStreamingEnabled}
      />
      <ChatWindow />
      <ChatInput
        onSendMessage={handleSendMessage}
        disabled={isLoading}
        isConnected={isConnected}
        placeholder={!isConnected ? 'Cannot connect to server...' : 'Ask anything...'}
      />
    </div>
  );
};

const App: React.FC = () => {
  return (
    <ChatProvider>
      <ChatApp />
    </ChatProvider>
  );
};

export default App;
