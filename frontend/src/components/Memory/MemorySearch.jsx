import React from 'react';
import { Search, X } from 'lucide-react';

export function MemorySearch({ query, onChange, onClear }) {
  return (
    <div className="relative flex items-center bg-[#080808] border border-white/[0.12] focus-within:border-white transition-colors w-full">
      <span className="pl-3 font-mono text-xs text-gray-500">
        <Search className="w-3.5 h-3.5" />
      </span>
      <input
        type="text"
        placeholder="Search memories semantically or by keyword..."
        value={query}
        onChange={(e) => onChange(e.target.value)}
        className="w-full pl-2.5 pr-8 py-2 text-xs bg-transparent text-white font-mono placeholder:text-gray-600 focus:outline-none"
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
