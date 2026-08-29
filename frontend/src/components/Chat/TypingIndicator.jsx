import React from 'react';

export function TypingIndicator() {
  return (
    <div className="flex flex-col gap-1.5 py-3 animate-fade-in">
      <div className="flex items-center gap-2">
        <span className="text-[11px] font-serif italic text-white">AEVRIX</span>
      </div>

      <div className="flex items-center gap-2 px-4 py-3 bg-[#080808] border border-white/[0.08] text-xs text-gray-400">
        <span className="inline-block w-1.5 h-1.5 bg-white rounded-full animate-pulse" />
        <span>Thinking...</span>
      </div>
    </div>
  );
}
