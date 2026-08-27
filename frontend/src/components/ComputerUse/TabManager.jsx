import React from 'react';

export function TabManager({ tabs = [], onSwitch, onClose, onNewTab }) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-500">Tabs ({tabs.length})</span>
        <button
          onClick={onNewTab}
          className="text-xs text-blue-400 hover:text-blue-300"
        >
          + New
        </button>
      </div>
      <div className="space-y-1">
        {tabs.map((tab, i) => (
          <div
            key={tab.tab_id || i}
            className={`flex items-center gap-2 px-2 py-1.5 text-xs rounded cursor-pointer ${
              tab.active
                ? 'bg-white/[0.08] text-white'
                : 'text-gray-400 hover:bg-white/[0.04]'
            }`}
            onClick={() => onSwitch?.(tab.tab_id)}
          >
            <span className="flex-1 truncate">
              {tab.title || tab.url || `Tab ${i + 1}`}
            </span>
            {tabs.length > 1 && (
              <button
                onClick={e => { e.stopPropagation(); onClose?.(tab.tab_id); }}
                className="text-gray-600 hover:text-red-400"
              >
                ×
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
