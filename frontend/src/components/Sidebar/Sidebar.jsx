import React, { useState } from 'react';
import { Search, X, BrainCircuit, FileText, LogOut, Zap } from 'lucide-react';
import { NewChatButton } from './NewChatButton';
import { ConversationItem } from './ConversationItem';
import { useConversations } from '../../hooks/useConversations';
import { groupConversationsByDate } from '../../utils/date';
import { Modal } from '../common/Modal';
import { useAuth } from '../../context/AuthContext';

export function Sidebar({ isOpen, onClose, onNavigateMemory, onNavigateSkills, onNavigateBrowser, onOpenDocuments }) {
  const { user, logout } = useAuth();
  const {
    conversations,
    allConversations,
    activeConversationId,
    searchQuery,
    setSearchQuery,
    createNewChat,
    selectConversation,
    renameConversation,
    deleteConversation,
  } = useConversations();

  const [conversationToDelete, setConversationToDelete] = useState(null);

  const grouped = groupConversationsByDate(conversations);

  const handleDeleteConfirm = async () => {
    if (conversationToDelete) {
      await deleteConversation(conversationToDelete.id);
      setConversationToDelete(null);
    }
  };

  const handleSelect = (id) => {
    selectConversation(id);
    if (window.innerWidth < 768) {
      onClose();
    }
  };

  const handleNewChat = async () => {
    await createNewChat();
    if (window.innerWidth < 768) {
      onClose();
    }
  };

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm md:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`
          ${isOpen ? 'w-72 min-w-[288px]' : 'w-0 min-w-0'}
          flex-shrink-0
          bg-[#050505] border-r border-white/[0.12]
          transition-all duration-300 ease-in-out overflow-hidden
          flex flex-col
          fixed md:relative inset-y-0 left-0 z-40
          md:translate-x-0
          ${isOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'}
        `}
      >
        <div className="w-72 flex flex-col h-full">
          {/* Header */}
          <div className="h-14 flex items-center justify-between px-4 border-b border-white/[0.12] shrink-0">
            <div className="flex items-center gap-2.5">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-500 to-purple-700 flex items-center justify-center p-1">
                <img src="/logo.png?v=2" alt="AEVRIX Logo" className="w-full h-full object-contain" />
              </div>
              <span className="font-semibold text-base text-white tracking-wide">AEVRIX</span>
              <span className="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-black bg-white rounded">
                Core
              </span>
            </div>

            <button
              onClick={onClose}
              className="p-1 text-gray-400 hover:text-white transition-colors"
              title="Close sidebar"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Action button */}
          <div className="p-3 border-b border-white/[0.08]">
            <NewChatButton onClick={handleNewChat} />
          </div>

          {/* Search */}
          {allConversations.length > 0 && (
            <div className="px-3 pt-3 pb-2">
              <div className="relative flex items-center border border-white/[0.08] focus-within:border-white/[0.2] transition-colors">
                <Search className="absolute left-2.5 w-3 h-3 text-gray-600" />
                <input
                  type="text"
                  placeholder="Search sessions..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-8 pr-3 py-1.5 text-[11px] bg-transparent text-white placeholder:text-gray-600 focus:outline-none"
                />
                {searchQuery && (
                  <button
                    onClick={() => setSearchQuery('')}
                    className="pr-2.5 text-gray-600 hover:text-white text-[11px]"
                  >
                    ✕
                  </button>
                )}
              </div>
            </div>
          )}

          {/* Conversations list */}
          <div className="flex-1 overflow-y-auto p-2 space-y-4">
            {conversations.length === 0 ? (
              <div className="h-32 flex flex-col items-center justify-center text-center px-4">
                <p className="text-[11px] text-gray-600">
                  {searchQuery ? 'No matching sessions' : 'No recent sessions'}
                </p>
              </div>
            ) : (
              grouped.map((group) => (
                <div key={group.title} className="space-y-1">
                  <div className="px-2 py-1 font-mono text-[9px] font-bold tracking-widest uppercase text-gray-500 flex items-center justify-between">
                    <span>{group.title}</span>
                    <span className="text-gray-600">[{group.items.length}]</span>
                  </div>
                  {group.items.map((conv) => (
                    <ConversationItem
                      key={conv.id}
                      conversation={conv}
                      isActive={conv.id === activeConversationId}
                      onSelect={handleSelect}
                      onRename={renameConversation}
                      onDeleteRequest={(c) => setConversationToDelete(c)}
                    />
                  ))}
                </div>
              ))
            )}
          </div>

          {/* Footer */}
          <div className="p-3 border-t border-white/[0.08]">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 flex-shrink-0" />
                <span className="text-[11px] text-gray-300 truncate">{user?.name || 'Operator'}</span>
              </div>
              <div className="flex items-center gap-2">
                {onOpenDocuments && (
                  <button
                    onClick={onOpenDocuments}
                    title="Documents"
                    className="text-gray-500 hover:text-white transition-colors"
                  >
                    <FileText className="w-3.5 h-3.5" />
                  </button>
                )}
                {onNavigateMemory && (
                  <button
                    onClick={onNavigateMemory}
                    title="Memory"
                    id="sidebar-memory-link"
                    className="text-gray-500 hover:text-white transition-colors"
                  >
                    <BrainCircuit className="w-3.5 h-3.5" />
                  </button>
                )}
                {onNavigateSkills && (
                  <button
                    onClick={onNavigateSkills}
                    title="Skills"
                    id="sidebar-skills-link"
                    className="text-gray-500 hover:text-white transition-colors"
                  >
                    <Zap className="w-3.5 h-3.5" />
                  </button>
                )}
                {onNavigateBrowser && (
                  <button
                    onClick={onNavigateBrowser}
                    title="Browser"
                    id="sidebar-browser-link"
                    className="text-gray-500 hover:text-white transition-colors"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
                    </svg>
                  </button>
                )}
                {logout && (
                  <button
                    onClick={logout}
                    title="Sign out"
                    className="text-gray-500 hover:text-red-400 transition-colors"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Delete Modal */}
      <Modal
        isOpen={Boolean(conversationToDelete)}
        onClose={() => setConversationToDelete(null)}
        title="Delete Session"
        footer={
          <>
            <button
              onClick={() => setConversationToDelete(null)}
              className="px-3.5 py-1.5 text-xs text-gray-400 hover:text-white border border-white/10 hover:border-white/20 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleDeleteConfirm}
              className="px-3.5 py-1.5 text-xs text-white bg-red-600 hover:bg-red-500 transition-colors"
            >
              Delete
            </button>
          </>
        }
      >
        <p className="text-xs text-gray-300 leading-relaxed">
          Delete <span className="text-white font-medium">"{conversationToDelete?.title}"</span>? This cannot be undone.
        </p>
      </Modal>
    </>
  );
}
