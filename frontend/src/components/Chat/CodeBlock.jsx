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
    <div className="relative my-4 border border-white/[0.1] bg-[#050505] text-xs shadow-none">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-1.5 bg-black border-b border-white/[0.08] text-gray-500 text-[10px]">
        <div className="flex items-center gap-2">
          <Terminal className="w-3 h-3 text-gray-500" />
          <span className="text-gray-400">
            {language || 'code'}
          </span>
        </div>

        <button
          onClick={handleCopy}
          className="text-[10px] text-gray-500 hover:text-white transition-colors"
          title="Copy code"
        >
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>

      {/* Code */}
      <pre className="p-4 overflow-x-auto text-gray-200 leading-relaxed font-mono text-[11px] selection:bg-white selection:text-black">
        <code>{value}</code>
      </pre>
    </div>
  );
}
