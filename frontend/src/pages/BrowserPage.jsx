import React, { useState, useEffect, useCallback } from 'react';
import { browserApi } from '../services/browserApi';
import { BrowserPanel } from '../components/Browser/BrowserPanel';
import { BrowserSessionList } from '../components/Browser/BrowserSessionList';
import { BrowserActionLog } from '../components/Browser/BrowserActionLog';
import { ApprovalRequest } from '../components/Browser/ApprovalRequest';
import { BrowserUseTaskPanel } from '../components/Browser/BrowserUseTaskPanel';
import { WebResearchPanel } from '../components/Research/WebResearchPanel';

export function BrowserPage() {
  const [activeTab, setActiveTab] = useState('browser'); // 'browser' | 'research'
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [urlInput, setUrlInput] = useState('');
  const [actionLog, setActionLog] = useState([]);

  const loadSessions = useCallback(async (retryCount = 0) => {
    try {
      const data = await browserApi.listSessions();
      setSessions(Array.isArray(data) ? data : []);
    } catch (e) {
      if (retryCount < 2 && e.status === 500) {
        setTimeout(() => loadSessions(retryCount + 1), 1000 * (retryCount + 1));
      } else {
        setError(e.message);
      }
    }
  }, []);

  const loadApprovals = useCallback(async (retryCount = 0) => {
    try {
      const data = await browserApi.getPendingApprovals();
      setPendingApprovals(Array.isArray(data) ? data : []);
    } catch (e) {
      if (retryCount < 2 && e.status === 500) {
        setTimeout(() => loadApprovals(retryCount + 1), 1000 * (retryCount + 1));
      } else {
        console.error('Failed to load approvals:', e);
      }
    }
  }, []);

  useEffect(() => {
    loadSessions();
    loadApprovals();
    const interval = setInterval(loadApprovals, 5000);
    return () => clearInterval(interval);
  }, [loadSessions, loadApprovals]);

  const createSession = async () => {
    setLoading(true);
    setError(null);
    try {
      const session = await browserApi.createSession();
      setActiveSession(session);
      setSessions(prev => [session, ...prev]);
      addLog('Session created', 'success');
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const closeSession = async (sessionId) => {
    try {
      await browserApi.closeSession(sessionId);
      setSessions(prev => prev.filter(s => s.session_id !== sessionId));
      if (activeSession?.session_id === sessionId) {
        setActiveSession(null);
      }
      addLog('Session closed', 'info');
    } catch (e) {
      setError(e.message);
    }
  };

  const navigate = async (url) => {
    if (!activeSession) return;
    setLoading(true);
    try {
      const result = await browserApi.navigate(activeSession.session_id, url);
      if (result.success) {
        setActiveSession(prev => ({ ...prev, current_url: result.url, current_title: result.title }));
        addLog(`Navigated to ${result.url}`, 'success');
      } else {
        addLog(`Navigation failed: ${result.error}`, 'error');
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleNavigate = (e) => {
    e.preventDefault();
    if (urlInput.trim()) {
      let url = urlInput.trim();
      if (!url.startsWith('http://') && !url.startsWith('https://')) {
        url = 'https://' + url;
      }
      navigate(url);
      setUrlInput('');
    }
  };

  const performAction = async (actionType, target = '', parameters = {}) => {
    if (!activeSession) return;
    try {
      const result = await browserApi.executeAction(activeSession.session_id, actionType, target, parameters);
      if (result.requires_approval) {
        addLog(`Approval required: ${result.reason}`, 'warning');
        loadApprovals();
      } else if (result.success) {
        addLog(`${actionType} completed`, 'success');
        refreshSession();
      } else {
        addLog(`${actionType} failed: ${result.error}`, 'error');
      }
      return result;
    } catch (e) {
      setError(e.message);
    }
  };

  const refreshSession = async () => {
    if (!activeSession) return;
    try {
      const updated = await browserApi.getSession(activeSession.session_id);
      setActiveSession(updated);
    } catch (e) {
      console.error('Failed to refresh session:', e);
    }
  };

  const handleApproval = async (requestId, action) => {
    try {
      await browserApi.handleApproval(requestId, action);
      loadApprovals();
      addLog(`Approval ${action}`, action === 'approve' ? 'success' : 'warning');
    } catch (e) {
      setError(e.message);
    }
  };

  const addLog = (message, type = 'info') => {
    setActionLog(prev => [...prev, { message, type, timestamp: new Date().toISOString() }].slice(-50));
  };

  return (
    <div className="h-full flex flex-col bg-[#0a0a0a] text-[#F5F5F5]">
      {/* Header */}
      <div className="h-14 flex items-center justify-between px-6 border-b border-white/[0.08] shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-cyan-600 flex items-center justify-center">
            <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
            </svg>
          </div>
          <div className="flex items-center gap-1 bg-white/[0.04] p-0.5 rounded-lg border border-white/[0.08]">
            <button
              onClick={() => setActiveTab('browser')}
              className={`px-3 py-1 text-xs font-medium rounded transition-colors ${
                activeTab === 'browser' ? 'bg-blue-600 text-white shadow-sm' : 'text-gray-400 hover:text-white'
              }`}
            >
              Automation & Sessions
            </button>
            <button
              onClick={() => setActiveTab('research')}
              className={`px-3 py-1 text-xs font-medium rounded transition-colors ${
                activeTab === 'research' ? 'bg-emerald-600 text-white shadow-sm' : 'text-gray-400 hover:text-white'
              }`}
            >
              Web Research & RAG
            </button>
          </div>
          {activeTab === 'browser' && activeSession && (
            <span className="px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider bg-emerald-500/20 text-emerald-400 rounded">
              {activeSession.status}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {activeTab === 'browser' && (
            <>
              {pendingApprovals.length > 0 && (
                <span className="px-2 py-0.5 text-[10px] font-bold bg-amber-500/20 text-amber-400 rounded">
                  {pendingApprovals.length} pending
                </span>
              )}
              <button
                onClick={createSession}
                disabled={loading}
                className="px-3 py-1.5 text-xs font-medium bg-white/[0.08] hover:bg-white/[0.12] border border-white/[0.12] transition-colors disabled:opacity-50"
              >
                + New Session
              </button>
            </>
          )}
        </div>
      </div>

      {activeTab === 'research' ? (
        <div className="flex-1 overflow-hidden">
          <WebResearchPanel />
        </div>
      ) : (
        <>
          {/* URL Bar */}
          {activeSession && (
            <div className="px-6 py-2 border-b border-white/[0.06] bg-white/[0.02]">
              <form onSubmit={handleNavigate} className="flex items-center gap-2">
                <span className="text-[10px] text-gray-500 font-mono">URL</span>
                <input
                  type="text"
                  value={urlInput}
                  onChange={(e) => setUrlInput(e.target.value)}
                  placeholder={activeSession.current_url || 'Enter URL...'}
                  className="flex-1 px-3 py-1.5 text-xs bg-black/40 border border-white/[0.08] text-white placeholder:text-gray-600 focus:outline-none focus:border-white/20 font-mono"
                />
                <button
                  type="submit"
                  disabled={loading || !urlInput.trim()}
                  className="px-3 py-1.5 text-xs bg-blue-600 hover:bg-blue-500 text-white transition-colors disabled:opacity-50"
                >
                  Go
                </button>
              </form>
            </div>
          )}

          {/* Content */}
          <div className="flex-1 flex overflow-hidden">
            {/* Session List */}
            <div className="w-56 border-r border-white/[0.08] overflow-y-auto shrink-0">
              <BrowserSessionList
                sessions={sessions}
                activeSessionId={activeSession?.session_id}
                onSelect={setActiveSession}
                onClose={closeSession}
              />
            </div>

            {/* Main Panel */}
            <div className="flex-1 flex flex-col overflow-hidden">
              <div className="overflow-y-auto shrink-0 max-h-[45%] border-b border-white/[0.08]">
                <BrowserUseTaskPanel />
              </div>
              {activeSession ? (
                <BrowserPanel
                  session={activeSession}
                  loading={loading}
                  onAction={performAction}
                  onRefresh={refreshSession}
                />
              ) : (
                <div className="flex-1 flex items-center justify-center">
                  <div className="text-center">
                    <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-white/[0.05] flex items-center justify-center">
                      <svg className="w-8 h-8 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
                      </svg>
                    </div>
                    <p className="text-sm text-gray-500 mb-2">No active browser session</p>
                    <p className="text-xs text-gray-600">Create a new session to start browsing</p>
                  </div>
                </div>
              )}
            </div>

            {/* Action Log */}
            <div className="w-64 border-l border-white/[0.08] overflow-y-auto shrink-0">
              <BrowserActionLog log={actionLog} />
            </div>
          </div>

          {/* Approval Requests */}
          {pendingApprovals.length > 0 && (
            <div className="border-t border-white/[0.08] bg-amber-500/5 p-4">
              {pendingApprovals.map(approval => (
                <ApprovalRequest
                  key={approval.request_id}
                  approval={approval}
                  onApprove={() => handleApproval(approval.request_id, 'approve')}
                  onReject={() => handleApproval(approval.request_id, 'reject')}
                />
              ))}
            </div>
          )}
        </>
      )}


      {/* Error Toast */}
      {error && (
        <div className="fixed bottom-4 right-4 px-4 py-2 bg-red-600 text-white text-xs rounded shadow-lg z-50">
          {error}
          <button onClick={() => setError(null)} className="ml-2 underline">dismiss</button>
        </div>
      )}
    </div>
  );
}
