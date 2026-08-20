import React from 'react';
import { Menu, AlertTriangle } from 'lucide-react';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import { useChat } from '../../hooks/useChat';

export function ChatWindow({ onToggleSidebar }) {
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
      {/* Top Header */}
      <header className="h-16 flex items-center justify-between px-4 md:px-8 border-b border-white/[0.12] bg-black shrink-0">
        <div className="flex items-center gap-4">
          <button
            onClick={onToggleSidebar}
            className="p-1.5 text-gray-400 hover:text-white border border-white/20 hover:border-white md:hidden"
            title="Toggle sidebar"
          >
            <Menu className="w-4 h-4" />
          </button>

          <div className="flex items-center gap-3">
            <span className="font-mono text-[11px] font-bold tracking-widest uppercase text-white">
              {conversation?.title || 'NEW SESSION'}
            </span>
          </div>
        </div>

        <div className="hidden sm:flex flex-col items-center leading-none text-center select-none">
          <span className="font-serif italic text-xl md:text-2xl font-light tracking-wide text-white">
            Nova Agent
          </span>
          <span className="font-mono text-[8px] uppercase tracking-[0.25em] text-gray-400 mt-0.5">
            Autonomous Planning & Execution
          </span>
        </div>

        <div className="flex items-center gap-2">
          <div className="font-mono text-[10px] uppercase tracking-wider px-2.5 py-1 border border-white/20 text-gray-300 flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 bg-white"></span>
            <span>PHASE 3: PLANNING</span>
          </div>
        </div>
      </header>

      {/* Error Alert Bar */}
      {error && (
        <div className="flex items-center justify-between px-4 py-2.5 bg-red-950 border-b border-red-800 font-mono text-xs text-red-200 shrink-0">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
            <span>[ERROR]: {error}</span>
          </div>
          <button
            onClick={clearError}
            className="underline hover:text-white ml-3 shrink-0 uppercase"
          >
            [Dismiss]
          </button>
        </div>
      )}

      {/* Main Chat Messages area */}
      {isLoading ? (
        <div className="flex-1 flex items-center justify-center font-mono">
          <div className="flex flex-col items-center gap-3 text-gray-400 text-xs">
            <div className="w-5 h-5 border border-white border-t-transparent animate-spin" />
            <span className="tracking-widest uppercase">// LOADING SESSION DATABASE...</span>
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
