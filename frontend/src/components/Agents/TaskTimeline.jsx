import React from 'react';
import { Clock, Play, Check, X, AlertTriangle, RotateCcw } from 'lucide-react';

const eventConfig = {
  started: { icon: Play, color: 'text-blue-400', bg: 'bg-blue-400/10' },
  completed: { icon: Check, color: 'text-green-400', bg: 'bg-green-400/10' },
  failed: { icon: X, color: 'text-red-400', bg: 'bg-red-400/10' },
  retried: { icon: RotateCcw, color: 'text-yellow-400', bg: 'bg-yellow-400/10' },
  warning: { icon: AlertTriangle, color: 'text-yellow-400', bg: 'bg-yellow-400/10' },
};

function formatTimestamp(ts) {
  if (!ts) return '';
  return new Date(ts).toLocaleTimeString();
}

export function TaskTimeline({ events }) {
  if (!events || events.length === 0) return null;

  return (
    <div className="bg-[#050505] border border-white/[0.12] rounded-lg p-4">
      <h3 className="text-sm font-medium text-gray-400 mb-3 px-1">Timeline</h3>
      <div className="relative">
        <div className="absolute left-[15px] top-2 bottom-2 w-px bg-white/[0.08]" />
        <div className="space-y-1">
          {events.map((event, i) => {
            const config = eventConfig[event.event_type] || eventConfig.started;
            const Icon = config.icon;
            return (
              <div key={i} className="relative flex items-start gap-3 py-2 px-1">
                <div className={`relative z-10 p-1 rounded-full ${config.bg}`}>
                  <Icon size={12} className={config.color} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-[#F5F5F5] truncate">
                      {event.description || event.event_type}
                    </span>
                    {event.agent_type && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/[0.06] text-gray-500 shrink-0">
                        {event.agent_type}
                      </span>
                    )}
                  </div>
                  <p className="text-[10px] text-gray-500 mt-0.5">
                    {formatTimestamp(event.timestamp)}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
