import React, { useState } from 'react';
import {
  BrainCircuit,
  CheckCircle2,
  CircleDot,
  Clock,
  ChevronDown,
  ChevronUp,
  XCircle,
  AlertTriangle,
  Layers,
  StopCircle,
} from 'lucide-react';

export function AgentActivityPanel({
  activity,
  isStreaming = false,
  onCancelTask = null,
}) {
  const [isExpanded, setIsExpanded] = useState(true);

  if (!activity || (!activity.plan && !activity.steps?.length && !activity.status)) {
    return null;
  }

  const {
    taskId,
    status = 'executing',
    plan = null,
    currentStep = 0,
    steps = [],
    observations = [],
    error = null,
  } = activity;

  const planSteps = plan?.steps || steps || [];
  const isFinished = ['completed', 'failed', 'cancelled', 'max_iterations'].includes(status);

  return (
    <div className="my-3 border border-white/[0.15] bg-black/90 text-gray-200 font-mono text-xs overflow-hidden">
      {/* Header Bar */}
      <div className="flex items-center justify-between px-3 py-2 bg-white/[0.04] border-b border-white/[0.1] select-none">
        <div className="flex items-center gap-2.5">
          <BrainCircuit className={`w-3.5 h-3.5 ${isStreaming && !isFinished ? 'text-white animate-pulse' : 'text-gray-400'}`} />
          <span className="font-semibold tracking-wider uppercase text-[11px] text-gray-200">
            Agent Execution Plan
          </span>
          <span className={`px-1.5 py-0.5 text-[9px] uppercase tracking-widest border ${
            status === 'completed'
              ? 'border-green-500/50 text-green-400 bg-green-950/20'
              : status === 'failed' || status === 'max_iterations'
              ? 'border-red-500/50 text-red-400 bg-red-950/20'
              : status === 'cancelled'
              ? 'border-amber-500/50 text-amber-400 bg-amber-950/20'
              : 'border-white/30 text-white bg-white/10 animate-pulse'
          }`}>
            {status}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {isStreaming && !isFinished && onCancelTask && taskId && (
            <button
              onClick={() => onCancelTask(taskId)}
              className="flex items-center gap-1 px-2 py-0.5 border border-red-500/50 text-red-300 hover:bg-red-950/40 text-[10px] uppercase transition-colors"
              title="Cancel running agent task"
            >
              <StopCircle className="w-3 h-3" />
              <span>Cancel</span>
            </button>
          )}

          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="p-1 text-gray-400 hover:text-white transition-colors"
            title={isExpanded ? 'Collapse plan' : 'Expand plan'}
          >
            {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="p-3 space-y-2.5 bg-black/60">
          {/* Plan Steps list */}
          {planSteps.length > 0 && (
            <div className="space-y-1.5">
              <div className="flex items-center gap-1.5 text-[10px] text-gray-400 uppercase tracking-widest mb-1">
                <Layers className="w-3 h-3" />
                <span>Planned Steps ({planSteps.filter(s => s.status === 'completed').length}/{planSteps.length})</span>
              </div>

              {planSteps.map((step, idx) => {
                const isStepCompleted = step.status === 'completed';
                const isStepActive = step.status === 'in_progress' || (isStreaming && step.id === currentStep && !isStepCompleted);
                const isStepFailed = step.status === 'failed';

                return (
                  <div
                    key={step.id || idx}
                    className={`flex items-start gap-2.5 px-2.5 py-1.5 border transition-all ${
                      isStepCompleted
                        ? 'border-white/[0.08] bg-white/[0.02] text-gray-400'
                        : isStepActive
                        ? 'border-white/40 bg-white/[0.07] text-white shadow-sm'
                        : isStepFailed
                        ? 'border-red-900/60 bg-red-950/20 text-red-300'
                        : 'border-white/[0.05] bg-transparent text-gray-400'
                    }`}
                  >
                    <div className="pt-0.5 shrink-0">
                      {isStepCompleted ? (
                        <CheckCircle2 className="w-3.5 h-3.5 text-gray-300" />
                      ) : isStepActive ? (
                        <CircleDot className="w-3.5 h-3.5 text-white animate-spin" />
                      ) : isStepFailed ? (
                        <XCircle className="w-3.5 h-3.5 text-red-400" />
                      ) : (
                        <Clock className="w-3.5 h-3.5 text-gray-400" />
                      )}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between gap-2">
                        <span className={`text-[11px] leading-snug ${isStepActive ? 'font-medium text-white' : ''}`}>
                          {step.id ? `${step.id}. ` : ''}{step.description}
                        </span>
                        {step.tool_name && (
                          <span className="shrink-0 px-1.5 py-0.2 border border-white/20 text-[9px] text-gray-400 uppercase">
                            {step.tool_name}
                          </span>
                        )}
                      </div>

                      {step.result && (
                        <div className="mt-1 text-[10px] text-gray-400 truncate">
                          ↳ Result: <span className="text-gray-300">{typeof step.result === 'object' ? JSON.stringify(step.result) : String(step.result)}</span>
                        </div>
                      )}
                      {step.error && (
                        <div className="mt-1 text-[10px] text-red-400">
                          ↳ Error: {step.error}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {/* Observations feed if any */}
          {observations.length > 0 && (
            <div className="pt-2 border-t border-white/[0.08]">
              <div className="text-[10px] text-gray-400 uppercase tracking-widest mb-1.5">
                Recent Step Observations
              </div>
              <div className="space-y-1">
                  {observations.slice(-3).map((obs, i) => {
                    let obsSummary = 'Observation logged';
                    if (obs.output) {
                      if (typeof obs.output === 'object') {
                        obsSummary = obs.output.content
                          ? (typeof obs.output.content === 'string' ? obs.output.content.slice(0, 100) : JSON.stringify(obs.output.content).slice(0, 100))
                          : JSON.stringify(obs.output).slice(0, 100);
                      } else {
                        obsSummary = String(obs.output).slice(0, 100);
                      }
                    } else if (obs.error) {
                      obsSummary = typeof obs.error === 'object' ? JSON.stringify(obs.error) : String(obs.error);
                    }

                    return (
                      <div
                        key={obs.id || i}
                        className="px-2 py-1 bg-white/[0.02] border border-white/[0.06] text-[10px] text-gray-400 flex items-center justify-between gap-2"
                      >
                        <span className="truncate">
                          Step {obs.step_number || i + 1}: {obs.tool_name ? `[${obs.tool_name}] ` : ''}{obsSummary}
                        </span>
                        <span className={`shrink-0 text-[9px] uppercase ${obs.success !== false ? 'text-green-400' : 'text-red-400'}`}>
                          {obs.success !== false ? '✓ OK' : '✗ ERR'}
                        </span>
                      </div>
                    );
                  })}
              </div>
            </div>
          )}

          {/* Error notice if failed */}
          {error && (
            <div className="flex items-center gap-2 p-2 bg-red-950/30 border border-red-800 text-red-300 text-[11px]">
              <AlertTriangle className="w-3.5 h-3.5 text-red-400 shrink-0" />
              <span>{typeof error === 'object' ? error.message || JSON.stringify(error) : error}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
