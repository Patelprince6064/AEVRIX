import React from 'react';
import { Edit2, Trash2, Tag, Calendar, ShieldCheck, Sparkles } from 'lucide-react';

export function MemoryCard({ memory, onEdit, onDelete }) {
  const getTypeColor = (type) => {
    switch (type) {
      case 'preference':
        return 'text-purple-400';
      case 'project':
        return 'text-blue-400';
      case 'knowledge':
        return 'text-emerald-400';
      case 'episodic':
        return 'text-amber-400';
      default:
        return 'text-gray-400';
    }
  };

  const formattedDate = memory.created_at
    ? new Date(memory.created_at).toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      })
    : null;

  return (
    <div className="group bg-[#080808] border border-white/[0.06] hover:border-white/[0.15] p-4 transition-all duration-150 flex flex-col justify-between space-y-3">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className={`text-[10px] ${getTypeColor(memory.memory_type)}`}>
            {memory.memory_type}
          </span>

          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <button
              onClick={() => onEdit(memory)}
              title="Edit"
              className="p-1 text-gray-500 hover:text-white transition-colors"
            >
              <Edit2 className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onDelete(memory)}
              title="Delete"
              className="p-1 text-gray-500 hover:text-red-400 transition-colors"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <p className="text-xs text-gray-300 leading-relaxed break-words">
          {memory.content}
        </p>
      </div>

      <div className="pt-2 border-t border-white/[0.04] flex items-center justify-between text-[10px] text-gray-600">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1">
            <Sparkles className="w-3 h-3" />
            {Math.round(memory.importance * 100)}%
          </span>
          <span className="flex items-center gap-1">
            <ShieldCheck className="w-3 h-3" />
            {Math.round(memory.confidence * 100)}%
          </span>
        </div>

        {formattedDate && (
          <span className="flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            {formattedDate}
          </span>
        )}
      </div>
    </div>
  );
}
