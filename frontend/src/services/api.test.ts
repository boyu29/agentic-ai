import ApiService from './api';
import { ApiError, ChatRequest } from '../types';
import { TextDecoder as NodeTextDecoder } from 'util';

jest.mock('axios', () => ({
  __esModule: true,
  default: {
    create: () => ({
      interceptors: {
        response: {
          use: jest.fn(),
        },
      },
      get: jest.fn(),
      post: jest.fn(),
    }),
  },
}));

const originalFetch = global.fetch;
const originalTextDecoder = global.TextDecoder;

afterEach(() => {
  global.fetch = originalFetch;
});

beforeAll(() => {
  global.TextDecoder = NodeTextDecoder as typeof TextDecoder;
});

afterAll(() => {
  global.TextDecoder = originalTextDecoder;
});

function encode(value: string): Uint8Array {
  return Uint8Array.from(value, (character) => character.charCodeAt(0));
}

function streamingResponse(...chunks: string[]): Response {
  const reads = [
    ...chunks.map((chunk) => ({
      done: false,
      value: encode(chunk),
    })),
    { done: true, value: undefined },
  ];

  return {
    ok: true,
    status: 200,
    body: {
      getReader: () => ({
        read: jest.fn().mockImplementation(() =>
          Promise.resolve(reads.shift() || { done: true, value: undefined })
        ),
      }),
    },
  } as unknown as Response;
}

test('streaming failures reject with an Error carrying the HTTP status', async () => {
  global.fetch = jest.fn().mockResolvedValue({
    ok: false,
    status: 503,
  } as Response);

  const request: ChatRequest = {
    message: 'hello',
    conversation_history: [],
  };

  let caught: unknown;
  try {
    await ApiService.sendStreamingMessage(request, () => undefined);
  } catch (error) {
    caught = error;
  }

  expect(caught).toBeInstanceOf(Error);
  expect(caught).toMatchObject({
    message: 'HTTP error! status: 503',
    status: 503,
  });
});

test('structured SSE errors reject with ApiError', async () => {
  global.fetch = jest.fn().mockResolvedValue(
    streamingResponse(
      'data: {"error":{"message":"Streaming completion failed"}}\n\n'
    )
  );

  const request: ChatRequest = {
    message: 'hello',
    conversation_history: [],
  };

  const result = ApiService.sendStreamingMessage(request, () => undefined);

  await expect(result).rejects.toBeInstanceOf(ApiError);
  await expect(result).rejects.toEqual(
    expect.objectContaining({
      name: 'ApiError',
      message: 'Streaming completion failed',
      status: 502,
    })
  );
});

test('raw EOF without DONE rejects with a truncation ApiError', async () => {
  global.fetch = jest.fn().mockResolvedValue(
    streamingResponse(
      'data: {"choices":[{"delta":{"content":"partial"},"index":0}]}\n\n'
    )
  );
  const onChunk = jest.fn();

  const result = ApiService.sendStreamingMessage(
    { message: 'hello', conversation_history: [] },
    onChunk
  );

  await expect(result).rejects.toBeInstanceOf(ApiError);
  await expect(result).rejects.toEqual(
    expect.objectContaining({
      name: 'ApiError',
      message: 'Streaming response ended before [DONE]',
      status: 502,
    })
  );
  expect(onChunk).toHaveBeenCalledWith('partial');
});

test('DONE completes a successful streaming response', async () => {
  global.fetch = jest.fn().mockResolvedValue(
    streamingResponse(
      [
        'data: {"choices":[{"delta":{"content":"complete"},"index":0}]}',
        '',
        'data: [DONE]',
        '',
      ].join('\n')
    )
  );
  const onChunk = jest.fn();

  await expect(
    ApiService.sendStreamingMessage(
      { message: 'hello', conversation_history: [] },
      onChunk
    )
  ).resolves.toBeUndefined();
  expect(onChunk).toHaveBeenCalledWith('complete');
});
