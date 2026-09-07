import React from 'react';

export function BrowserActionLog({ log }) {
  const typeColors = {
    success: 'text-emerald-400',
    error: 'text-red-400',
    warning: 'text-amber-400',
    info: 'text-gray-400',
  };

  const typeIcons = {
    success: '✓',
    error: '✗',
    warning: '⚠',
    info: '●',
  };

  return (
    <div className="p-3 h-full flex flex-col">
      <h3 className="text-[10px] font-bold uppercase tracking-widest text-gray-500 mb-3 px-1">
        Activity Log
      </h3>
      <div className="flex-1 overflow-y-auto space-y-0.5">
        {log.length === 0 ? (
          <p className="text-[11px] text-gray-600 text-center py-4">No activity yet</p>
        ) : (
          [...log].reverse().map((entry, i) => (
            <div key={i} className="flex items-start gap-1.5 py-1">
              <span className={`text-[10px] mt-0.5 ${typeColors[entry.type] || typeColors.info}`}>
                {typeIcons[entry.type] || typeIcons.info}
              </span>
              <div className="flex-1 min-w-0">
                <p className={`text-[10px] ${typeColors[entry.type] || typeColors.info} break-words`}>
                  {entry.message}
                </p>
                <p className="text-[9px] text-gray-600 font-mono">
                  {new Date(entry.timestamp).toLocaleTimeString()}
                </p>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
