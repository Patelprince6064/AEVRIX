import React, { useState } from 'react';
import { ChevronRight, ChevronDown, Check, X, Clock, Loader, AlertTriangle } from 'lucide-react';

const statusConfig = {
  completed: { icon: Check, color: 'text-green-400', bg: 'bg-green-400/10' },
  running: { icon: Loader, color: 'text-blue-400', bg: 'bg-blue-400/10' },
  waiting: { icon: Clock, color: 'text-gray-500', bg: 'bg-gray-500/10' },
  failed: { icon: X, color: 'text-red-400', bg: 'bg-red-400/10' },
  retrying: { icon: AlertTriangle, color: 'text-yellow-400', bg: 'bg-yellow-400/10' },
};

function TreeNode({ node, depth = 0, onSelectTask }) {
  const [expanded, setExpanded] = useState(true);
  const config = statusConfig[node.status] || statusConfig.waiting;
  const Icon = config.icon;
  const hasChildren = node.children && node.children.length > 0;

  return (
    <div>
      <div
        className={`flex items-center gap-2 py-1.5 px-2 rounded cursor-pointer hover:bg-white/[0.05] group`}
        style={{ paddingLeft: `${depth * 20 + 8}px` }}
        onClick={() => {
          if (hasChildren) setExpanded(!expanded);
          onSelectTask?.(node.task_id);
        }}
      >
        {hasChildren ? (
          expanded ? (
            <ChevronDown size={14} className="text-gray-500 shrink-0" />
          ) : (
            <ChevronRight size={14} className="text-gray-500 shrink-0" />
          )
        ) : (
          <span className="w-[14px] shrink-0" />
        )}
        <Icon
          size={14}
          className={`${config.color} shrink-0 ${node.status === 'running' ? 'animate-spin' : ''}`}
        />
        <span className="text-sm text-[#F5F5F5] truncate">{node.task_id}</span>
      </div>
      {expanded && hasChildren && (
        <div>
          {node.children.map((child) => (
            <TreeNode
              key={child.task_id}
              node={child}
              depth={depth + 1}
              onSelectTask={onSelectTask}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export function AgentTaskTree({ tree, onSelectTask }) {
  if (!tree) return null;

  return (
    <div className="bg-[#050505] border border-white/[0.12] rounded-lg p-3">
      <h3 className="text-sm font-medium text-gray-400 mb-2 px-2">Task Tree</h3>
      <div className="space-y-0.5">
        <TreeNode node={tree} onSelectTask={onSelectTask} />
      </div>
    </div>
  );
}
