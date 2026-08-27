import React, { useState, useEffect, useCallback } from 'react';
import { computerApi } from '../../services/computerApi';

export function ComputerSession({ sessionId, onBack }) {
  const [session, setSession] = useState(null);
  const [status, setStatus] = useState(null);
  const [actions, setActions] = useState([]);
  const [goal, setGoal] = useState('');
  const [loading, setLoading] = useState(false);
  const [events, setEvents] = useState([]);
  const [verification, setVerification] = useState(null);

  const refresh = useCallback(async () => {
    if (!sessionId) return;
    try {
      const [s, st, acts] = await Promise.all([
        computerApi.getSession(sessionId),
        computerApi.getStatus(sessionId),
        computerApi.getActions(sessionId),
      ]);
      setSession(s);
      setStatus(st);
      setActions(acts);
    } catch (e) {
      console.error('Failed to refresh session:', e);
    }
  }, [sessionId]);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 3000);
    return () => clearInterval(interval);
  }, [refresh]);

  const handleExecuteGoal = async () => {
    if (!goal.trim() || loading) return;
    setLoading(true);
    setEvents([]);
    try {
      const response = await computerApi.executeGoal(sessionId, goal);
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop();
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const event = JSON.parse(line.slice(6));
              setEvents(prev => [...prev, event]);
            } catch (e) { /* ignore parse errors */ }
          }
        }
      }
      await refresh();
    } catch (e) {
      setEvents(prev => [...prev, { type: 'error', message: e.message }]);
    }
    setLoading(false);
  };

  if (!session) return <div className="text-gray-400 p-4">Loading session...</div>;

  const statusColors = {
    created: 'text-gray-400', initializing: 'text-yellow-400', ready: 'text-green-400',
    running: 'text-blue-400', waiting_approval: 'text-orange-400', paused: 'text-yellow-400',
    verifying: 'text-purple-400', completed: 'text-green-400', failed: 'text-red-400',
    cancelled: 'text-gray-400', terminated: 'text-red-400',
  };

  return (
    <div className="flex flex-col h-full bg-[#050505] text-[#F5F5F5]">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-white/[0.08]">
        <div className="flex items-center gap-3">
          <button onClick={onBack} className="text-gray-400 hover:text-white transition-colors">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
          <div>
            <h2 className="text-sm font-medium">Computer Session</h2>
            <p className="text-xs text-gray-500">{sessionId.slice(0, 8)}...</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className={`text-xs font-medium ${statusColors[session.status] || 'text-gray-400'}`}>
            {session.status?.toUpperCase()}
          </span>
          {session.status === 'running' && (
            <button onClick={() => computerApi.pauseSession(sessionId)} className="px-2 py-1 text-xs bg-yellow-600/20 text-yellow-400 rounded hover:bg-yellow-600/30">Pause</button>
          )}
          {session.status === 'paused' && (
            <button onClick={() => computerApi.resumeSession(sessionId)} className="px-2 py-1 text-xs bg-green-600/20 text-green-400 rounded hover:bg-green-600/30">Resume</button>
          )}
          {['running', 'ready', 'paused'].includes(session.status) && (
            <button onClick={() => computerApi.cancelSession(sessionId)} className="px-2 py-1 text-xs bg-red-600/20 text-red-400 rounded hover:bg-red-600/30">Cancel</button>
          )}
        </div>
      </div>

      {/* Stats Bar */}
      <div className="flex items-center gap-4 px-4 py-2 border-b border-white/[0.06] text-xs text-gray-500">
        <span>Actions: {session.action_count}</span>
        <span>Screenshots: {session.screenshot_count}</span>
        <span>Navigations: {session.navigation_count}</span>
        <span>Tab: {session.tabs?.length || 0}</span>
        {session.current_url && (
          <span className="truncate max-w-xs text-blue-400">{session.current_url}</span>
        )}
      </div>

      {/* Goal Input */}
      <div className="px-4 py-3 border-b border-white/[0.06]">
        <div className="flex gap-2">
          <input
            type="text"
            value={goal}
            onChange={e => setGoal(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleExecuteGoal()}
            placeholder="Enter a computer-use goal..."
            className="flex-1 bg-white/[0.05] border border-white/[0.1] rounded px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500/50"
            disabled={loading}
          />
          <button
            onClick={handleExecuteGoal}
            disabled={loading || !goal.trim()}
            className="px-4 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? 'Running...' : 'Execute'}
          </button>
        </div>
      </div>

      {/* Events Timeline */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-2">
        {events.length === 0 && (
          <p className="text-gray-600 text-sm text-center py-8">
            Enter a goal above to start computer-use automation.
          </p>
        )}
        {events.map((evt, i) => (
          <div key={i} className={`text-xs px-3 py-2 rounded border ${
            evt.type?.includes('error') || evt.type?.includes('failed')
              ? 'bg-red-900/20 border-red-800/30 text-red-400'
              : evt.type?.includes('completed')
              ? 'bg-green-900/20 border-green-800/30 text-green-400'
              : 'bg-white/[0.03] border-white/[0.06] text-gray-300'
          }`}>
            <span className="font-mono text-[10px] text-gray-500 mr-2">{evt.type}</span>
            {evt.message || evt.summary || JSON.stringify(evt).slice(0, 200)}
          </div>
        ))}
      </div>

      {/* Action History */}
      {actions.length > 0 && (
        <div className="border-t border-white/[0.06] px-4 py-3 max-h-40 overflow-y-auto">
          <h3 className="text-xs font-medium text-gray-500 mb-2">Action History</h3>
          <div className="space-y-1">
            {actions.slice(-10).reverse().map((act, i) => (
              <div key={i} className="flex items-center gap-2 text-xs">
                <span className={`w-1.5 h-1.5 rounded-full ${act.status === 'completed' ? 'bg-green-400' : 'bg-red-400'}`} />
                <span className="text-gray-400">{act.action_type}</span>
                {act.target && <span className="text-gray-500">→ {act.target}</span>}
                {act.error && <span className="text-red-400 ml-auto">{act.error}</span>}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
