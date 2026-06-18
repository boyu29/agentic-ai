import React, { ReactNode } from 'react';
import { act, renderHook, waitFor } from '@testing-library/react';
import { ChatProvider } from '../context/ChatContext';
import ApiService from '../services/api';
import useChat from './useChat';

jest.mock('../services/api', () => ({
  __esModule: true,
  default: {
    testConnection: jest.fn(),
    checkHealth: jest.fn(),
    sendStreamingMessage: jest.fn(),
    sendMessage: jest.fn(),
  },
}));

function wrapper({ children }: { children: ReactNode }) {
  return <ChatProvider>{children}</ChatProvider>;
}

function mockHealthyBackend() {
  jest.spyOn(ApiService, 'testConnection').mockResolvedValue(true);
  jest.spyOn(ApiService, 'checkHealth').mockResolvedValue({
    status: 'healthy',
    databricks_connection: true,
    timestamp: '2026-06-18T00:00:00Z',
    version: 'test',
  });
}

afterEach(() => {
  jest.restoreAllMocks();
});

test('keeps an empty streaming assistant message loading after agent metadata until the stream completes', async () => {
  mockHealthyBackend();

  let completeStream!: () => void;
  const streamCompletion = new Promise<void>((resolve) => {
    completeStream = resolve;
  });

  jest
    .spyOn(ApiService, 'sendStreamingMessage')
    .mockImplementation(async (_request, _onChunk, onAgent) => {
      onAgent?.('research-agent');
      await streamCompletion;
    });

  const { result } = renderHook(() => useChat(), { wrapper });

  let sendPromise!: Promise<void>;
  act(() => {
    sendPromise = result.current.sendMessage('hello');
  });

  await waitFor(() => {
    expect(result.current.messages).toHaveLength(2);
  });

  expect(result.current.messages[1]).toMatchObject({
    role: 'assistant',
    content: '',
    isLoading: true,
    agentName: 'research-agent',
  });

  await act(async () => {
    completeStream();
    await sendPromise;
  });

  expect(result.current.messages[1]).toMatchObject({
    role: 'assistant',
    content: '',
    isLoading: false,
    agentName: 'research-agent',
  });
});

test('keeps agent metadata when streamed content updates the assistant message', async () => {
  mockHealthyBackend();

  let emitChunk!: (chunk: string) => void;
  let completeStream!: () => void;
  const streamCompletion = new Promise<void>((resolve) => {
    completeStream = resolve;
  });

  jest
    .spyOn(ApiService, 'sendStreamingMessage')
    .mockImplementation(async (_request, onChunk, onAgent) => {
      emitChunk = onChunk;
      onAgent?.('research-agent');
      await streamCompletion;
    });

  const { result } = renderHook(() => useChat(), { wrapper });

  let sendPromise!: Promise<void>;
  act(() => {
    sendPromise = result.current.sendMessage('hello');
  });

  await waitFor(() => {
    expect(result.current.messages[1]).toMatchObject({
      content: '',
      isLoading: true,
      agentName: 'research-agent',
    });
  });

  act(() => {
    emitChunk('partial response');
  });

  expect(result.current.messages[1]).toMatchObject({
    content: 'partial response',
    isLoading: false,
    agentName: 'research-agent',
  });

  await act(async () => {
    completeStream();
    await sendPromise;
  });

  expect(result.current.messages[1]).toMatchObject({
    content: 'partial response',
    isLoading: false,
    agentName: 'research-agent',
  });
});

test('finalizes the exact streaming assistant placeholder when the stream errors', async () => {
  mockHealthyBackend();

  let rejectStream!: (error: Error) => void;
  const streamCompletion = new Promise<void>((_resolve, reject) => {
    rejectStream = reject;
  });

  jest
    .spyOn(ApiService, 'sendStreamingMessage')
    .mockImplementation(async () => {
      await streamCompletion;
    });
  jest.spyOn(console, 'error').mockImplementation(() => undefined);

  const { result } = renderHook(() => useChat(), { wrapper });

  await waitFor(() => {
    expect(result.current.isConnected).toBe(true);
  });

  let sendPromise!: Promise<void>;
  act(() => {
    sendPromise = result.current.sendMessage('hello');
  });

  await waitFor(() => {
    expect(result.current.messages).toHaveLength(2);
  });

  const assistantPlaceholderId = result.current.messages[1].id;

  await act(async () => {
    rejectStream(new Error('stream exploded'));
    await sendPromise;
  });

  expect(result.current.messages).toHaveLength(2);
  expect(
    result.current.messages.find(({ id }) => id === assistantPlaceholderId)
  ).toMatchObject({
    role: 'assistant',
    content: 'Sorry, I encountered an error while processing your request.',
    isLoading: false,
  });
  expect(result.current.error).toBe('stream exploded');
  expect(result.current.isLoading).toBe(false);
});

test('ignores a second send while the first request is still in flight', async () => {
  mockHealthyBackend();

  let completeStream!: () => void;
  const streamCompletion = new Promise<void>((resolve) => {
    completeStream = resolve;
  });

  const sendStreamingMessage = jest
    .spyOn(ApiService, 'sendStreamingMessage')
    .mockImplementation(async () => {
      await streamCompletion;
    });
  const sendMessage = jest
    .spyOn(ApiService, 'sendMessage')
    .mockResolvedValue({
      content: 'duplicate response',
    });

  const { result } = renderHook(() => useChat(), { wrapper });

  await waitFor(() => {
    expect(result.current.isConnected).toBe(true);
  });

  let firstSendPromise!: Promise<void>;
  let secondSendPromise!: Promise<void>;
  act(() => {
    firstSendPromise = result.current.sendMessage('first request');
    secondSendPromise = result.current.sendMessage('second request', false);
  });

  await act(async () => {
    await secondSendPromise;
  });

  const pendingMessages = result.current.messages;
  const isLoadingWhileFirstRequestIsPending = result.current.isLoading;

  await act(async () => {
    completeStream();
    await firstSendPromise;
  });

  expect(sendStreamingMessage).toHaveBeenCalledTimes(1);
  expect(sendMessage).not.toHaveBeenCalled();
  expect(pendingMessages).toHaveLength(2);
  expect(pendingMessages.map(({ role, content }) => ({ role, content }))).toEqual([
    { role: 'user', content: 'first request' },
    { role: 'assistant', content: '' },
  ]);
  expect(isLoadingWhileFirstRequestIsPending).toBe(true);
  expect(result.current.messages).toHaveLength(2);
  expect(result.current.isLoading).toBe(false);
});

test('stays disconnected when health reports no Databricks connection', async () => {
  jest.spyOn(ApiService, 'testConnection').mockResolvedValue(true);
  jest.spyOn(ApiService, 'checkHealth').mockResolvedValue({
    status: 'healthy',
    databricks_connection: false,
    timestamp: '2026-06-18T00:00:00Z',
    version: 'test',
  });

  const { result } = renderHook(() => useChat(), { wrapper });

  await waitFor(() => {
    expect(result.current.error).toBe(
      'Databricks connection is unavailable. Please check the server configuration.'
    );
  });

  expect(result.current.isConnected).toBe(false);
});

test('stays disconnected when backend health is degraded', async () => {
  jest.spyOn(ApiService, 'testConnection').mockResolvedValue(true);
  jest.spyOn(ApiService, 'checkHealth').mockResolvedValue({
    status: 'degraded',
    databricks_connection: true,
    timestamp: '2026-06-18T00:00:00Z',
    version: 'test',
  });

  const { result } = renderHook(() => useChat(), { wrapper });

  await waitFor(() => {
    expect(result.current.error).toBe(
      'Backend service health is degraded. Please check the server configuration.'
    );
  });

  expect(result.current.isConnected).toBe(false);
});
