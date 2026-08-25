import React, { useState } from 'react';
import { Search, X, Terminal, ArrowUpRight, BrainCircuit, LogOut } from 'lucide-react';
import { NewChatButton } from './NewChatButton';
import { ConversationItem } from './ConversationItem';
import { useConversations } from '../../hooks/useConversations';
import { groupConversationsByDate } from '../../utils/date';
import { Modal } from '../common/Modal';
import { useAuth } from '../../context/AuthContext';

export function Sidebar({ isOpen, onClose, onNavigateMemory }) {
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
          className="fixed inset-0 z-40 bg-black/90 md:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar container */}
      <aside
        className={`fixed md:static inset-y-0 left-0 z-40 w-72 flex flex-col bg-black border-r border-white/[0.12] transform transition-transform duration-200 ease-out ${
          isOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
        }`}
      >
        {/* Editorial Top Bar */}
        <div className="flex items-center justify-between px-4 py-3.5 border-b border-white/[0.12]">
          <div className="flex items-center gap-2">
            <span className="font-serif italic text-lg font-light text-white">Nova</span>
            <span className="font-mono text-[9px] uppercase tracking-widest text-black bg-white px-1.5 py-0.2 font-bold">
              Core
            </span>
          </div>

          <div className="flex items-center gap-2">
            <span className="font-mono text-[10px] tracking-widest uppercase text-gray-500">
              {allConversations.length} {allConversations.length === 1 ? 'Session' : 'Sessions'}
            </span>
            <button
              onClick={onClose}
              className="p-1 text-gray-400 hover:text-white md:hidden"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Action button */}
        <div className="p-3 border-b border-white/[0.08]">
          <NewChatButton onClick={handleNewChat} />
        </div>

        {/* Search bar */}
        {allConversations.length > 0 && (
          <div className="p-3 border-b border-white/[0.08]">
            <div className="relative flex items-center bg-[#080808] border border-white/[0.12] focus-within:border-white transition-colors">
              <span className="pl-2.5 font-mono text-xs text-gray-500">$</span>
              <input
                type="text"
                placeholder="search_history..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-2 pr-3 py-1.5 text-xs bg-transparent text-white font-mono placeholder:text-gray-600 focus:outline-none"
              />
              {searchQuery && (
                <button
                  onClick={() => setSearchQuery('')}
                  className="pr-2 text-gray-500 hover:text-white text-xs font-mono"
                >
                  [x]
                </button>
              )}
            </div>
          </div>
        )}

        {/* Conversations list */}
        <div className="flex-1 overflow-y-auto p-2 space-y-4">
          {conversations.length === 0 ? (
            <div className="h-40 flex flex-col items-center justify-center text-center px-4 text-gray-600 font-mono">
              <span className="text-xs uppercase tracking-widest mb-1">// NULL</span>
              <p className="text-[11px]">
                {searchQuery ? 'No matching logs' : 'Ready for input'}
              </p>
            </div>
          ) : (
            grouped.map((group) => (
              <div key={group.title} className="space-y-1">
                <div className="px-2 py-1 font-mono text-[9px] font-bold tracking-widest uppercase text-gray-500 border-b border-white/[0.06] flex items-center justify-between">
                  <span>// {group.title}</span>
                  <span>[{group.items.length}]</span>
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

        {/* Technical Footer */}
        <div className="p-3 border-t border-white/[0.12] bg-[#050505] font-mono text-[10px] text-gray-400">
          <div className="flex items-center justify-between gap-1 mb-2 pb-2 border-b border-white/[0.06]">
            <div className="flex items-center gap-1.5 overflow-hidden">
              <div className="w-2 h-2 rounded-full bg-emerald-400 flex-shrink-0" />
              <span className="truncate text-zinc-300 font-bold">{user?.name || 'OPERATOR'}</span>
            </div>
            {logout && (
              <button
                onClick={logout}
                title="Sign Out Operator"
                className="text-zinc-500 hover:text-red-400 transition-colors p-1"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 bg-white"></span>
              <span className="uppercase tracking-widest text-white">System 01</span>
            </div>
            <div className="flex items-center gap-3">
              {onNavigateMemory && (
                <button
                  onClick={onNavigateMemory}
                  title="Memory Archive"
                  id="sidebar-memory-link"
                  className="flex items-center gap-1 text-gray-500 hover:text-white transition-colors uppercase tracking-widest"
                >
                  <BrainCircuit className="w-3.5 h-3.5" />
                  <span>Memory</span>
                </button>
              )}
              <span className="tracking-widest uppercase text-gray-600">MIT LICENSE</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={Boolean(conversationToDelete)}
        onClose={() => setConversationToDelete(null)}
        title="DELETE RECORD"
        footer={
          <>
            <button
              onClick={() => setConversationToDelete(null)}
              className="px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-gray-400 hover:text-white border border-white/20 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleDeleteConfirm}
              className="px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-black bg-white hover:bg-red-500 hover:text-white transition-colors font-bold"
            >
              Confirm
            </button>
          </>
        }
      >
        <p className="font-mono text-xs leading-relaxed text-gray-300">
          Delete session <span className="text-white font-bold">"{conversationToDelete?.title}"</span> from database? This action is permanent.
        </p>
      </Modal>
    </>
  );
}
