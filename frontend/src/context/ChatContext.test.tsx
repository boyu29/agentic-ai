import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { ChatProvider, useChat } from './ChatContext';

type ContextActions = Pick<
  ReturnType<typeof useChat>,
  | 'addMessage'
  | 'updateMessage'
  | 'setLoading'
  | 'setError'
  | 'setConnected'
  | 'clearMessages'
  | 'removeMessage'
>;

test('keeps context action helpers stable across state updates', () => {
  const snapshots: ContextActions[] = [];

  function Probe() {
    const {
      addMessage,
      updateMessage,
      setLoading,
      setError,
      setConnected,
      clearMessages,
      removeMessage,
    } = useChat();

    snapshots.push({
      addMessage,
      updateMessage,
      setLoading,
      setError,
      setConnected,
      clearMessages,
      removeMessage,
    });

    return <button onClick={() => setError('test error')}>Update state</button>;
  }

  render(
    <ChatProvider>
      <Probe />
    </ChatProvider>
  );

  fireEvent.click(screen.getByRole('button', { name: 'Update state' }));

  const first = snapshots[0];
  const latest = snapshots[snapshots.length - 1];

  expect(latest).toEqual(first);
});

test('setError preserves an active request loading state', () => {
  function Probe() {
    const { state, setLoading, setError } = useChat();

    return (
      <>
        <button onClick={() => setLoading(true)}>Start request</button>
        <button onClick={() => setError('request failed')}>Set error</button>
        <output data-testid="state">
          {JSON.stringify({
            isLoading: state.isLoading,
            error: state.error,
          })}
        </output>
      </>
    );
  }

  render(
    <ChatProvider>
      <Probe />
    </ChatProvider>
  );

  fireEvent.click(screen.getByRole('button', { name: 'Start request' }));
  expect(screen.getByTestId('state').textContent).toBe(
    JSON.stringify({
      isLoading: true,
      error: null,
    })
  );

  fireEvent.click(screen.getByRole('button', { name: 'Set error' }));
  expect(screen.getByTestId('state').textContent).toBe(
    JSON.stringify({
      isLoading: true,
      error: 'request failed',
    })
  );
});

test('can preserve message loading during an update before finalizing by default', () => {
  function Probe() {
    const { state, addMessage, updateMessage } = useChat();
    const assistantMessage = state.messages[0];

    return (
      <>
        <button
          onClick={() =>
            addMessage({
              role: 'assistant',
              content: '',
              isLoading: true,
            })
          }
        >
          Add assistant
        </button>
        <button
          disabled={!assistantMessage}
          onClick={() =>
            updateMessage(
              assistantMessage.id,
              assistantMessage.content,
              'research-agent',
              true
            )
          }
        >
          Attach agent
        </button>
        <button
          disabled={!assistantMessage}
          onClick={() =>
            updateMessage(
              assistantMessage.id,
              'complete',
              assistantMessage.agentName
            )
          }
        >
          Complete message
        </button>
        <output data-testid="message">
          {assistantMessage
            ? JSON.stringify({
                content: assistantMessage.content,
                agentName: assistantMessage.agentName,
                isLoading: assistantMessage.isLoading,
              })
            : ''}
        </output>
      </>
    );
  }

  render(
    <ChatProvider>
      <Probe />
    </ChatProvider>
  );

  fireEvent.click(screen.getByRole('button', { name: 'Add assistant' }));
  fireEvent.click(screen.getByRole('button', { name: 'Attach agent' }));

  expect(screen.getByTestId('message').textContent).toBe(
    JSON.stringify({
      content: '',
      agentName: 'research-agent',
      isLoading: true,
    })
  );

  fireEvent.click(screen.getByRole('button', { name: 'Complete message' }));

  expect(screen.getByTestId('message').textContent).toBe(
    JSON.stringify({
      content: 'complete',
      agentName: 'research-agent',
      isLoading: false,
    })
  );
});
