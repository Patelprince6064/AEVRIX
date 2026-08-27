import React from 'react';

export function ActionTimeline({ actions = [] }) {
  if (actions.length === 0) {
    return (
      <div className="text-center py-4 text-gray-600 text-xs">
        No actions yet
      </div>
    );
  }

  return (
    <div className="space-y-1">
      {actions.map((action, i) => {
        const icons = {
          navigate: '🌐', click: '👆', type: '⌨️', scroll: '📜', screenshot: '📷',
          select: '📋', new_tab: '➕', switch_tab: '↔️', close_tab: '❌',
          go_back: '◀️', go_forward: '▶️', reload: '🔄', upload: '📤',
          download: '📥', wait: '⏳', hover: '🖱️', press_key: '⌨️',
          check: '☑️', uncheck: '☐', drag: '🤝', drop: '📎',
        };
        const statusIcon = action.status === 'completed' ? '✓' : action.status === 'failed' ? '✗' : '●';
        const statusColor = action.status === 'completed' ? 'text-green-400'
          : action.status === 'failed' ? 'text-red-400' : 'text-yellow-400';

        return (
          <div key={action.id || i} className="flex items-start gap-2 text-xs px-2 py-1.5 rounded hover:bg-white/[0.03]">
            <span className="mt-0.5">{icons[action.action_type] || '⚡'}</span>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-gray-300 capitalize">{action.action_type?.replace('_', ' ')}</span>
                {action.target && <span className="text-gray-500 truncate">→ {action.target}</span>}
              </div>
              {action.error && (
                <div className="text-red-400 mt-0.5">{action.error}</div>
              )}
            </div>
            <span className={`font-mono ${statusColor}`}>{statusIcon}</span>
          </div>
        );
      })}
    </div>
  );
}
