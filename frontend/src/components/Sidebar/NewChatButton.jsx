import React from 'react';
import { Plus } from 'lucide-react';

export function NewChatButton({ onClick, disabled }) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className="w-full flex items-center justify-center gap-2 px-3 py-2 bg-white text-black hover:bg-gray-200 disabled:opacity-30 transition-all text-xs font-medium"
    >
      <Plus className="w-3.5 h-3.5 stroke-[2]" />
      <span>New Session</span>
      <kbd className="hidden sm:inline-block ml-2 px-1.5 py-0.5 text-[9px] font-mono text-gray-500 bg-gray-100 border border-gray-200">
        Ctrl+N
      </kbd>
    </button>
  );
}
