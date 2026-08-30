import React from 'react';
import { PanelLeftOpen, PanelLeftClose, AlertTriangle } from 'lucide-react';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import { useChat } from '../../hooks/useChat';

export function ChatWindow({ isSidebarOpen, onToggleSidebar }) {
  const {
    conversation,
    messages,
    isStreaming,
    streamingContent,
    activeToolCalls,
    agentActivity,
    isLoading,
    error,
    clearError,
    sendMessage,
    stopStreaming,
    cancelTask,
  } = useChat();

  return (
    <main className="flex-1 flex flex-col h-full bg-black overflow-hidden relative">
      {/* Header */}
      <header className="h-14 flex items-center justify-between px-4 md:px-8 border-b border-white/[0.12] bg-black shrink-0">
        <div className="flex items-center gap-3">
          <button
            onClick={onToggleSidebar}
            className="p-1.5 text-gray-400 hover:text-white border border-white/20 hover:border-white/40 transition-colors"
            title={isSidebarOpen ? 'Close sidebar' : 'Open sidebar'}
          >
            {isSidebarOpen ? (
              <PanelLeftClose className="w-4 h-4" />
            ) : (
              <PanelLeftOpen className="w-4 h-4" />
            )}
          </button>

          <div className="flex items-center gap-3">
            <span className="text-[11px] font-medium tracking-wide text-white">
              {conversation?.title || 'New Session'}
            </span>
          </div>
        </div>

        <div className="hidden sm:flex items-center gap-2.5">
          <span className="font-serif italic text-lg font-light text-white tracking-wide">
            AEVRIX
          </span>
          {isStreaming && (
            <div className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 bg-white rounded-full animate-pulse" />
              <span className="font-mono text-[9px] uppercase tracking-widest text-gray-400">
                Working
              </span>
            </div>
          )}
        </div>

        <div className="w-20" />
      </header>

      {/* Error */}
      {error && (
        <div className="flex items-center justify-between px-4 py-2 bg-red-950/50 border-b border-red-900/50 text-xs text-red-300 shrink-0">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-3.5 h-3.5 text-red-400 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={clearError}
            className="text-red-400 hover:text-red-200 ml-3 shrink-0 text-[11px]"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Main Chat Messages area */}
      {isLoading ? (
        <div className="flex-1 flex items-center justify-center">
          <div className="flex flex-col items-center gap-3 text-gray-500 text-xs">
            <div className="w-4 h-4 border border-white/20 border-t-white animate-spin" />
            <span>Loading...</span>
          </div>
        </div>
      ) : (
        <MessageList
          messages={messages}
          isStreaming={isStreaming}
          streamingContent={streamingContent}
          activeToolCalls={activeToolCalls}
          agentActivity={agentActivity}
          onCancelTask={cancelTask}
          onSelectPrompt={(prompt) => sendMessage(prompt)}
        />
      )}

      {/* Input Form */}
      <MessageInput
        onSendMessage={sendMessage}
        onStopStreaming={stopStreaming}
        isStreaming={isStreaming}
        disabled={isLoading}
      />
    </main>
  );
}
