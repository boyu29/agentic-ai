import axios, { AxiosResponse } from 'axios';
import {
  ApiError,
  ChatRequest,
  ChatResponse,
  HealthCheckResponse,
} from '../types';
import { ParsedSSEChunk, SSEParser } from './sse';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

interface OpenAIChatCompletionResponse {
  choices?: Array<{
    message?: {
      content?: unknown;
    };
  }>;
  agent_name?: unknown;
}

function normalizeApiError(
  error: unknown,
  fallbackMessage: string,
  fallbackStatus?: number
): ApiError {
  if (error instanceof ApiError) {
    return error;
  }
  if (error instanceof Error) {
    return new ApiError(error.message || fallbackMessage, fallbackStatus);
  }
  return new ApiError(fallbackMessage, fallbackStatus);
}

function buildOpenAIMessages(request: ChatRequest) {
  return [
    ...(request.conversation_history || []).map((message) => ({
      role: message.role,
      content: message.content,
    })),
    {
      role: 'user' as const,
      content: request.message,
    },
  ];
}

// Create axios instance with default configuration
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 seconds timeout
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add response interceptor for error handling
apiClient.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error) => {
    const apiError = new ApiError(
      error.message || 'An unexpected error occurred',
      error.response?.status,
      error.response?.data?.detail || error.response?.data?.error
    );
    
    console.error('API Error:', apiError);
    return Promise.reject(apiError);
  }
);

export class ApiService {
  /**
   * Send a chat message to the AI
   */
  static async sendMessage(request: ChatRequest): Promise<ChatResponse> {
    try {
      const response = await apiClient.post<OpenAIChatCompletionResponse>(
        '/v1/chat/completions',
        {
          model: 'default',
          messages: buildOpenAIMessages(request),
          stream: false,
        }
      );
      const content = response.data.choices?.[0]?.message?.content;

      if (typeof content !== 'string') {
        throw new ApiError(
          'Chat completion response did not include content',
          502
        );
      }

      return {
        content,
        agentName:
          typeof response.data.agent_name === 'string'
            ? response.data.agent_name
            : undefined,
      };
    } catch (error) {
      throw normalizeApiError(error, 'Failed to send message');
    }
  }

  /**
   * Send a streaming chat message to the AI
   */
  static async sendStreamingMessage(
    request: ChatRequest,
    onChunk: (chunk: string) => void,
    onAgent?: (agentName: string) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_BASE_URL}/v1/chat/completions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          model: 'default',
          messages: buildOpenAIMessages(request),
          stream: true,
        }),
      });

      if (!response.ok) {
        throw new ApiError(
          `HTTP error! status: ${response.status}`,
          response.status
        );
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('Failed to get response reader');
      }

      const decoder = new TextDecoder();
      const parser = new SSEParser();

      while (true) {
        const { done, value } = await reader.read();
        const parsedChunks = done
          ? parser.finish(decoder.decode())
          : parser.push(decoder.decode(value, { stream: true }));

        for (const parsed of parsedChunks) {
          if (this.handleStreamingChunk(parsed, onChunk, onAgent)) {
            return;
          }
        }

        if (done) {
          throw new ApiError(
            'Streaming response ended before [DONE]',
            502
          );
        }
      }
    } catch (error) {
      throw normalizeApiError(error, 'Streaming failed', 500);
    }
  }

  private static handleStreamingChunk(
    parsed: ParsedSSEChunk,
    onChunk: (chunk: string) => void,
    onAgent?: (agentName: string) => void
  ): boolean {
    if (parsed.error !== undefined) {
      throw new ApiError(parsed.error, 502);
    }
    if (parsed.done) {
      return true;
    }
    if (parsed.agentName !== undefined) {
      onAgent?.(parsed.agentName);
    }
    if (parsed.content) {
      onChunk(parsed.content);
    }
    return false;
  }

  /**
   * Check the health status of the backend
   */
  static async checkHealth(): Promise<HealthCheckResponse> {
    try {
      const response = await apiClient.get<HealthCheckResponse>('/health');
      return response.data;
    } catch (error) {
      throw normalizeApiError(error, 'Health check failed');
    }
  }

  /**
   * Get basic API information
   */
  static async getApiInfo(): Promise<any> {
    try {
      const response = await apiClient.get('/');
      return response.data;
    } catch (error) {
      throw normalizeApiError(error, 'Failed to load API information');
    }
  }

  /**
   * Test connection to the backend
   */
  static async testConnection(): Promise<boolean> {
    try {
      await this.getApiInfo();
      return true;
    } catch (error) {
      console.error('Connection test failed:', error);
      return false;
    }
  }
}

export default ApiService;
