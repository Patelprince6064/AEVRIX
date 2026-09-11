import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Copy, Check, FileText } from 'lucide-react';
import { CodeBlock } from './CodeBlock';
import { ToolCall } from '../ToolExecution/ToolCall';
import { AgentActivityPanel } from '../AgentActivity/AgentActivityPanel';
import { ArtifactDownloadCard } from '../Artifacts/ArtifactDownloadCard';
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
        <div className="max-w-[85%] md:max-w-[75%] p-4 bg-[#0A0A0A] border border-white/[0.15] text-white text-sm leading-relaxed">
          <p className="whitespace-pre-wrap break-words text-gray-100">{message.content}</p>
        </div>
        {message.created_at && (
          <span className="mt-1.5 text-[10px] text-gray-600">{formatTime(message.created_at)}</span>
        )}
      </div>
    );
  }

  const toolExecutions = message.toolExecutions || [];
  const displayActivity = isStreaming ? agentActivity : message.agentActivity;

  return (
    <div className="flex flex-col py-3 animate-fade-in group">
      {/* Header */}
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <div className="flex items-center gap-2">
          <span className="text-[11px] font-serif italic text-white">AEVRIX</span>
          {message.created_at && (
            <span className="text-[10px] text-gray-600">{formatTime(message.created_at)}</span>
          )}
        </div>

        {!isStreaming && message.content && (
          <button
            onClick={handleCopyMessage}
            className="opacity-0 group-hover:opacity-100 text-[10px] text-gray-500 hover:text-white transition-all"
            title="Copy message"
          >
            {copied ? 'Copied' : 'Copy'}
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

      {/* Artifact Download Cards */}
      {!isStreaming && message.artifacts && message.artifacts.length > 0 && (
        <div className="space-y-2 mb-2">
          {message.artifacts.map((artifact, idx) => (
            <ArtifactDownloadCard key={artifact.artifact_id || idx} artifact={artifact} />
          ))}
        </div>
      )}

      {/* Live Artifact Cards (during streaming when tool completes) */}
      {isStreaming && activeToolCalls.length > 0 && (() => {
        const liveArtifacts = activeToolCalls
          .filter(tc => tc.status === 'completed' && tc.toolResult?.output?.artifact_id)
          .map(tc => tc.toolResult.output);
        return liveArtifacts.length > 0 ? (
          <div className="space-y-2 mb-2">
            {liveArtifacts.map((a, idx) => (
              <ArtifactDownloadCard key={a.artifact_id || idx} artifact={a} />
            ))}
          </div>
        ) : null;
      })()}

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

      {/* Document Source Citations */}
      {!isStreaming && message.documentSources && message.documentSources.length > 0 && (
        <div className="mt-2 p-3 bg-[#080808] border border-white/[0.08] text-xs">
          <div className="flex items-center gap-1.5 mb-2 text-gray-500">
            <FileText className="w-3 h-3" />
            <span className="font-medium uppercase tracking-wider text-[10px]">Sources</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {message.documentSources.map((source, idx) => (
              <span
                key={idx}
                className="inline-flex items-center gap-1 px-2 py-1 bg-white/[0.04] border border-white/[0.08] text-gray-400 font-mono text-[10px]"
              >
                <span className="text-gray-300">{source.filename}</span>
                {source.page_number && <span className="text-gray-600">p.{source.page_number}</span>}
                <span className="text-gray-600">({(source.similarity_score * 100).toFixed(0)}%)</span>
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
