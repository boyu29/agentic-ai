import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import App from './App';
import useChat from './hooks/useChat';

jest.mock('./hooks/useChat', () => ({
  __esModule: true,
  default: jest.fn(),
}));
jest.mock('./components/ChatWindow', () => () => null);

const mockedUseChat = useChat as jest.MockedFunction<typeof useChat>;

test('passes the selected streaming mode when sending messages', () => {
  const sendMessage = jest.fn();

  mockedUseChat.mockReturnValue({
    messages: [],
    isLoading: false,
    error: null,
    isConnected: true,
    sendMessage,
    clearConversation: jest.fn(),
    retryLastMessage: jest.fn(),
    checkHealth: jest.fn(),
    setError: jest.fn(),
  });

  render(<App />);

  const messageInput = screen.getByPlaceholderText('Type your message...');
  const form = messageInput.closest('form');
  expect(form).not.toBeNull();

  fireEvent.change(messageInput, { target: { value: 'stream this' } });
  fireEvent.submit(form!);
  expect(sendMessage).toHaveBeenLastCalledWith('stream this', true);

  fireEvent.click(
    screen.getByRole('checkbox', { name: 'Enable streaming responses' })
  );
  fireEvent.change(messageInput, { target: { value: 'do not stream this' } });
  fireEvent.submit(form!);

  expect(sendMessage).toHaveBeenLastCalledWith('do not stream this', false);
});

test('disables and styles clear chat while a request is loading', () => {
  mockedUseChat.mockReturnValue({
    messages: [],
    isLoading: true,
    error: null,
    isConnected: true,
    sendMessage: jest.fn(),
    clearConversation: jest.fn(),
    retryLastMessage: jest.fn(),
    checkHealth: jest.fn(),
    setError: jest.fn(),
  });

  render(<App />);

  const clearButton = screen.getByTitle(
    'Clear Chat unavailable while a response is loading'
  );

  expect(clearButton).toBeDisabled();
  expect(clearButton).toHaveClass('text-gray-300', 'cursor-not-allowed');
});

test('guards clear chat if its handler is invoked while loading', () => {
  const clearConversation = jest.fn();
  const confirm = jest.spyOn(window, 'confirm').mockReturnValue(true);

  mockedUseChat.mockReturnValue({
    messages: [],
    isLoading: true,
    error: null,
    isConnected: true,
    sendMessage: jest.fn(),
    clearConversation,
    retryLastMessage: jest.fn(),
    checkHealth: jest.fn(),
    setError: jest.fn(),
  });

  render(<App />);

  const clearButton = screen.getByTitle(/Clear Chat/);
  clearButton.removeAttribute('disabled');
  fireEvent.click(clearButton);

  expect(confirm).not.toHaveBeenCalled();
  expect(clearConversation).not.toHaveBeenCalled();

  confirm.mockRestore();
});
