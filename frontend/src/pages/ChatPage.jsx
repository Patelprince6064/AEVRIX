import React, { useState, useEffect, useCallback } from 'react';
import { Sidebar } from '../components/Sidebar/Sidebar';
import { ChatWindow } from '../components/Chat/ChatWindow';
import DocumentPanel from '../components/Files/DocumentPanel';
import { useConversations } from '../hooks/useConversations';

export function ChatPage({ onNavigateMemory, onNavigateSkills, onNavigateBrowser, onNavigateArtifacts }) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(() => window.innerWidth >= 768);
  const [isDocumentPanelOpen, setIsDocumentPanelOpen] = useState(false);
  const { createNewChat } = useConversations();

  const toggleSidebar = useCallback(() => setIsSidebarOpen((prev) => !prev), []);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'n') {
        e.preventDefault();
        createNewChat();
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        toggleSidebar();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [createNewChat, toggleSidebar]);

  return (
    <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden selection:bg-white selection:text-black">
      <Sidebar
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
        onNavigateMemory={onNavigateMemory}
        onNavigateSkills={onNavigateSkills}
        onNavigateBrowser={onNavigateBrowser}
        onOpenDocuments={() => setIsDocumentPanelOpen(true)}
      />
      <ChatWindow
        isSidebarOpen={isSidebarOpen}
        onToggleSidebar={toggleSidebar}
      />
      <DocumentPanel
        isOpen={isDocumentPanelOpen}
        onClose={() => setIsDocumentPanelOpen(false)}
      />
    </div>
  );
}
