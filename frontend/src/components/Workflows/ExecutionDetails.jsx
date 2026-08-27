import React, { useState, useEffect } from 'react';
import { ArrowLeft, CheckCircle, XCircle, Clock, Loader2, AlertTriangle, ChevronDown, ChevronRight } from 'lucide-react';

const STEP_STATUS = {
  completed: { icon: CheckCircle, color: 'text-green-400', label: 'Completed' },
  running:   { icon: Loader2,     color: 'text-blue-400',  label: 'Running' },
  failed:    { icon: XCircle,     color: 'text-red-400',   label: 'Failed' },
  pending:   { icon: Clock,       color: 'text-gray-500',  label: 'Pending' },
  skipped:   { icon: AlertTriangle, color: 'text-yellow-400', label: 'Skipped' },
};

function StepTimeline({ step, index, isLast }) {
  const [expanded, setExpanded] = useState(false);
  const status = step.status || 'pending';
  const cfg = STEP_STATUS[status] || STEP_STATUS.pending;
  const StepIcon = cfg.icon;

  return (
    <div className="flex gap-4">
      <div className="flex flex-col items-center">
        <div className={`w-8 h-8 rounded-full flex items-center justify-center border-2 ${
          status === 'completed' ? 'border-green-500 bg-green-900/40' :
          status === 'running'   ? 'border-blue-500 bg-blue-900/40' :
          status === 'failed'    ? 'border-red-500 bg-red-900/40' :
          status === 'skipped'   ? 'border-yellow-500 bg-yellow-900/40' :
          'border-gray-600 bg-gray-800'
        }`}>
          <StepIcon size={14} className={`${cfg.color} ${status === 'running' ? 'animate-spin' : ''}`} />
        </div>
        {!isLast && <div className="w-px flex-1 bg-gray-700 my-1" />}
      </div>

      <div className="flex-1 pb-4">
        <button
          onClick={() => setExpanded(!expanded)}
          className="flex items-center gap-2 w-full text-left group"
        >
          <span className="text-sm text-gray-500">Step {index + 1}</span>
          <span className={`text-sm font-medium ${cfg.color}`}>{cfg.label}</span>
          {step.agent_type && (
            <span className="text-xs text-gray-500 bg-gray-800 px-2 py-0.5 rounded">
              {step.agent_type}
            </span>
          )}
          {step.duration_ms != null && (
            <span className="text-xs text-gray-500 ml-auto">
              {step.duration_ms < 1000 ? `${step.duration_ms}ms` : `${(step.duration_ms / 1000).toFixed(1)}s`}
            </span>
          )}
          <span className="text-gray-600 group-hover:text-gray-400">
            {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </span>
        </button>

        {expanded && (
          <div className="mt-2 ml-1 space-y-2">
            {step.task_description && (
              <div className="text-sm text-gray-300 bg-gray-800/50 rounded p-2">
                {step.task_description}
              </div>
            )}
            {step.error_message && (
              <div className="text-sm text-red-400 bg-red-900/20 rounded p-2 border border-red-800/50">
                {step.error_message}
              </div>
            )}
            {step.result && (
              <div className="text-sm text-gray-300 bg-gray-800/50 rounded p-2 max-h-40 overflow-y-auto">
                <pre className="whitespace-pre-wrap text-xs">{typeof step.result === 'string' ? step.result : JSON.stringify(step.result, null, 2)}</pre>
              </div>
            )}
            <div className="flex gap-4 text-xs text-gray-500">
              {step.started_at && <span>Started: {new Date(step.started_at).toLocaleString()}</span>}
              {step.completed_at && <span>Completed: {new Date(step.completed_at).toLocaleString()}</span>}
              {step.retries != null && step.retries > 0 && (
                <span className="text-yellow-500">Retries: {step.retries}</span>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function ExecutionDetails({ execution, workflow, onBack }) {
  const [details, setDetails] = useState(execution);
  const [loading, setLoading] = useState(false);

  const status = details.status || 'pending';
  const cfg = STEP_STATUS[status] || STEP_STATUS.pending;
  const StatusIcon = cfg.icon;

  const formatDuration = (ms) => {
    if (!ms) return '-';
    if (ms < 1000) return `${ms}ms`;
    if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
    return `${Math.floor(ms / 60000)}m ${Math.floor((ms % 60000) / 1000)}s`;
  };

  const steps = details.steps || [];
  const completedSteps = steps.filter(s => s.status === 'completed').length;
  const failedSteps = steps.filter(s => s.status === 'failed').length;

  return (
    <div className="p-6">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={onBack} className="text-gray-400 hover:text-white">
          <ArrowLeft size={20} />
        </button>
        <div>
          <h2 className="text-xl font-bold text-white">Execution Details</h2>
          <p className="text-sm text-gray-400">{workflow?.name || 'Workflow'}</p>
        </div>
      </div>

      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700 mb-6">
        <div className="flex items-center gap-3 mb-3">
          <StatusIcon size={20} className={`${cfg.color} ${status === 'running' ? 'animate-spin' : ''}`} />
          <span className={`text-lg font-semibold ${cfg.color}`}>{cfg.label}</span>
          <span className="text-sm text-gray-500">ID: {details.id ? `#${details.id.slice(-8)}` : '-'}</span>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-gray-500 block">Trigger</span>
            <span className="text-white">{details.trigger_type || 'manual'}</span>
          </div>
          <div>
            <span className="text-gray-500 block">Duration</span>
            <span className="text-white">{formatDuration(details.duration_ms)}</span>
          </div>
          <div>
            <span className="text-gray-500 block">Started</span>
            <span className="text-white">{details.started_at ? new Date(details.started_at).toLocaleString() : '-'}</span>
          </div>
          <div>
            <span className="text-gray-500 block">Completed</span>
            <span className="text-white">{details.completed_at ? new Date(details.completed_at).toLocaleString() : '-'}</span>
          </div>
        </div>

        <div className="flex gap-4 mt-3 text-sm">
          <span className="text-green-400">{completedSteps} completed</span>
          {failedSteps > 0 && <span className="text-red-400">{failedSteps} failed</span>}
          <span className="text-gray-500">{steps.length} total steps</span>
        </div>

        {details.error_message && (
          <div className="mt-3 p-3 bg-red-900/20 border border-red-800/50 rounded text-sm text-red-400">
            {details.error_message}
          </div>
        )}
      </div>

      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-sm font-medium text-gray-300 mb-4">Step Timeline</h3>
        {steps.length === 0 ? (
          <p className="text-gray-500 text-sm text-center py-4">No step data available</p>
        ) : (
          <div>
            {steps.map((step, i) => (
              <StepTimeline
                key={step.step_id || i}
                step={step}
                index={i}
                isLast={i === steps.length - 1}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
