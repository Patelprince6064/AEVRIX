import React from 'react';

export function TypingIndicator() {
  return (
    <div className="flex flex-col gap-1.5 py-3 font-mono animate-fade-in">
      <div className="flex items-center gap-2 text-[10px] uppercase tracking-widest text-gray-500">
        <span className="w-1.5 h-1.5 bg-white animate-pulse" />
        <span className="font-bold text-white">NOVA CORE</span>
        <span>// GENERATING STREAM</span>
      </div>

      <div className="flex items-center gap-2 p-3 bg-[#080808] border border-white/[0.12] text-xs text-gray-300 font-mono">
        <span className="text-gray-500">&gt;</span>
        <span className="tracking-wide">Synthesizing tokens</span>
        <span className="inline-block animate-pulse text-white">...</span>
      </div>
    </div>
  );
}
