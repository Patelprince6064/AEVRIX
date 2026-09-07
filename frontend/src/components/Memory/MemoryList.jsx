import React from 'react';
import { MemoryCard } from './MemoryCard';
import { BrainCircuit } from 'lucide-react';

export function MemoryList({
  memories,
  selectedCategory,
  onSelectCategory,
  onEdit,
  onDelete,
  loading,
}) {
  const categories = [
    { id: 'all', label: 'All' },
    { id: 'preference', label: 'Preferences' },
    { id: 'project', label: 'Project' },
    { id: 'semantic', label: 'Facts' },
    { id: 'episodic', label: 'Episodes' },
    { id: 'knowledge', label: 'Knowledge' },
    { id: 'procedural', label: 'Procedures' },
    { id: 'conversational', label: 'Recent' },
  ];

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-1 overflow-x-auto pb-1 border-b border-white/[0.06] scrollbar-none">
        {categories.map((cat) => (
          <button
            key={cat.id}
            onClick={() => onSelectCategory(cat.id)}
            className={`px-3 py-1 text-xs transition-colors whitespace-nowrap ${
              selectedCategory === cat.id
                ? 'text-white border-b border-white'
                : 'text-gray-500 hover:text-gray-300'
            }`}
          >
            {cat.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="h-48 flex items-center justify-center text-xs text-gray-500">
          Loading...
        </div>
      ) : memories.length === 0 ? (
        <div className="h-48 flex flex-col items-center justify-center text-center p-6 border border-dashed border-white/[0.06] text-gray-500 space-y-2">
          <BrainCircuit className="w-8 h-8 opacity-30" />
          <p className="text-xs">No memories in this category</p>
          <p className="text-[10px] text-gray-600">
            Memories are created automatically during conversations.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {memories.map((mem) => (
            <MemoryCard
              key={mem.id}
              memory={mem}
              onEdit={onEdit}
              onDelete={onDelete}
            />
          ))}
        </div>
      )}
    </div>
  );
}
