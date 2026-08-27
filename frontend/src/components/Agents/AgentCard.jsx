import React from 'react';
import { Bot, Clock, Check, X, AlertTriangle } from 'lucide-react';

const statusStyles = {
  completed: { icon: Check, color: 'text-green-400', badge: 'bg-green-400/10 text-green-400' },
  running: { icon: Clock, color: 'text-blue-400', badge: 'bg-blue-400/10 text-blue-400' },
  failed: { icon: X, color: 'text-red-400', badge: 'bg-red-400/10 text-red-400' },
  waiting: { icon: Clock, color: 'text-gray-400', badge: 'bg-gray-400/10 text-gray-400' },
  retrying: { icon: AlertTriangle, color: 'text-yellow-400', badge: 'bg-yellow-400/10 text-yellow-400' },
};

function formatTime(ts) {
  if (!ts) return null;
  return new Date(ts).toLocaleTimeString();
}

function duration(start, end) {
  if (!start) return null;
  const ms = (end ? new Date(end) : Date.now()) - new Date(start);
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

export function AgentCard({ agent }) {
  if (!agent) return null;

  const config = statusStyles[agent.status] || statusStyles.waiting;
  const Icon = config.icon;

  return (
    <div className="bg-[#050505] border border-white/[0.12] rounded-lg p-4 hover:bg-white/[0.03] transition-colors">
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <Bot size={16} className={config.color} />
          <span className="text-sm font-medium text-[#F5F5F5]">
            {agent.agent_type || 'Unknown Agent'}
          </span>
        </div>
        <span className={`text-xs px-2 py-0.5 rounded-full ${config.badge}`}>
          {agent.status}
        </span>
      </div>

      {agent.task_description && (
        <p className="text-xs text-gray-400 mb-3 line-clamp-2">{agent.task_description}</p>
      )}

      <div className="flex items-center gap-4 text-xs text-gray-500">
        {agent.started_at && (
          <span className="flex items-center gap-1">
            <Clock size={10} />
            {formatTime(agent.started_at)}
          </span>
        )}
        {agent.started_at && (
          <span>{duration(agent.started_at, agent.completed_at)}</span>
        )}
      </div>

      {agent.error && (
        <div className="mt-2 p-2 rounded bg-red-400/5 border border-red-400/20">
          <p className="text-xs text-red-400 truncate">{agent.error}</p>
        </div>
      )}
    </div>
  );
}
