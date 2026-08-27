import React from 'react';
import { FileText, AlertTriangle, Info } from 'lucide-react';

export function AgentResult({ result }) {
  if (!result) return null;

  const hasArtifacts = result.artifacts && result.artifacts.length > 0;
  const hasWarnings = result.warnings && result.warnings.length > 0;
  const hasErrors = result.errors && result.errors.length > 0;

  return (
    <div className="bg-[#050505] border border-white/[0.12] rounded-lg p-4 space-y-3">
      <div className="flex items-center gap-2">
        <FileText size={16} className="text-gray-400" />
        <h3 className="text-sm font-medium text-gray-400">Result</h3>
        {result.status && (
          <span
            className={`text-xs px-2 py-0.5 rounded-full ${
              result.status === 'completed'
                ? 'bg-green-400/10 text-green-400'
                : result.status === 'failed'
                ? 'bg-red-400/10 text-red-400'
                : 'bg-gray-400/10 text-gray-400'
            }`}
          >
            {result.status}
          </span>
        )}
      </div>

      {result.summary && (
        <p className="text-sm text-[#F5F5F5] leading-relaxed">{result.summary}</p>
      )}

      {hasArtifacts && (
        <div>
          <p className="text-xs text-gray-500 mb-1.5">Artifacts</p>
          <div className="space-y-1">
            {result.artifacts.map((artifact, i) => (
              <div
                key={i}
                className="flex items-center gap-2 p-2 rounded bg-white/[0.03] border border-white/[0.06]"
              >
                <FileText size={12} className="text-blue-400 shrink-0" />
                <span className="text-xs text-[#F5F5F5] truncate">
                  {typeof artifact === 'string' ? artifact : artifact.name || artifact.path || JSON.stringify(artifact)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {hasWarnings && (
        <div>
          <p className="text-xs text-gray-500 mb-1.5">Warnings</p>
          <div className="space-y-1">
            {result.warnings.map((warning, i) => (
              <div
                key={i}
                className="flex items-start gap-2 p-2 rounded bg-yellow-400/5 border border-yellow-400/20"
              >
                <AlertTriangle size={12} className="text-yellow-400 shrink-0 mt-0.5" />
                <span className="text-xs text-yellow-400">{warning}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {hasErrors && (
        <div>
          <p className="text-xs text-gray-500 mb-1.5">Errors</p>
          <div className="space-y-1">
            {result.errors.map((error, i) => (
              <div
                key={i}
                className="flex items-start gap-2 p-2 rounded bg-red-400/5 border border-red-400/20"
              >
                <AlertTriangle size={12} className="text-red-400 shrink-0 mt-0.5" />
                <span className="text-xs text-red-400">{error}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
