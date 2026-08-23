import React, { useState, useEffect } from 'react';
import { Sidebar } from '../components/Sidebar/Sidebar';
import { ChatWindow } from '../components/Chat/ChatWindow';
import { useConversations } from '../hooks/useConversations';

export function ChatPage({ onNavigateMemory }) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const { createNewChat } = useConversations();

  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'n') {
        e.preventDefault();
        createNewChat();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [createNewChat]);

  return (
    <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden selection:bg-white selection:text-black">
      <Sidebar
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
        onNavigateMemory={onNavigateMemory}
      />
      <ChatWindow
        onToggleSidebar={() => setIsSidebarOpen((prev) => !prev)}
      />
    </div>
  );
}
