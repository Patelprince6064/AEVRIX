import React, { useState } from 'react';
import { ChatProvider } from './context/ChatContext';
import { ChatPage } from './pages/ChatPage';
import { MemoryPage } from './pages/MemoryPage';

export function App() {
  const [page, setPage] = useState('chat'); // 'chat' | 'memory'

  return (
    <ChatProvider>
      {page === 'memory' ? (
        <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden">
          {/* Minimal sidebar for memory page */}
          <aside className="w-14 flex flex-col items-center py-4 border-r border-white/[0.12] bg-[#050505] gap-4">
            <button
              onClick={() => setPage('chat')}
              title="Back to Chat"
              className="p-2 text-gray-400 hover:text-white transition-colors"
            >
              {/* Chat icon */}
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
            </button>
            <button
              onClick={() => setPage('memory')}
              title="Memory"
              className="p-2 text-white transition-colors"
            >
              {/* Brain icon */}
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
              </svg>
            </button>
          </aside>
          <div className="flex-1 overflow-hidden">
            <MemoryPage />
          </div>
        </div>
      ) : (
        <ChatPage onNavigateMemory={() => setPage('memory')} />
      )}
    </ChatProvider>
  );
}

export default App;
