import React from 'react';
import { Search, X } from 'lucide-react';

export function MemorySearch({ query, onChange, onClear }) {
  return (
    <div className="relative flex items-center border border-white/[0.08] focus-within:border-white/[0.2] transition-colors w-full">
      <Search className="absolute left-3 w-3.5 h-3.5 text-gray-600" />
      <input
        type="text"
        placeholder="Search memories..."
        value={query}
        onChange={(e) => onChange(e.target.value)}
        className="w-full pl-9 pr-8 py-2 text-xs bg-transparent text-white placeholder:text-gray-600 focus:outline-none"
      />
      {query && (
        <button
          onClick={onClear}
          className="absolute right-2.5 p-0.5 text-gray-500 hover:text-white transition-colors"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      )}
    </div>
  );
}
