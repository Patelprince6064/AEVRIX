import { useChatContext } from '../context/ChatContext';

export function useChat() {
  const {
    activeConversation,
    activeConversationId,
    isStreaming,
    streamingContent,
    activeToolCalls,
    agentActivity,
    isLoadingChat,
    error,
    setError,
    sendMessage,
    stopStreaming,
    cancelTask,
  } = useChatContext();

  return {
    conversation: activeConversation,
    messages: activeConversation?.messages || [],
    conversationId: activeConversationId,
    isStreaming,
    streamingContent,
    activeToolCalls,
    agentActivity,
    isLoading: isLoadingChat,
    error,
    clearError: () => setError(null),
    sendMessage,
    stopStreaming,
    cancelTask,
  };
}
