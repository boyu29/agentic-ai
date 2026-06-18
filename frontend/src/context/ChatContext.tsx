import React, {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useReducer,
  ReactNode,
} from 'react';
import { ChatMessage, ChatState } from '../types';

// Action types
type ChatAction =
  | { type: 'ADD_MESSAGE'; payload: ChatMessage }
  | {
      type: 'UPDATE_MESSAGE';
      payload: {
        id: string;
        content: string;
        agentName?: string;
        isLoading?: boolean;
      };
    }
  | { type: 'SET_LOADING'; payload: boolean }
  | { type: 'SET_ERROR'; payload: string | null }
  | { type: 'SET_CONNECTED'; payload: boolean }
  | { type: 'CLEAR_MESSAGES' }
  | { type: 'REMOVE_MESSAGE'; payload: string };

// Initial state
const initialState: ChatState = {
  messages: [],
  isLoading: false,
  error: null,
  isConnected: false,
};

// Reducer function
function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case 'ADD_MESSAGE':
      return {
        ...state,
        messages: [...state.messages, action.payload],
      };
    
    case 'UPDATE_MESSAGE':
      return {
        ...state,
        messages: state.messages.map(msg =>
          msg.id === action.payload.id
            ? {
                ...msg,
                content: action.payload.content,
                isLoading: action.payload.isLoading ?? false,
                agentName: action.payload.agentName ?? msg.agentName,
              }
            : msg
        ),
      };
    
    case 'SET_LOADING':
      return {
        ...state,
        isLoading: action.payload,
      };
    
    case 'SET_ERROR':
      return {
        ...state,
        error: action.payload,
      };
    
    case 'SET_CONNECTED':
      return {
        ...state,
        isConnected: action.payload,
      };
    
    case 'CLEAR_MESSAGES':
      return {
        ...state,
        messages: [],
        error: null,
      };
    
    case 'REMOVE_MESSAGE':
      return {
        ...state,
        messages: state.messages.filter(msg => msg.id !== action.payload),
      };
    
    default:
      return state;
  }
}

// Context type
interface ChatContextType {
  state: ChatState;
  dispatch: React.Dispatch<ChatAction>;
  addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => ChatMessage;
  updateMessage: (
    id: string,
    content: string,
    agentName?: string,
    isLoading?: boolean
  ) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  setConnected: (connected: boolean) => void;
  clearMessages: () => void;
  removeMessage: (id: string) => void;
}

// Create context
const ChatContext = createContext<ChatContextType | undefined>(undefined);

// Provider component
interface ChatProviderProps {
  children: ReactNode;
}

export function ChatProvider({ children }: ChatProviderProps) {
  const [state, dispatch] = useReducer(chatReducer, initialState);

  // Helper functions
  const addMessage = useCallback(
    (message: Omit<ChatMessage, 'id' | 'timestamp'>): ChatMessage => {
      const newMessage: ChatMessage = {
        ...message,
        id: Date.now().toString() + Math.random().toString(36).substr(2, 9),
        timestamp: new Date(),
      };
      dispatch({ type: 'ADD_MESSAGE', payload: newMessage });
      return newMessage;
    },
    [dispatch]
  );

  const updateMessage = useCallback(
    (
      id: string,
      content: string,
      agentName?: string,
      isLoading?: boolean
    ) => {
      dispatch({
        type: 'UPDATE_MESSAGE',
        payload: { id, content, agentName, isLoading },
      });
    },
    [dispatch]
  );

  const setLoading = useCallback(
    (loading: boolean) => {
      dispatch({ type: 'SET_LOADING', payload: loading });
    },
    [dispatch]
  );

  const setError = useCallback(
    (error: string | null) => {
      dispatch({ type: 'SET_ERROR', payload: error });
    },
    [dispatch]
  );

  const setConnected = useCallback(
    (connected: boolean) => {
      dispatch({ type: 'SET_CONNECTED', payload: connected });
    },
    [dispatch]
  );

  const clearMessages = useCallback(() => {
    dispatch({ type: 'CLEAR_MESSAGES' });
  }, [dispatch]);

  const removeMessage = useCallback(
    (id: string) => {
      dispatch({ type: 'REMOVE_MESSAGE', payload: id });
    },
    [dispatch]
  );

  const value = useMemo<ChatContextType>(
    () => ({
      state,
      dispatch,
      addMessage,
      updateMessage,
      setLoading,
      setError,
      setConnected,
      clearMessages,
      removeMessage,
    }),
    [
      state,
      dispatch,
      addMessage,
      updateMessage,
      setLoading,
      setError,
      setConnected,
      clearMessages,
      removeMessage,
    ]
  );

  return (
    <ChatContext.Provider value={value}>
      {children}
    </ChatContext.Provider>
  );
}

// Custom hook to use chat context
export function useChat() {
  const context = useContext(ChatContext);
  if (context === undefined) {
    throw new Error('useChat must be used within a ChatProvider');
  }
  return context;
}

export default ChatContext;
