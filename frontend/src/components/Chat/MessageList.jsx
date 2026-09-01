import React, { useRef, useEffect } from 'react';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { ArrowRight } from 'lucide-react';

const SUGGESTIONS = [
  {
    title: 'Analyze a project',
    prompt: 'Analyze the current project structure and identify areas for improvement.',
  },
  {
    title: 'Research a topic',
    prompt: 'Research the latest best practices for building autonomous AI agents.',
  },
  {
    title: 'Debug code',
    prompt: 'Help me debug the issue in my application and suggest a fix.',
  },
  {
    title: 'Analyze data',
    prompt: 'Analyze this dataset and identify key patterns, trends, and insights.',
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
      <div className="flex-1 flex flex-col items-center justify-center px-4 md:px-12 py-10 max-w-3xl mx-auto w-full animate-fade-in text-center">
        <h1 className="font-serif text-3xl sm:text-4xl font-light text-white mb-3">
          What can AEVRIX help you with?
        </h1>

        <p className="text-sm text-gray-400 max-w-lg mb-10 leading-relaxed">
          Give AEVRIX a goal. It can plan, reason, use tools, and verify results.
        </p>

        {/* Quick Actions */}
        <div className="flex flex-col gap-2 w-full max-w-md">
          {SUGGESTIONS.map((item, idx) => (
            <button
              key={idx}
              onClick={() => onSelectPrompt?.(item.prompt)}
              className="flex items-center justify-between px-4 py-3 text-left bg-[#080808] hover:bg-[#0E0E0E] border border-white/[0.08] hover:border-white/[0.2] transition-all group"
            >
              <span className="text-[13px] text-gray-300 group-hover:text-white transition-colors">
                {item.title}
              </span>
              <ArrowRight className="w-3.5 h-3.5 text-gray-600 group-hover:text-white group-hover:translate-x-1 transition-all" />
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
