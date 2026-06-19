import React, { useEffect, useRef } from 'react';
import { useChat } from '../context/ChatContext';
import ChatMessage from './ChatMessage';

const ChatWindow: React.FC = () => {
  const { state } = useChat();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [state.messages]);

  if (state.messages.length === 0 && !state.isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center bg-ui-01">
        <div style={{ width: '60%', margin: '0 auto' }}>
          <h2
            className="text-text-01 font-semibold"
            style={{ fontSize: '28px', lineHeight: '1.25', marginBottom: '12px' }}
          >
            Ask anything.
          </h2>
          <p className="text-text-02" style={{ fontSize: '16px', lineHeight: '1.5' }}>
            I can have a conversation or search your company's documents — sometimes both.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto bg-ui-01 p-4">
      <div style={{ width: '60%', margin: '0 auto' }}>
        {state.messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}

        {state.isLoading && state.messages.filter((m) => m.isLoading).length === 0 && (
          <div className="flex flex-col mb-4">
            <div className="bg-canvas border-l-[3px] border-interactive-01 pl-[13px] pr-4 py-3">
              <div className="flex items-center space-x-2">
                <div className="flex space-x-1">
                  <div className="w-2 h-2 bg-text-02 animate-bounce" style={{ animationDelay: '0ms' }} />
                  <div className="w-2 h-2 bg-text-02 animate-bounce" style={{ animationDelay: '100ms' }} />
                  <div className="w-2 h-2 bg-text-02 animate-bounce" style={{ animationDelay: '200ms' }} />
                </div>
                <span className="text-sm text-text-02">Thinking…</span>
              </div>
            </div>
          </div>
        )}

        {state.error && (
          <div className="flex items-center space-x-2 mb-4 px-4 py-3 border border-support-error bg-[#fff1f1]">
            <svg className="w-4 h-4 text-support-error flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-sm text-support-error">{state.error}</p>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>
    </div>
  );
};

export default ChatWindow; 