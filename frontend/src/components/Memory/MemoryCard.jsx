import React from 'react';
import { Edit2, Trash2, Tag, Calendar, ShieldCheck, Sparkles } from 'lucide-react';

export function MemoryCard({ memory, onEdit, onDelete }) {
  const getTypeColor = (type) => {
    switch (type) {
      case 'preference':
        return 'bg-purple-950/60 text-purple-300 border-purple-800/60';
      case 'project':
        return 'bg-blue-950/60 text-blue-300 border-blue-800/60';
      case 'knowledge':
        return 'bg-emerald-950/60 text-emerald-300 border-emerald-800/60';
      case 'episodic':
        return 'bg-amber-950/60 text-amber-300 border-amber-800/60';
      default:
        return 'bg-gray-900 text-gray-300 border-gray-700';
    }
  };

  const formattedDate = new Date(memory.created_at).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });

  return (
    <div className="group bg-[#080808] border border-white/[0.10] hover:border-white/30 p-4 transition-all duration-150 flex flex-col justify-between space-y-3">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span
            className={`font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 border rounded-xs font-semibold ${getTypeColor(
              memory.memory_type
            )}`}
          >
            {memory.memory_type}
          </span>

          <div className="flex items-center gap-1 opacity-60 group-hover:opacity-100 transition-opacity">
            <button
              onClick={() => onEdit(memory)}
              title="Edit memory"
              className="p-1 text-gray-400 hover:text-white transition-colors"
            >
              <Edit2 className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onDelete(memory)}
              title="Delete memory"
              className="p-1 text-gray-400 hover:text-red-400 transition-colors"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <p className="font-mono text-xs text-gray-200 leading-relaxed break-words">
          {memory.content}
        </p>
      </div>

      <div className="pt-2 border-t border-white/[0.06] flex items-center justify-between font-mono text-[10px] text-gray-500">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1">
            <Sparkles className="w-3 h-3 text-amber-400/80" />
            {Math.round(memory.importance * 100)}% imp
          </span>
          <span className="flex items-center gap-1">
            <ShieldCheck className="w-3 h-3 text-emerald-400/80" />
            {Math.round(memory.confidence * 100)}% conf
          </span>
        </div>

        <span className="flex items-center gap-1 text-gray-600">
          <Calendar className="w-3 h-3" />
          {formattedDate}
        </span>
      </div>
    </div>
  );
}
