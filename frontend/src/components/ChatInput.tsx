import React, { useState, useRef, useEffect } from 'react';

interface ChatInputProps {
  onSendMessage: (message: string) => void;
  disabled?: boolean;
  placeholder?: string;
  isConnected?: boolean;
}

const ChatInput: React.FC<ChatInputProps> = ({
  onSendMessage,
  disabled = false,
  placeholder = 'Ask anything...',
  isConnected = true,
}) => {
  const [message, setMessage] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [message]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (message.trim() && !disabled && isConnected) {
      onSendMessage(message.trim());
      setMessage('');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const canSend = !disabled && !!message.trim() && isConnected;

  return (
    <div className="bg-canvas border-t border-ui-02 pt-3 pb-2" style={{ flexShrink: 0 }}>
      <div style={{ width: '60%', margin: '0 auto' }}>
        <form onSubmit={handleSubmit} className="flex items-end gap-2">
          <div className="flex-1">
            <textarea
              ref={textareaRef}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              disabled={!isConnected}
              rows={1}
              aria-label="Message input"
              className="w-full px-3 py-3 border border-ui-02 bg-canvas text-text-01 text-sm resize-none overflow-y-auto disabled:bg-ui-01 disabled:cursor-not-allowed"
              style={{ maxHeight: '128px', minHeight: '44px', fontFamily: 'IBM Plex Sans, sans-serif', display: 'block' }}
            />
          </div>
          <button
            type="submit"
            disabled={!canSend}
            aria-label="Send message"
            className="flex-shrink-0 flex items-center justify-center transition-colors"
            style={{
              width: '44px',
              height: '44px',
              background: canSend ? '#0f62fe' : '#e0e0e0',
              color: canSend ? '#ffffff' : '#525252',
              cursor: canSend ? 'pointer' : 'not-allowed',
            }}
          >
            {disabled && isConnected ? (
              <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
            ) : (
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
              </svg>
            )}
          </button>
        </form>
        <p className="text-xs text-text-02 mt-1.5">Shift+Enter for a new line</p>
      </div>
    </div>
  );
};

export default ChatInput;