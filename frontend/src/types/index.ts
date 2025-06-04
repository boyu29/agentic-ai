export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  isLoading?: boolean;
}

export interface ChatRequest {
  message: string;
  conversation_history?: ChatMessage[];
  stream?: boolean;
}

export interface ChatResponse {
  reply: string;
  timestamp: string;
  model_used: string;
}

export interface ErrorResponse {
  error: string;
  detail?: string;
  timestamp: string;
}

export interface HealthCheckResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  azure_connection: boolean;
  timestamp: string;
  version: string;
}

export interface ApiError {
  message: string;
  status?: number;
  details?: string;
}

export type MessageStatus = 'sending' | 'sent' | 'error';

export interface ChatState {
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  isConnected: boolean;
} 