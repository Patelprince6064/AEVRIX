import React, { useState } from 'react';
import { Terminal, Check, AlertTriangle, ChevronDown, ChevronRight, Clock } from 'lucide-react';

export function ToolCall({ toolCall, toolResult, status = 'completed', error }) {
  const [isExpanded, setIsExpanded] = useState(true);

  const toolName = toolCall?.name || 'tool';
  const args = toolCall?.arguments || {};
  const output = toolResult?.output;
  const durationMs = toolResult?.duration_ms;

  const isRunning = status === 'running' || status === 'started';
  const isFailed = status === 'failed' || Boolean(error);
  const isCompleted = status === 'completed' && !isFailed;

  return (
    <div className="my-2.5 border border-white/[0.16] bg-[#080808] font-mono text-xs animate-fade-in">
      {/* Header Bar */}
      <div
        onClick={() => setIsExpanded((prev) => !prev)}
        className="flex items-center justify-between px-3 py-2 bg-black border-b border-white/[0.12] cursor-pointer hover:bg-white/[0.03] transition-colors select-none"
      >
        <div className="flex items-center gap-2.5">
          <button className="text-gray-400">
            {isExpanded ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
          </button>

          <div className="flex items-center gap-2">
            <Terminal className="w-3.5 h-3.5 text-white" />
            <span className="font-bold text-white uppercase tracking-wider text-[11px]">
              TOOL: {toolName}
            </span>
          </div>
        </div>

        {/* Status Badge */}
        <div className="flex items-center gap-2">
          {durationMs !== undefined && durationMs !== null && (
            <span className="text-[10px] text-gray-500 hidden sm:inline">
              {durationMs.toFixed(1)}ms
            </span>
          )}

          {isRunning && (
            <div className="flex items-center gap-1.5 px-2 py-0.5 bg-white/10 text-white border border-white/30 text-[10px] uppercase font-bold tracking-wider">
              <span className="w-1.5 h-1.5 bg-white animate-ping" />
              <span>RUNNING</span>
            </div>
          )}

          {isCompleted && (
            <div className="flex items-center gap-1 px-2 py-0.5 bg-white text-black text-[10px] uppercase font-bold tracking-wider">
              <Check className="w-3 h-3 stroke-[3]" />
              <span>DONE</span>
            </div>
          )}

          {isFailed && (
            <div className="flex items-center gap-1 px-2 py-0.5 bg-red-600 text-white text-[10px] uppercase font-bold tracking-wider">
              <AlertTriangle className="w-3 h-3 stroke-[2.5]" />
              <span>FAILED</span>
            </div>
          )}
        </div>
      </div>

      {/* Collapsible Content */}
      {isExpanded && (
        <div className="p-3 space-y-2 text-[11px] bg-[#050505] leading-relaxed">
          {/* Input Arguments */}
          <div>
            <div className="text-[9px] uppercase tracking-widest text-gray-500 mb-1">
              // INPUT PARAMETERS
            </div>
            <div className="p-2 bg-black border border-white/[0.08] text-gray-200 overflow-x-auto">
              <pre className="font-mono">
                {typeof args === 'object' ? JSON.stringify(args, null, 2) : String(args)}
              </pre>
            </div>
          </div>

          {/* Execution Result */}
          {output !== undefined && output !== null && (
            <div>
              <div className="text-[9px] uppercase tracking-widest text-gray-500 mb-1">
                // EXECUTION OUTPUT
              </div>
              <div className="p-2 bg-black border border-white/[0.08] text-gray-100 overflow-x-auto font-mono">
                <pre>
                  {typeof output === 'object' ? JSON.stringify(output, null, 2) : String(output)}
                </pre>
              </div>
            </div>
          )}

          {/* Error Details */}
          {error && (
            <div>
              <div className="text-[9px] uppercase tracking-widest text-red-400 mb-1">
                // ERROR
              </div>
              <div className="p-2 bg-red-950/40 border border-red-800 text-red-200 font-mono">
                {typeof error === 'object' ? JSON.stringify(error, null, 2) : String(error)}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
