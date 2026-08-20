import React, { useState } from 'react';
import { Check, Copy, Terminal } from 'lucide-react';

export function CodeBlock({ language, value }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy code:', err);
    }
  };

  return (
    <div className="relative my-4 border border-white/[0.15] bg-[#050505] font-mono text-xs shadow-none">
      {/* Terminal Title Bar */}
      <div className="flex items-center justify-between px-3 py-1.5 bg-black border-b border-white/[0.12] text-gray-400 font-mono text-[10px]">
        <div className="flex items-center gap-2">
          <Terminal className="w-3 h-3 text-white" />
          <span className="uppercase tracking-widest font-bold text-white">
            // {language || 'code'}
          </span>
        </div>

        <button
          onClick={handleCopy}
          className="font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 border border-white/20 hover:border-white hover:text-white transition-colors flex items-center gap-1"
          title="Copy code"
        >
          {copied ? (
            <>
              <Check className="w-3 h-3 text-white" />
              <span className="text-white font-bold">COPIED</span>
            </>
          ) : (
            <>
              <Copy className="w-3 h-3" />
              <span>COPY</span>
            </>
          )}
        </button>
      </div>

      {/* Code content */}
      <pre className="p-4 overflow-x-auto text-gray-100 leading-relaxed font-mono selection:bg-white selection:text-black">
        <code>{value}</code>
      </pre>
    </div>
  );
}
