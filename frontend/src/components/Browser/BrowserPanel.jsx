import React, { useState } from 'react';

export function BrowserPanel({ session, loading, onAction, onRefresh }) {
  const [activeTab, setActiveTab] = useState('info');

  const quickActions = [
    { label: 'Back', action: () => onAction('go_back'), icon: '←' },
    { label: 'Forward', action: () => onAction('go_forward'), icon: '→' },
    { label: 'Reload', action: () => onAction('reload'), icon: '↻' },
    { label: 'Screenshot', action: () => onAction('screenshot'), icon: '📷' },
    { label: 'Extract', action: () => onAction('extract_text'), icon: '📋' },
    { label: 'Observe', action: () => onAction('extract_elements'), icon: '🔍' },
  ];

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Status Bar */}
      <div className="px-6 py-2 border-b border-white/[0.06] bg-white/[0.02] flex items-center justify-between">
        <div className="flex items-center gap-4">
          <span className="text-[10px] text-gray-500 font-mono truncate max-w-md">
            {session.current_url || 'about:blank'}
          </span>
          {session.current_title && (
            <span className="text-[10px] text-gray-400 truncate max-w-xs">
              — {session.current_title}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1">
          {quickActions.map(qa => (
            <button
              key={qa.label}
              onClick={qa.action}
              disabled={loading}
              className="px-2 py-1 text-[10px] text-gray-400 hover:text-white hover:bg-white/[0.06] transition-colors disabled:opacity-50"
              title={qa.label}
            >
              {qa.icon} {qa.label}
            </button>
          ))}
          <button
            onClick={onRefresh}
            className="px-2 py-1 text-[10px] text-gray-400 hover:text-white hover:bg-white/[0.06] transition-colors"
          >
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-white/[0.06]">
        {['info', 'actions', 'screenshots'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 text-[11px] font-medium transition-colors ${
              activeTab === tab
                ? 'text-white border-b-2 border-blue-500'
                : 'text-gray-500 hover:text-gray-300'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6">
        {activeTab === 'info' && (
          <div className="space-y-4">
            <InfoRow label="Session ID" value={session.session_id} />
            <InfoRow label="Status" value={session.status} />
            <InfoRow label="URL" value={session.current_url || '—'} />
            <InfoRow label="Title" value={session.current_title || '—'} />
            <InfoRow label="Actions" value={String(session.action_count)} />
            <InfoRow label="Navigations" value={String(session.navigation_count)} />
            <InfoRow label="Screenshots" value={String(session.screenshot_count)} />
            <InfoRow label="Downloads" value={String(session.download_count)} />
            {session.error && (
              <div className="p-3 bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
                {session.error}
              </div>
            )}
          </div>
        )}

        {activeTab === 'actions' && (
          <div className="space-y-1">
            {(session.actions || []).length === 0 ? (
              <p className="text-xs text-gray-600 text-center py-8">No actions yet</p>
            ) : (
              (session.actions || []).map((action, i) => (
                <div key={i} className="flex items-center gap-2 py-1.5 text-xs">
                  <span className={action.status === 'completed' ? 'text-emerald-400' : 'text-red-400'}>
                    {action.status === 'completed' ? '✓' : '✗'}
                  </span>
                  <span className="text-gray-400 font-mono">{action.action_type}</span>
                  {action.target && <span className="text-gray-500">→ {action.target}</span>}
                  {action.error && <span className="text-red-400 ml-auto">{action.error}</span>}
                </div>
              ))
            )}
          </div>
        )}

        {activeTab === 'screenshots' && (
          <div className="grid grid-cols-2 gap-3">
            {(session.screenshots || []).length === 0 ? (
              <p className="text-xs text-gray-600 text-center py-8 col-span-2">No screenshots yet</p>
            ) : (
              (session.screenshots || []).map((ss, i) => (
                <div key={i} className="border border-white/[0.08] p-2">
                  <p className="text-[10px] text-gray-500 font-mono">{ss.filename}</p>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      {/* Quick Action Bar */}
      <div className="border-t border-white/[0.06] p-3 flex items-center gap-2">
        <QuickAction label="Scroll Down" onClick={() => onAction('scroll', '', { direction: 'down' })} />
        <QuickAction label="Scroll Up" onClick={() => onAction('scroll', '', { direction: 'up' })} />
      </div>
    </div>
  );
}

function InfoRow({ label, value }) {
  return (
    <div className="flex items-start gap-3">
      <span className="text-[10px] text-gray-500 uppercase tracking-wider w-24 shrink-0 pt-0.5">{label}</span>
      <span className="text-xs text-gray-300 font-mono break-all">{value}</span>
    </div>
  );
}

function QuickAction({ label, onClick }) {
  return (
    <button
      onClick={onClick}
      className="px-2.5 py-1 text-[10px] text-gray-400 hover:text-white bg-white/[0.04] hover:bg-white/[0.08] border border-white/[0.06] transition-colors"
    >
      {label}
    </button>
  );
}
