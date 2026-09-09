import React, { useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ChatProvider } from './context/ChatContext';
import { ChatPage } from './pages/ChatPage';
import { MemoryPage } from './pages/MemoryPage';
import { SkillsPage } from './pages/SkillsPage';
import { BrowserPage } from './pages/BrowserPage';
import { ArtifactsPage } from './pages/ArtifactsPage';
import { AutomationsPage } from './pages/AutomationsPage';
import MissionsPage from './components/Missions/MissionsPage';
import { AuthPage } from './pages/AuthPage';
import LandingPage from './pages/LandingPage';

function AgentContent() {
  const { isAuthenticated, logout } = useAuth();
  const [page, setPage] = useState('chat');

  if (!isAuthenticated) {
    return <AuthPage />;
  }

  return (
    <ChatProvider>
      {page === 'memory' ? (
        <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden">
          <aside className="w-14 flex flex-col items-center py-4 border-r border-white/[0.12] bg-[#050505] gap-4 justify-between">
            <div className="flex flex-col items-center gap-4">
              <button
                onClick={() => setPage('chat')}
                title="Back to Chat"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('memory')}
                title="Memory"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('skills')}
                title="Skills"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('artifacts')}
                title="Artifacts"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('automations')}
                title="Automations"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('missions')}
                title="Missions"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                </svg>
              </button>
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-2 text-gray-500 hover:text-red-400 transition-colors rounded-lg hover:bg-white/[0.05]"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </aside>
          <div className="flex-1 overflow-hidden">
            <MemoryPage />
          </div>
        </div>
      ) : page === 'skills' ? (
        <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden">
          <aside className="w-14 flex flex-col items-center py-4 border-r border-white/[0.12] bg-[#050505] gap-4 justify-between">
            <div className="flex flex-col items-center gap-4">
              <button
                onClick={() => setPage('chat')}
                title="Back to Chat"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('memory')}
                title="Memory"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('skills')}
                title="Skills"
                className="p-2 text-white transition-colors rounded-lg bg-white/[0.08]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('artifacts')}
                title="Artifacts"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('automations')}
                title="Automations"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('missions')}
                title="Missions"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                </svg>
              </button>
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-2 text-gray-500 hover:text-red-400 transition-colors rounded-lg hover:bg-white/[0.05]"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </aside>
          <div className="flex-1 overflow-hidden">
            <SkillsPage />
          </div>
        </div>
      ) : page === 'browser' ? (
        <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden">
          <aside className="w-14 flex flex-col items-center py-4 border-r border-white/[0.12] bg-[#050505] gap-4 justify-between">
            <div className="flex flex-col items-center gap-4">
              <button
                onClick={() => setPage('chat')}
                title="Back to Chat"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('memory')}
                title="Memory"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('skills')}
                title="Skills"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('artifacts')}
                title="Artifacts"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('automations')}
                title="Automations"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('missions')}
                title="Missions"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                </svg>
              </button>
              <button
                onClick={() => setPage('browser')}
                title="Browser"
                className="p-2 text-white transition-colors rounded-lg bg-white/[0.08]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
                </svg>
              </button>
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-2 text-gray-500 hover:text-red-400 transition-colors rounded-lg hover:bg-white/[0.05]"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </aside>
          <div className="flex-1 overflow-hidden">
            <BrowserPage />
          </div>
        </div>
      ) : page === 'artifacts' ? (
        <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden">
          <aside className="w-14 flex flex-col items-center py-4 border-r border-white/[0.12] bg-[#050505] gap-4 justify-between">
            <div className="flex flex-col items-center gap-4">
              <button
                onClick={() => setPage('chat')}
                title="Back to Chat"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('memory')}
                title="Memory"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('skills')}
                title="Skills"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('artifacts')}
                title="Artifacts"
                className="p-2 text-white transition-colors rounded-lg bg-white/[0.08]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('browser')}
                title="Browser"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
                </svg>
              </button>
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-2 text-gray-500 hover:text-red-400 transition-colors rounded-lg hover:bg-white/[0.05]"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </aside>
          <div className="flex-1 overflow-hidden">
            <ArtifactsPage />
          </div>
        </div>
      ) : page === 'automations' ? (
        <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden">
          <aside className="w-14 flex flex-col items-center py-4 border-r border-white/[0.12] bg-[#050505] gap-4 justify-between">
            <div className="flex flex-col items-center gap-4">
              <button
                onClick={() => setPage('chat')}
                title="Back to Chat"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('memory')}
                title="Memory"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('skills')}
                title="Skills"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('artifacts')}
                title="Artifacts"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('automations')}
                title="Automations"
                className="p-2 text-white transition-colors rounded-lg bg-white/[0.08]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </button>
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-2 text-gray-500 hover:text-red-400 transition-colors rounded-lg hover:bg-white/[0.05]"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </aside>
          <div className="flex-1 overflow-hidden">
            <AutomationsPage />
          </div>
        </div>
      ) : page === 'missions' ? (
        <div className="flex h-screen w-screen bg-black text-[#F5F5F5] overflow-hidden">
          <aside className="w-14 flex flex-col items-center py-4 border-r border-white/[0.12] bg-[#050505] gap-4 justify-between">
            <div className="flex flex-col items-center gap-4">
              <button
                onClick={() => setPage('chat')}
                title="Back to Chat"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('memory')}
                title="Memory"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('skills')}
                title="Skills"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('artifacts')}
                title="Artifacts"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('automations')}
                title="Automations"
                className="p-2 text-gray-400 hover:text-white transition-colors rounded-lg hover:bg-white/[0.05]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </button>
              <button
                onClick={() => setPage('missions')}
                title="Missions"
                className="p-2 text-white transition-colors rounded-lg bg-white/[0.08]"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                </svg>
              </button>
            </div>
            <button
              onClick={logout}
              title="Sign Out"
              className="p-2 text-gray-500 hover:text-red-400 transition-colors rounded-lg hover:bg-white/[0.05]"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </aside>
          <div className="flex-1 overflow-hidden">
            <MissionsPage />
          </div>
        </div>
      ) : (
        <ChatPage
          onNavigateMemory={() => setPage('memory')}
          onNavigateSkills={() => setPage('skills')}
          onNavigateBrowser={() => setPage('browser')}
          onNavigateArtifacts={() => setPage('artifacts')}
          onNavigateAutomations={() => setPage('automations')}
        />
      )}
    </ChatProvider>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/agent/*" element={<AgentContent />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
