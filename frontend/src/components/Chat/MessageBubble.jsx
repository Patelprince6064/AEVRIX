import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Copy, Check } from 'lucide-react';
import { CodeBlock } from './CodeBlock';
import { ToolCall } from '../ToolExecution/ToolCall';
import { AgentActivityPanel } from '../AgentActivity/AgentActivityPanel';
import { formatTime } from '../../utils/date';

export function MessageBubble({
  message,
  isStreaming = false,
  activeToolCalls = [],
  agentActivity = null,
  onCancelTask = null,
}) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const handleCopyMessage = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy message:', err);
    }
  };

  if (isUser) {
    return (
      <div className="flex flex-col items-end py-3 animate-fade-in group">
        <div className="flex items-center gap-2 mb-1.5 font-mono text-[10px] uppercase tracking-widest text-gray-500">
          <span>// INPUT</span>
          {message.created_at && <span>{formatTime(message.created_at)}</span>}
        </div>

        <div className="max-w-[85%] md:max-w-[75%] p-4 bg-[#0A0A0A] border border-white/[0.18] text-white text-sm leading-relaxed shadow-sm">
          <p className="whitespace-pre-wrap break-words font-mono text-xs md:text-sm text-gray-100">{message.content}</p>
        </div>
      </div>
    );
  }

  const toolExecutions = message.toolExecutions || [];
  const displayActivity = isStreaming ? agentActivity : message.agentActivity;

  return (
    <div className="flex flex-col py-3 animate-fade-in group">
      {/* Editorial Header */}
      <div className="flex items-center justify-between gap-2 mb-1.5 font-mono text-[10px] uppercase tracking-widest text-gray-500">
        <div className="flex items-center gap-2">
          <span className="w-1.5 h-1.5 bg-white" />
          <span className="font-bold text-white">NOVA CORE</span>
          <span>// OUTPUT</span>
          {message.created_at && <span>{formatTime(message.created_at)}</span>}
        </div>

        {!isStreaming && message.content && (
          <button
            onClick={handleCopyMessage}
            className="opacity-0 group-hover:opacity-100 flex items-center gap-1 font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 border border-white/20 hover:border-white text-gray-400 hover:text-white transition-all"
            title="Copy message"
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
        )}
      </div>

      {/* Agent Activity / Multi-step Plan View */}
      {displayActivity && (
        <AgentActivityPanel
          activity={displayActivity}
          isStreaming={isStreaming}
          onCancelTask={onCancelTask}
        />
      )}

      {/* Tool Executions (Persisted) */}
      {!isStreaming && toolExecutions.length > 0 && (
        <div className="space-y-2 mb-2">
          {toolExecutions.map((item, idx) => (
            <ToolCall
              key={idx}
              toolCall={item.toolCall}
              toolResult={item.toolResult}
              status={item.status || 'completed'}
              error={item.error}
            />
          ))}
        </div>
      )}

      {/* Live Tool Executions (during streaming active turn) */}
      {isStreaming && activeToolCalls.length > 0 && (
        <div className="space-y-2 mb-2">
          {activeToolCalls.map((item, idx) => (
            <ToolCall
              key={idx}
              toolCall={item.toolCall}
              toolResult={item.toolResult}
              status={item.status}
              error={item.error}
            />
          ))}
        </div>
      )}

      {/* Structured Content Frame (only if text content exists) */}
      {(message.content || isStreaming) && (
        <div className="p-4 md:p-5 bg-black border border-white/[0.12] text-sm text-gray-200 leading-relaxed">
          <div className={`markdown-body ${isStreaming ? 'streaming-cursor' : ''}`}>
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ node, inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '');
                  const codeString = String(children).replace(/\n$/, '');

                  if (!inline && match) {
                    return <CodeBlock language={match[1]} value={codeString} />;
                  }

                  if (!inline && codeString.includes('\n')) {
                    return <CodeBlock language="text" value={codeString} />;
                  }

                  return (
                    <code className={className} {...props}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
}
