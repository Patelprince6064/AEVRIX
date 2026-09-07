import React from 'react';

export function BrowserSessionList({ sessions, activeSessionId, onSelect, onClose }) {
  return (
    <div className="p-3">
      <h3 className="text-[10px] font-bold uppercase tracking-widest text-gray-500 mb-3 px-1">
        Sessions [{sessions.length}]
      </h3>
      <div className="space-y-1">
        {sessions.map(session => (
          <div
            key={session.session_id}
            onClick={() => onSelect(session)}
            className={`
              p-2.5 cursor-pointer transition-colors group
              ${session.session_id === activeSessionId
                ? 'bg-white/[0.08] border border-white/[0.12]'
                : 'hover:bg-white/[0.04] border border-transparent'}
            `}
          >
            <div className="flex items-center justify-between mb-1">
              <span className={`w-1.5 h-1.5 rounded-full ${
                session.status === 'ready' || session.status === 'running'
                  ? 'bg-emerald-400'
                  : session.status === 'terminated'
                  ? 'bg-gray-600'
                  : 'bg-amber-400'
              }`} />
              <button
                onClick={(e) => { e.stopPropagation(); onClose(session.session_id); }}
                className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 text-[10px] transition-all"
              >
                close
              </button>
            </div>
            <p className="text-[11px] text-gray-300 truncate font-mono">
              {session.current_url || 'No URL'}
            </p>
            <p className="text-[10px] text-gray-600 truncate">
              {session.current_title || session.status}
            </p>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-[9px] text-gray-600">{session.action_count} actions</span>
              <span className="text-[9px] text-gray-600">{session.screenshot_count} screenshots</span>
            </div>
          </div>
        ))}
        {sessions.length === 0 && (
          <p className="text-[11px] text-gray-600 text-center py-4">No sessions yet</p>
        )}
      </div>
    </div>
  );
}
