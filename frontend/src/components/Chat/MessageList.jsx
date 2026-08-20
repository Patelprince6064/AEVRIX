import React, { useRef, useEffect } from 'react';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { ArrowRight } from 'lucide-react';

const SUGGESTIONS = [
  {
    tag: '#1 MULTI-STEP COMPARISON',
    title: 'Calculate & Compare',
    prompt: 'Calculate 120 * 15, calculate 500 / 4, and tell me which result is larger.',
    cmd: '$ plan: compare(120*15, 500/4)',
  },
  {
    tag: '#2 DEPENDENT WORKFLOW',
    title: 'Conditional Arithmetic',
    prompt: 'Calculate 1250 * 4. If the result is greater than 3000, calculate the difference.',
    cmd: '$ plan: if(1250*4 > 3000) diff()',
  },
  {
    tag: '#3 TOOL EXECUTION',
    title: 'Time in Asia/Kolkata',
    prompt: 'What time is it in Asia/Kolkata?',
    cmd: '$ current_time "Asia/Kolkata"',
  },
];

export function MessageList({
  messages,
  isStreaming,
  streamingContent,
  activeToolCalls = [],
  agentActivity = null,
  onCancelTask = null,
  onSelectPrompt,
}) {
  const containerRef = useRef(null);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingContent, isStreaming, activeToolCalls, agentActivity]);

  if (messages.length === 0 && !isStreaming) {
    return (
      <div className="flex-1 flex flex-col justify-center px-4 md:px-12 py-10 max-w-4xl mx-auto w-full animate-fade-in">
        {/* Eyebrow */}
        <div className="flex items-center gap-3 mb-4 font-mono text-[11px] uppercase tracking-[0.2em] text-gray-400">
          <span className="w-2 h-2 bg-white"></span>
          <span>Open Source • MIT License • Phase 3 Autonomous Planning & Agent Loop</span>
        </div>

        {/* Hermes-style Editorial Headline */}
        <h1 className="font-serif text-4xl sm:text-6xl md:text-7xl font-normal tracking-tight text-white leading-[0.95] mb-6 uppercase">
          <span>The Agent</span><br />
          <span>That Grows</span><br />
          <span className="italic font-light text-gray-300">With You</span>
        </h1>

        <p className="font-mono text-xs md:text-sm text-gray-400 max-w-xl mb-10 leading-relaxed">
          NOVA Agent is an autonomous multi-step reasoning and planning platform equipped with goal decomposition, dynamic replanning, safe tool execution, and real-time execution tracking.
        </p>

        {/* Terminal Prompt Suggestion Boxes */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 w-full">
          {SUGGESTIONS.map((item, idx) => (
            <button
              key={idx}
              onClick={() => onSelectPrompt?.(item.prompt)}
              className="flex flex-col text-left p-4 bg-[#050505] hover:bg-[#0E0E0E] border border-white/[0.14] hover:border-white transition-all group duration-200"
            >
              <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-widest text-gray-500 mb-2">
                <span>{item.tag}</span>
                <ArrowRight className="w-3 h-3 text-gray-500 group-hover:text-white group-hover:translate-x-1 transition-all" />
              </div>

              <span className="font-bold text-xs text-white uppercase tracking-wider mb-2 font-mono">
                {item.title}
              </span>

              <div className="mt-auto pt-2 border-t border-white/[0.08] font-mono text-[11px] text-gray-400 flex items-center gap-1.5">
                <span className="text-white font-bold">&gt;</span>
                <span className="truncate">{item.cmd}</span>
              </div>
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div ref={containerRef} className="flex-1 overflow-y-auto px-4 md:px-12 py-6 space-y-4">
      <div className="max-w-4xl mx-auto space-y-4">
        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} onCancelTask={onCancelTask} />
        ))}

        {isStreaming && (
          <>
            {streamingContent || activeToolCalls.length > 0 || agentActivity ? (
              <MessageBubble
                message={{
                  id: 'streaming-active',
                  role: 'assistant',
                  content: streamingContent,
                  created_at: new Date().toISOString(),
                }}
                isStreaming={true}
                activeToolCalls={activeToolCalls}
                agentActivity={agentActivity}
                onCancelTask={onCancelTask}
              />
            ) : (
              <TypingIndicator />
            )}
          </>
        )}

        <div ref={bottomRef} className="h-2" />
      </div>
    </div>
  );
}
