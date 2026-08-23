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
  ];

  return (
    <div className="space-y-4">
      {/* Category Tabs */}
      <div className="flex items-center gap-1 overflow-x-auto pb-1 border-b border-white/[0.08] scrollbar-none">
        {categories.map((cat) => (
          <button
            key={cat.id}
            onClick={() => onSelectCategory(cat.id)}
            className={`px-3 py-1 font-mono text-xs uppercase tracking-wider transition-colors whitespace-nowrap ${
              selectedCategory === cat.id
                ? 'text-white border-b-2 border-white font-bold bg-white/[0.04]'
                : 'text-gray-400 hover:text-gray-200'
            }`}
          >
            {cat.label}
          </button>
        ))}
      </div>

      {/* Grid of Memory Cards */}
      {loading ? (
        <div className="h-48 flex items-center justify-center font-mono text-xs text-gray-500">
          Loading memories...
        </div>
      ) : memories.length === 0 ? (
        <div className="h-48 flex flex-col items-center justify-center text-center p-6 border border-dashed border-white/10 font-mono text-gray-500 space-y-2">
          <BrainCircuit className="w-8 h-8 opacity-40" />
          <p className="text-xs">No memories stored in this category yet.</p>
          <p className="text-[10px] text-gray-600">
            Memories are created automatically during conversations or via the create button above.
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
