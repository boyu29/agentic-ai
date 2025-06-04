import axios, { AxiosResponse } from 'axios';
import { ChatRequest, ChatResponse, HealthCheckResponse, ErrorResponse, ApiError } from '../types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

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
    const apiError: ApiError = {
      message: error.message || 'An unexpected error occurred',
      status: error.response?.status,
      details: error.response?.data?.detail || error.response?.data?.error,
    };
    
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
      const response = await apiClient.post<ChatResponse>('/api/chat', request);
      return response.data;
    } catch (error) {
      throw error as ApiError;
    }
  }

  /**
   * Send a streaming chat message to the AI
   */
  static async sendStreamingMessage(
    request: ChatRequest,
    onChunk: (chunk: string) => void
  ): Promise<void> {
    try {
      const response = await fetch(`${API_BASE_URL}/api/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('Failed to get response reader');
      }

      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6); // Remove 'data: ' prefix
            
            if (data === '[DONE]') {
              return;
            }
            
            if (data.startsWith('ERROR:')) {
              throw new Error(data.slice(7)); // Remove 'ERROR: ' prefix
            }
            
            if (data.trim()) {
              onChunk(data);
            }
          }
        }
      }
    } catch (error) {
      throw {
        message: error instanceof Error ? error.message : 'Streaming failed',
        status: 500,
      } as ApiError;
    }
  }

  /**
   * Check the health status of the backend
   */
  static async checkHealth(): Promise<HealthCheckResponse> {
    try {
      const response = await apiClient.get<HealthCheckResponse>('/health');
      return response.data;
    } catch (error) {
      throw error as ApiError;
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
      throw error as ApiError;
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