import { parseSSELine, SSEParser } from './sse';

test('parses agent_name from first chunk', () => {
  const line =
    'data: {"object":"chat.completion.chunk","choices":[{"delta":{"role":"assistant","content":""},"index":0}],"agent_name":"PolicyAgent"}';

  expect(parseSSELine(line)).toEqual({
    content: '',
    agentName: 'PolicyAgent',
  });
});

test('parses content delta', () => {
  const line =
    'data: {"choices":[{"delta":{"content":"Hello"},"index":0}]}';

  expect(parseSSELine(line)).toEqual({
    content: 'Hello',
    agentName: undefined,
  });
});

test('detects DONE', () => {
  expect(parseSSELine('data: [DONE]')).toEqual({ done: true });
});

test('parses a structured streaming error', () => {
  expect(
    parseSSELine(
      'data: {"error":{"message":"Streaming completion failed"}}'
    )
  ).toEqual({ error: 'Streaming completion failed' });
});

test('ignores non-data lines', () => {
  expect(parseSSELine('')).toBeNull();
  expect(parseSSELine(': keep-alive')).toBeNull();
});

test('returns null on malformed json', () => {
  expect(parseSSELine('data: {not json')).toBeNull();
});

test('buffers JSON split across network chunks', () => {
  const parser = new SSEParser();

  expect(
    parser.push('data: {"choices":[{"delta":{"content":"Hel')
  ).toEqual([]);
  expect(parser.push('lo"},"index":0}]}\n\n')).toEqual([
    { content: 'Hello', agentName: undefined },
  ]);
});

test('parses multiple events from one network chunk', () => {
  const parser = new SSEParser();

  expect(
    parser.push(
      [
        'data: {"choices":[{"delta":{"content":"Hi"},"index":0}]}',
        '',
        'data: [DONE]',
        '',
        '',
      ].join('\r\n')
    )
  ).toEqual([
    { content: 'Hi', agentName: undefined },
    { done: true },
  ]);
});
