import { useState, useEffect, useCallback } from "react";

const TASKS = [
  { id: 1, label: "Understanding request", duration: 800 },
  { id: 2, label: "Loading project context", duration: 1000 },
  { id: 3, label: "Creating plan", duration: 1200 },
  { id: 4, label: "Inspecting files", duration: 1400 },
  { id: 5, label: "Analyzing architecture", duration: 1600 },
  { id: 6, label: "Researching alternatives", duration: 1200 },
  { id: 7, label: "Generating recommendations", duration: 1800 },
  { id: 8, label: "Verification", duration: 1000 },
  { id: 9, label: "Report generation", duration: 800 },
];

const PROGRESS_STAGES = [8, 18, 32, 48, 62, 76, 88, 95, 100];

function Spinner() {
  return (
    <svg className="w-3.5 h-3.5 task-spinner text-violet-400" viewBox="0 0 24 24" fill="none">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg className="w-4 h-4 text-emerald-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <path className="check-draw" strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
    </svg>
  );
}

export default function AutonomousDemo() {
  const [currentStep, setCurrentStep] = useState(-1);
  const [completedSteps, setCompletedSteps] = useState(new Set());
  const [progress, setProgress] = useState(0);
  const [taskComplete, setTaskComplete] = useState(false);
  const [isRunning, setIsRunning] = useState(false);

  const runSimulation = useCallback(() => {
    setCurrentStep(-1);
    setCompletedSteps(new Set());
    setProgress(0);
    setTaskComplete(false);
    setIsRunning(true);

    let stepIndex = 0;
    let progressIndex = 0;

    const processStep = () => {
      if (stepIndex >= TASKS.length) {
        setTaskComplete(true);
        setIsRunning(false);
        // Reset after delay
        setTimeout(() => {
          runSimulation();
        }, 6000);
        return;
      }

      // Activate current step
      setCurrentStep(stepIndex);

      // Complete previous step
      if (stepIndex > 0) {
        setCompletedSteps(prev => new Set([...prev, stepIndex - 1]));
      }

      // Update progress
      if (progressIndex < PROGRESS_STAGES.length) {
        setProgress(PROGRESS_STAGES[progressIndex]);
        progressIndex++;
      }

      stepIndex++;
      setTimeout(processStep, TASKS[stepIndex - 1]?.duration || 1000);
    };

    setTimeout(processStep, 600);
  }, []);

  useEffect(() => {
    const timer = setTimeout(runSimulation, 500);
    return () => clearTimeout(timer);
  }, [runSimulation]);

  const getStepStatus = (index) => {
    if (completedSteps.has(index)) return 'done';
    if (index === currentStep && !taskComplete) return 'active';
    if (taskComplete) return 'done';
    return 'pending';
  };

  return (
    <section className="py-24 section-reveal">
      <div className="max-w-3xl mx-auto px-4">
        <h2 className="font-display text-3xl md:text-4xl text-center font-bold mb-14 text-white">
          Autonomous Task Execution
        </h2>

        <div className="nova-card nova-glow p-8 md:p-10 relative overflow-hidden">
          {/* Scanning line effect */}
          {isRunning && (
            <div className="absolute inset-0 pointer-events-none overflow-hidden">
              <div className="scan-line" />
            </div>
          )}

          {/* User prompt */}
          <div className="mb-8 pb-5 border-b border-white/10">
            <p className="text-xs uppercase tracking-widest text-neutral-500 mb-2">
              User Prompt
            </p>
            <p className="font-mono text-sm md:text-base text-neutral-200 leading-relaxed">
              &quot;Analyze my project and create a technical improvement
              report.&quot;
            </p>
          </div>

          {/* Checklist */}
          <div className="space-y-3 mb-8">
            {TASKS.map((task, i) => {
              const status = getStepStatus(i);

              return (
                <div
                  key={task.id}
                  className={`flex items-center gap-3 font-mono text-sm transition-all duration-500 ${
                    status !== 'pending'
                      ? 'opacity-100 translate-x-0'
                      : 'opacity-0 -translate-x-3'
                  }`}
                >
                  {status === 'done' && <CheckIcon />}
                  {status === 'active' && <Spinner />}
                  {status === 'pending' && (
                    <span className="w-2.5 h-2.5 rounded-full border border-neutral-600 shrink-0" />
                  )}
                  <span
                    className={`transition-colors duration-300 ${
                      status === 'done'
                        ? 'text-neutral-300'
                        : status === 'active'
                        ? 'text-violet-300 font-medium'
                        : 'text-neutral-500'
                    }`}
                  >
                    {task.label}
                  </span>
                  {status === 'active' && (
                    <span className="ml-auto text-[10px] text-violet-400 streaming-cursor" />
                  )}
                  {status === 'done' && !completedSteps.has(i) && (
                    <span className="ml-auto text-[10px] text-emerald-400 font-mono">done</span>
                  )}
                </div>
              );
            })}
          </div>

          {/* Metadata divider */}
          <div className="border-t border-white/10 pt-6 space-y-4">
            {/* Task ID */}
            <div className="flex items-center justify-between font-mono text-xs md:text-sm">
              <span className="text-neutral-500">Task ID</span>
              <span className="text-neutral-300 tracking-wider">AEVRIX-7F29A</span>
            </div>

            {/* Status */}
            <div className="flex items-center justify-between font-mono text-xs md:text-sm">
              <span className="text-neutral-500">Status</span>
              {taskComplete ? (
                <span className="flex items-center gap-2 text-emerald-400">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.7)]" />
                  COMPLETED
                </span>
              ) : (
                <span className="flex items-center gap-2 text-emerald-400">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shadow-[0_0_6px_rgba(52,211,153,0.7)]" />
                  RUNNING
                </span>
              )}
            </div>

            {/* Progress */}
            <div className="space-y-2">
              <div className="flex items-center justify-between font-mono text-xs md:text-sm">
                <span className="text-neutral-500">Progress</span>
                <span className={`font-semibold ${taskComplete ? 'text-emerald-400' : 'text-neutral-300'}`}>
                  {taskComplete ? '100' : progress}%
                </span>
              </div>
              <div className="w-full h-2 rounded-full bg-neutral-800 overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-700 ease-out ${
                    taskComplete
                      ? 'bg-gradient-to-r from-emerald-500 to-emerald-400'
                      : 'bg-gradient-to-r from-violet-500 to-violet-400'
                  }`}
                  style={{ width: `${taskComplete ? 100 : progress}%` }}
                />
              </div>
            </div>

            {/* Completion message */}
            {taskComplete && (
              <div className="mt-4 p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-center">
                <p className="text-emerald-400 font-mono text-sm font-medium">
                  ✓ TASK COMPLETED
                </p>
                <p className="text-emerald-300/70 text-xs mt-1">
                  Technical Improvement Report Ready
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
