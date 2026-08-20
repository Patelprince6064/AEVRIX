import { useChatContext } from '../context/ChatContext';

export function useConversations() {
  const {
    conversations,
    activeConversationId,
    isLoadingList,
    searchQuery,
    setSearchQuery,
    createNewChat,
    selectConversation,
    renameConversation,
    deleteConversation,
    refreshConversations,
  } = useChatContext();

  const filteredConversations = conversations.filter((c) =>
    (c.title || '').toLowerCase().includes(searchQuery.toLowerCase().trim())
  );

  return {
    conversations: filteredConversations,
    allConversations: conversations,
    activeConversationId,
    isLoading: isLoadingList,
    searchQuery,
    setSearchQuery,
    createNewChat,
    selectConversation,
    renameConversation,
    deleteConversation,
    refreshConversations,
  };
}
