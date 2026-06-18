import { useCallback, useEffect, useRef } from 'react';
import { useChat as useChatContext } from '../context/ChatContext';
import ApiService from '../services/api';
import { ChatMessage, ApiError } from '../types';

const HEALTH_CHECK_COOLDOWN = 60000;

export const useChat = () => {
  const {
    state,
    addMessage,
    updateMessage,
    setLoading,
    setError,
    setConnected,
    clearMessages,
  } = useChatContext();

  // Add ref to prevent multiple concurrent health checks
  const healthCheckInProgress = useRef(false);
  const lastHealthCheck = useRef(0);
  const sendInProgress = useRef(false);

  // Check connection status on mount (with deduplication)
  useEffect(() => {
    const checkConnection = async () => {
      // Prevent multiple concurrent checks
      if (healthCheckInProgress.current) {
        return;
      }

      // Enforce cooldown period
      const now = Date.now();
      if (now - lastHealthCheck.current < HEALTH_CHECK_COOLDOWN) {
        return;
      }

      healthCheckInProgress.current = true;
      lastHealthCheck.current = now;

      try {
        console.log('🔍 Checking connection status...');
        const isRootReachable = await ApiService.testConnection();

        if (isRootReachable) {
          const health = await ApiService.checkHealth();
          const isConnected =
            health.status === 'healthy' && health.databricks_connection;
          setConnected(isConnected);

          if (!health.databricks_connection) {
            setError(
              'Databricks connection is unavailable. Please check the server configuration.'
            );
          } else if (health.status === 'degraded') {
            setError(
              'Backend service health is degraded. Please check the server configuration.'
            );
          } else if (health.status === 'unhealthy') {
            setError('Backend service is not healthy. Please check the server configuration.');
          } else {
            setError(null); // Clear any previous errors
          }
        } else {
          setConnected(false);
          setError('Cannot connect to the backend. Please make sure the server is running.');
        }
      } catch (error) {
        console.error('Connection check failed:', error);
        setConnected(false);
        setError('Failed to connect to the backend service.');
      } finally {
        healthCheckInProgress.current = false;
      }
    };

    // Only run on mount, not on every state change
    checkConnection();
  }, [setConnected, setError]);

  // Send a message to the AI
  const sendMessage = useCallback(async (messageContent: string, useStreaming: boolean = true) => {
    if (!messageContent.trim() || sendInProgress.current) return;

    sendInProgress.current = true;
    let aiMessage: ChatMessage | null = null;
    try {
      setError(null);
      setLoading(true);
      
      // Add user message
      addMessage({
        role: 'user',
        content: messageContent,
      });

      // Create AI message placeholder for streaming
      if (useStreaming) {
        aiMessage = addMessage({
          role: 'assistant',
          content: '',
          isLoading: true,
        });
      }

      // Prepare conversation history (last 10 messages to avoid token limits)
      const conversationHistory = state.messages
        .slice(-10)
        .map(msg => ({
          id: msg.id,
          role: msg.role,
          content: msg.content,
          timestamp: msg.timestamp,
        }));

      if (useStreaming && aiMessage) {
        // Handle streaming response
        let fullResponse = '';
        let capturedAgent: string | undefined;
        
        await ApiService.sendStreamingMessage(
          {
            message: messageContent,
            conversation_history: conversationHistory,
            stream: true,
          },
          (chunk: string) => {
            fullResponse += chunk;
            if (aiMessage) {
              updateMessage(aiMessage.id, fullResponse, capturedAgent);
            }
          },
          (agentName: string) => {
            capturedAgent = agentName;
            if (aiMessage) {
              updateMessage(aiMessage.id, fullResponse, capturedAgent, true);
            }
          }
        );

        updateMessage(aiMessage.id, fullResponse, capturedAgent);
      } else {
        // Handle non-streaming response
        const response = await ApiService.sendMessage({
          message: messageContent,
          conversation_history: conversationHistory,
          stream: false,
        });

        addMessage({
          role: 'assistant',
          content: response.content,
          agentName: response.agentName,
        });
      }
    } catch (error) {
      const apiError = error as ApiError;
      const errorMessage = apiError.details || apiError.message || 'Failed to send message';
      
      setError(errorMessage);
      
      if (useStreaming && aiMessage) {
        updateMessage(
          aiMessage.id,
          'Sorry, I encountered an error while processing your request.'
        );
      }
      
      console.error('Send message error:', error);
    } finally {
      sendInProgress.current = false;
      setLoading(false);
    }
  }, [state.messages, addMessage, updateMessage, setLoading, setError]);

  // Clear conversation
  const clearConversation = useCallback(() => {
    clearMessages();
    setError(null);
  }, [clearMessages, setError]);

  // Retry last message
  const retryLastMessage = useCallback(() => {
    if (state.messages.length >= 2) {
      const lastUserMessage = [...state.messages]
        .reverse()
        .find(msg => msg.role === 'user');
      
      if (lastUserMessage) {
        sendMessage(lastUserMessage.content);
      }
    }
  }, [state.messages, sendMessage]);

  // Check health status
  const checkHealth = useCallback(async () => {
    // Prevent rapid consecutive health checks
    if (healthCheckInProgress.current) {
      console.log('⏳ Health check already in progress, skipping...');
      return state.isConnected;
    }

    const now = Date.now();
    if (now - lastHealthCheck.current < 5000) { // 5 second cooldown for manual checks
      console.log('⏳ Health check cooldown active, skipping...');
      return state.isConnected;
    }

    healthCheckInProgress.current = true;
    lastHealthCheck.current = now;

    try {
      console.log('🔍 Manual health check...');
      const health = await ApiService.checkHealth();
      setConnected(health.databricks_connection);
      
      if (health.status === 'unhealthy') {
        setError('Service is not healthy. Please check the configuration.');
        return false;
      }
      
      setError(null);
      return true;
    } catch (error) {
      const apiError = error as ApiError;
      setError(apiError.message || 'Health check failed');
      setConnected(false);
      return false;
    } finally {
      healthCheckInProgress.current = false;
    }
  }, [setConnected, setError, state.isConnected]);

  return {
    // State
    messages: state.messages,
    isLoading: state.isLoading,
    error: state.error,
    isConnected: state.isConnected,
    
    // Actions
    sendMessage,
    clearConversation,
    retryLastMessage,
    checkHealth,
    setError,
  };
};

export default useChat;
