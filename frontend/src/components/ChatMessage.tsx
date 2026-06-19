import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ChatMessage as ChatMessageType } from '../types';

interface ChatMessageProps {
  message: ChatMessageType;
}

const AgentTag: React.FC<{ agentName: string }> = ({ agentName }) => {
  const isPolicy = agentName.toLowerCase().includes('policy');
  return (
    <span
      className="text-[11px] px-2 py-0.5 border"
      style={
        isPolicy
          ? { background: '#dde1ff', color: '#0f62fe', borderColor: '#a6c8ff', letterSpacing: '0.16px' }
          : { background: '#f4f4f4', color: '#525252', borderColor: '#e0e0e0', letterSpacing: '0.16px' }
      }
    >
      {agentName}
    </span>
  );
};

const ChatMessage: React.FC<ChatMessageProps> = ({ message }) => {
  const isUser = message.role === 'user';
  const isAssistant = message.role === 'assistant';
  const isSystem = message.role === 'system';

  const timestamp = message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  if (isSystem) {
    return (
      <div className="flex justify-center my-4">
        <div className="bg-ui-01 text-text-02 text-xs px-4 py-2">
          {message.content}
        </div>
      </div>
    );
  }

  if (isUser) {
    return (
      <div className="flex mb-4 animate-slide-up">
        <div className="ml-auto max-w-[60%]">
          <div className="bg-canvas px-4 py-3">
            <p className="text-sm text-text-01 whitespace-pre-wrap break-words leading-relaxed">
              {message.content}
            </p>
          </div>
          <div className="flex justify-end mt-1">
            <span className="text-xs text-text-02">{timestamp}</span>
          </div>
        </div>
      </div>
    );
  }

  // Assistant message
  return (
    <div className="flex flex-col mb-4 animate-slide-up">
      <div className={`bg-canvas border-l-[3px] border-interactive-01 pl-[13px] pr-4 py-3 ${message.isLoading ? 'animate-pulse' : ''}`}>
        {message.isLoading && !message.content ? (
          <div className="flex items-center space-x-2">
            <div className="flex space-x-1">
              <div className="w-2 h-2 bg-text-02 animate-bounce" style={{ animationDelay: '0ms' }} />
              <div className="w-2 h-2 bg-text-02 animate-bounce" style={{ animationDelay: '100ms' }} />
              <div className="w-2 h-2 bg-text-02 animate-bounce" style={{ animationDelay: '200ms' }} />
            </div>
            <span className="text-sm text-text-02">Thinking…</span>
          </div>
        ) : (
          <div className="text-sm prose prose-sm max-w-none prose-gray">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                p: ({ children }) => <p className="mb-2 last:mb-0 text-text-01 leading-relaxed">{children}</p>,
                strong: ({ children }) => <strong className="font-semibold text-text-01">{children}</strong>,
                em: ({ children }) => <em className="italic text-text-02">{children}</em>,
                code: ({ children }) => <code className="bg-ui-01 text-text-01 px-1 py-0.5 font-mono text-xs">{children}</code>,
                pre: ({ children }) => <pre className="bg-ui-01 p-3 overflow-x-auto mb-2 font-mono">{children}</pre>,
                ul: ({ children }) => <ul className="list-disc list-inside mb-2 space-y-1">{children}</ul>,
                ol: ({ children }) => <ol className="list-decimal list-inside mb-2 space-y-1">{children}</ol>,
                li: ({ children }) => <li className="text-text-01">{children}</li>,
                blockquote: ({ children }) => <blockquote className="border-l-4 border-ui-02 pl-4 italic text-text-02 mb-2">{children}</blockquote>,
                h1: ({ children }) => <h1 className="text-base font-semibold text-text-01 mb-2">{children}</h1>,
                h2: ({ children }) => <h2 className="text-sm font-semibold text-text-01 mb-2">{children}</h2>,
                h3: ({ children }) => <h3 className="text-sm font-semibold text-text-01 mb-1">{children}</h3>,
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        )}
      </div>
      <div className="flex items-center gap-2 mt-1">
        {isAssistant && message.agentName && (
          <AgentTag agentName={message.agentName} />
        )}
        <span className="text-xs text-text-02">{timestamp}</span>
      </div>
    </div>
  );
};

export default ChatMessage;
