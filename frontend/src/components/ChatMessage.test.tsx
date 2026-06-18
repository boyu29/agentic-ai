import React from 'react';
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import ChatMessage from './ChatMessage';
import { ChatMessage as ChatMessageType } from '../types';

jest.mock('react-markdown', () => ({
  __esModule: true,
  default: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

jest.mock('remark-gfm', () => ({
  __esModule: true,
  default: () => undefined,
}));

function makeMessage(
  overrides: Partial<ChatMessageType> = {}
): ChatMessageType {
  return {
    id: '1',
    role: 'assistant',
    content: 'You get 15 days of PTO.',
    timestamp: new Date('2026-06-18T12:00:00Z'),
    ...overrides,
  };
}

test('renders agent badge for assistant message with agentName', () => {
  render(
    <ChatMessage message={makeMessage({ agentName: 'PolicyAgent' })} />
  );

  expect(screen.getByText('PolicyAgent')).toBeInTheDocument();
});

test('does not render an agent badge when agentName is missing', () => {
  render(<ChatMessage message={makeMessage()} />);

  expect(screen.queryByText('PolicyAgent')).not.toBeInTheDocument();
});

test('does not render an agent badge on a user message', () => {
  render(
    <ChatMessage
      message={makeMessage({
        role: 'user',
        content: 'hi',
        agentName: 'PolicyAgent',
      })}
    />
  );

  expect(screen.queryByText('PolicyAgent')).not.toBeInTheDocument();
});
