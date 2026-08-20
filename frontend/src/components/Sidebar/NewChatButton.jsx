import React from 'react';
import { Plus } from 'lucide-react';

export function NewChatButton({ onClick, disabled }) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className="w-full flex items-center justify-between px-3.5 py-2.5 bg-white text-black hover:bg-[#E5E5E5] disabled:opacity-30 transition-all active:scale-[0.99] font-mono text-xs uppercase tracking-wider font-bold border border-white"
    >
      <div className="flex items-center gap-2">
        <Plus className="w-3.5 h-3.5 stroke-[2.5]" />
        <span>+ New Session</span>
      </div>
      <kbd className="hidden sm:inline-block px-1.5 py-0.5 text-[9px] font-mono bg-black text-white border border-black/30">
        Ctrl+N
      </kbd>
    </button>
  );
}
