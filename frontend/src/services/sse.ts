export interface ParsedSSEChunk {
  content?: string;
  agentName?: string;
  error?: string;
  done?: boolean;
}

interface ChatCompletionChunk {
  agent_name?: unknown;
  error?: {
    message?: unknown;
  };
  choices?: Array<{
    delta?: {
      content?: unknown;
    };
  }>;
}

export function parseSSELine(line: string): ParsedSSEChunk | null {
  if (!line.startsWith('data:')) {
    return null;
  }

  const data = line.slice(5).trim();
  if (data === '[DONE]') {
    return { done: true };
  }

  try {
    const json = JSON.parse(data) as ChatCompletionChunk;
    if (typeof json.error?.message === 'string') {
      return { error: json.error.message };
    }

    const content =
      typeof json.choices?.[0]?.delta?.content === 'string'
        ? json.choices[0].delta.content
        : undefined;
    const agentName =
      typeof json.agent_name === 'string' ? json.agent_name : undefined;

    return { content, agentName };
  } catch {
    return null;
  }
}

export class SSEParser {
  private buffer = '';

  push(chunk: string): ParsedSSEChunk[] {
    this.buffer += chunk;

    const lines = this.buffer.split(/\r?\n/);
    this.buffer = lines.pop() || '';

    return lines.reduce<ParsedSSEChunk[]>((parsedChunks, line) => {
      const parsed = parseSSELine(line);
      if (parsed) {
        parsedChunks.push(parsed);
      }
      return parsedChunks;
    }, []);
  }

  finish(chunk: string = ''): ParsedSSEChunk[] {
    this.buffer += chunk;
    const finalLine = this.buffer;
    this.buffer = '';

    if (!finalLine) {
      return [];
    }

    const parsed = parseSSELine(finalLine);
    return parsed ? [parsed] : [];
  }
}
