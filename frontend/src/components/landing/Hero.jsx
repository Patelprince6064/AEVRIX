import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { Terminal, Check, Circle, ChevronRight } from 'lucide-react';

const TASK_STEPS = [
  { label: 'Understanding objective', duration: 1200 },
  { label: 'Creating execution plan', duration: 1000 },
  { label: 'Inspecting project', duration: 1400 },
  { label: 'Analyzing architecture', duration: 1600 },
  { label: 'Running verification', duration: 1200 },
];

const AGENT_STEPS = [
  { name: 'Research Agent', icon: '🔎', activateAt: 0 },
  { name: 'Code Agent', icon: '💻', activateAt: 1 },
  { name: 'Verification Agent', icon: '🛡️', activateAt: 3 },
];

const PROGRESS_STAGES = [12, 28, 43, 61, 72, 87, 100];
const STATUS_TAGS = ['Autonomous AI', 'Tool Enabled', 'Multi-Step Reasoning', 'Verification'];
const PIPELINE_STAGES = ['GOAL', 'PLAN', 'ACT', 'VERIFY', 'COMPLETE'];

function Spinner() {
  return (
    <svg className="w-4 h-4 task-spinner text-nova-accent" viewBox="0 0 24 24" fill="none">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg className="w-4 h-4 text-nova-success" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
      <path className="check-draw" strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
    </svg>
  );
}

export default function Hero() {
  const [heroLoaded, setHeroLoaded] = useState(false);
  const [currentTaskStep, setCurrentTaskStep] = useState(-1);
  const [completedSteps, setCompletedSteps] = useState(new Set());
  const [activeAgent, setActiveAgent] = useState(-1);
  const [completedAgents, setCompletedAgents] = useState(new Set());
  const [progress, setProgress] = useState(0);
  const [taskComplete, setTaskComplete] = useState(false);
  const [activePipelineStage, setActivePipelineStage] = useState(0);
  const [showStatus, setShowStatus] = useState(false);

  // Hero load animation
  useEffect(() => {
    const timer = setTimeout(() => setHeroLoaded(true), 100);
    return () => clearTimeout(timer);
  }, []);

  // Status tags reveal
  useEffect(() => {
    const timer = setTimeout(() => setShowStatus(true), 800);
    return () => clearTimeout(timer);
  }, []);

  // Task execution simulation
  const runTaskSimulation = useCallback(() => {
    setCurrentTaskStep(-1);
    setCompletedSteps(new Set());
    setActiveAgent(-1);
    setCompletedAgents(new Set());
    setProgress(0);
    setTaskComplete(false);

    let stepIndex = 0;
    let agentIndex = 0;
    let progressIndex = 0;

    const processStep = () => {
      if (stepIndex >= TASK_STEPS.length) {
        setTaskComplete(true);
        // Reset after delay
        setTimeout(() => {
          runTaskSimulation();
        }, 5000);
        return;
      }

      // Activate current step
      setCurrentTaskStep(stepIndex);

      // Activate agent if needed
      const agentToActivate = AGENT_STEPS.find(a => a.activateAt === stepIndex);
      if (agentToActivate) {
        setActiveAgent(AGENT_STEPS.indexOf(agentToActivate));
      }

      // Complete previous step
      if (stepIndex > 0) {
        setCompletedSteps(prev => new Set([...prev, stepIndex - 1]));
        // Complete agent if needed
        const prevAgent = AGENT_STEPS.find(a => a.activateAt === stepIndex - 1);
        if (prevAgent) {
          setCompletedAgents(prev => new Set([...prev, AGENT_STEPS.indexOf(prevAgent)]));
        }
      }

      // Update progress
      if (progressIndex < PROGRESS_STAGES.length) {
        setProgress(PROGRESS_STAGES[progressIndex]);
        progressIndex++;
      }

      stepIndex++;
      setTimeout(processStep, TASK_STEPS[stepIndex - 1]?.duration || 1200);
    };

    setTimeout(processStep, 800);
  }, []);

  // Start task simulation after hero loads
  useEffect(() => {
    if (heroLoaded) {
      const timer = setTimeout(runTaskSimulation, 1000);
      return () => clearTimeout(timer);
    }
  }, [heroLoaded, runTaskSimulation]);

  // Pipeline stage animation
  useEffect(() => {
    const interval = setInterval(() => {
      setActivePipelineStage(prev => (prev + 1) % PIPELINE_STAGES.length);
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  const getStepStatus = (index) => {
    if (completedSteps.has(index)) return 'done';
    if (index === currentTaskStep && !taskComplete) return 'active';
    if (taskComplete) return 'done';
    return 'pending';
  };

  const getAgentStatus = (index) => {
    if (completedAgents.has(index)) return 'done';
    if (index === activeAgent && !taskComplete) return 'active';
    if (taskComplete) return 'done';
    return 'idle';
  };

  return (
    <section
      id="hero"
      className="relative min-h-screen flex items-center overflow-hidden nova-grid-bg-animated"
    >
      {/* Ambient glow */}
      <div className="absolute inset-0 nova-radial-glow pointer-events-none" />

      {/* Floating particles */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        {[...Array(6)].map((_, i) => (
          <div
            key={i}
            className="absolute w-1 h-1 rounded-full bg-nova-accent/30 float-particle"
            style={{
              left: `${15 + i * 15}%`,
              top: `${20 + (i % 3) * 25}%`,
              animationDelay: `${i * 1.5}s`,
              animationDuration: `${6 + i * 2}s`,
            }}
          />
        ))}
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 py-24 w-full">
        <div className="grid lg:grid-cols-2 gap-16 items-center">
          {/* LEFT COLUMN */}
          <div className="space-y-8">
            {/* Badge */}
            <div
              className={`hero-load-hidden ${heroLoaded ? 'hero-load-visible' : ''}`}
              style={{ transitionDelay: '0.1s' }}
            >
              <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-mono tracking-wider text-nova-accent border border-nova-accent/30 bg-nova-accent/5">
                <span className="w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" />
                AUTONOMOUS AI AGENT
              </span>
            </div>

            {/* Headline */}
            <h1
              className={`font-display font-bold text-5xl md:text-6xl lg:text-7xl leading-[1.08] tracking-tight hero-load-hidden ${heroLoaded ? 'hero-load-visible' : ''}`}
              style={{ transitionDelay: '0.25s' }}
            >
              AI That Doesn't Just Answer.
              <br />
              <span className="nova-accent-text">It Gets Things Done.</span>
            </h1>

            {/* Description */}
            <p
              className={`text-nova-textSecondary text-lg md:text-xl max-w-xl leading-relaxed hero-load-hidden ${heroLoaded ? 'hero-load-visible' : ''}`}
              style={{ transitionDelay: '0.4s' }}
            >
              AEVRIX is an autonomous AI agent platform that understands objectives,
              creates plans, uses tools, coordinates intelligent workflows,
              verifies results, and delivers completed work.
            </p>

            {/* CTA Buttons */}
            <div
              className={`flex flex-wrap items-center gap-4 hero-load-hidden ${heroLoaded ? 'hero-load-visible' : ''}`}
              style={{ transitionDelay: '0.55s' }}
            >
              <Link
                to="/agent"
                className="btn-nova-primary inline-flex items-center gap-2 px-7 py-3.5 text-sm font-semibold bg-nova-accent text-white rounded-xl"
              >
                Launch AEVRIX
                <ChevronRight className="w-4 h-4 arrow-animate" />
              </Link>
              <a
                href="#capabilities"
                className="inline-flex items-center gap-2 px-7 py-3.5 text-sm font-semibold border border-nova-border hover:border-nova-accent/40 text-nova-textSecondary hover:text-nova-text rounded-xl transition-all duration-300 hover:bg-white/[0.03]"
              >
                Explore Capabilities
                <span className="text-xs opacity-60">↓</span>
              </a>
            </div>

            {/* Status Tags */}
            {showStatus && (
              <div className="flex flex-wrap gap-3 pt-2">
                {STATUS_TAGS.map((tag, i) => (
                  <span
                    key={tag}
                    className="nova-card px-4 py-2 text-xs font-mono tracking-wide text-nova-textSecondary rounded-lg flex items-center gap-1.5 opacity-0 animate-fade-in-up"
                    style={{ animationDelay: `${0.8 + i * 0.1}s` }}
                  >
                    <span className="text-nova-accent text-[10px]">✦</span>
                    {tag}
                  </span>
                ))}
              </div>
            )}

            {/* Goal Pipeline Strip */}
            <div
              className={`hero-load-hidden ${heroLoaded ? 'hero-load-visible' : ''}`}
              style={{ transitionDelay: '1.2s' }}
            >
              <div className="flex items-center gap-2 flex-wrap">
                {PIPELINE_STAGES.map((stage, i) => (
                  <React.Fragment key={stage}>
                    <span
                      className={`px-3 py-1.5 rounded-md text-[10px] font-mono tracking-widest transition-all duration-500 ${
                        i === activePipelineStage
                          ? 'bg-nova-accent/20 text-nova-accent border border-nova-accent/40 pipeline-active'
                          : i < activePipelineStage
                          ? 'bg-nova-success/10 text-nova-success border border-nova-success/30'
                          : 'bg-white/[0.03] text-nova-textMuted border border-white/[0.06]'
                      }`}
                    >
                      {i < activePipelineStage ? '✓' : i === activePipelineStage ? '●' : '○'} {stage}
                    </span>
                    {i < PIPELINE_STAGES.length - 1 && (
                      <span className="text-nova-textMuted text-xs select-none">→</span>
                    )}
                  </React.Fragment>
                ))}
              </div>
            </div>
          </div>

          {/* RIGHT COLUMN — Terminal Preview */}
          <div className="relative flex justify-center lg:justify-end">
            {/* Radial glow behind panel */}
            <div className="absolute inset-0 -m-10 bg-nova-accent/5 rounded-full blur-[80px] pointer-events-none" />

            <div
              className={`w-full max-w-lg hero-load-hidden ${heroLoaded ? 'hero-load-visible' : ''}`}
              style={{ transitionDelay: '0.6s' }}
            >
              <div className="nova-card nova-glow rounded-2xl overflow-hidden border border-white/[0.06]">
                {/* Header bar */}
                <div className="flex items-center justify-between px-5 py-3 border-b border-white/[0.06]">
                  <div className="flex items-center gap-2">
                    <img src="/logo.png?v=2" alt="AEVRIX Logo" className="w-5 h-5" />
                    <span className="font-mono text-xs text-nova-text font-semibold tracking-wide">
                      AEVRIX
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-nova-success animate-pulse" />
                    <span className="font-mono text-[11px] text-nova-success tracking-wide">
                      ONLINE
                    </span>
                  </div>
                </div>

                {/* Terminal body */}
                <div className="p-5 space-y-5 font-mono text-sm">
                  {/* User message */}
                  <div className="flex gap-3">
                    <span className="text-nova-textMuted select-none">&gt;</span>
                    <span className="text-nova-textSecondary leading-relaxed">
                      Analyze my project and find performance issues.
                    </span>
                  </div>

                  <div className="border-t border-dashed border-white/[0.06]" />

                  {/* TASK EXECUTION */}
                  <div>
                    <p className="text-[10px] uppercase tracking-[0.2em] text-nova-accent font-bold mb-3">
                      Task Execution
                    </p>
                    <div className="space-y-2.5">
                      {TASK_STEPS.map((item, i) => {
                        const status = getStepStatus(i);
                        return (
                          <div
                            key={i}
                            className={`flex items-center gap-3 transition-all duration-500 ${
                              status !== 'pending'
                                ? 'opacity-100 translate-x-0'
                                : 'opacity-0 -translate-x-3'
                            }`}
                          >
                            {status === 'done' && <CheckIcon />}
                            {status === 'active' && <Spinner />}
                            {status === 'pending' && (
                              <Circle className="w-4 h-4 text-nova-textMuted shrink-0" />
                            )}
                            <span
                              className={`text-sm transition-colors duration-300 ${
                                status === 'done'
                                  ? 'text-nova-textSecondary'
                                  : status === 'active'
                                  ? 'text-nova-text font-medium'
                                  : 'text-nova-textMuted'
                              }`}
                            >
                              {item.label}
                            </span>
                            {status === 'active' && (
                              <span className="text-[10px] text-nova-accent ml-auto streaming-cursor" />
                            )}
                            {status === 'done' && !completedSteps.has(i) && (
                              <span className="text-[10px] text-nova-success ml-auto">done</span>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* AGENT ACTIVITY */}
                  <div>
                    <p className="text-[10px] uppercase tracking-[0.2em] text-nova-accent font-bold mb-3">
                      Agent Activity
                    </p>
                    <div className="space-y-2.5">
                      {AGENT_STEPS.map((agent, i) => {
                        const status = getAgentStatus(i);
                        return (
                          <div
                            key={i}
                            className={`flex items-center gap-3 transition-all duration-500 ${
                              status !== 'idle'
                                ? 'opacity-100 translate-x-0'
                                : 'opacity-0 -translate-x-3'
                            }`}
                          >
                            <span className="text-sm">{agent.icon}</span>
                            <span
                              className={`text-sm transition-colors duration-300 ${
                                status === 'done'
                                  ? 'text-nova-textSecondary'
                                  : status === 'active'
                                  ? 'text-nova-text font-medium'
                                  : 'text-nova-textMuted'
                              }`}
                            >
                              {agent.name}
                            </span>
                            {status === 'active' && (
                              <span className="ml-auto flex items-center gap-2">
                                <span className="text-[10px] text-nova-accent font-mono">ACTIVE</span>
                                <span className="flex gap-1">
                                  <span className="w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" />
                                  <span className="w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" style={{ animationDelay: '0.2s' }} />
                                  <span className="w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" style={{ animationDelay: '0.4s' }} />
                                </span>
                              </span>
                            )}
                            {status === 'done' && (
                              <Check className="w-4 h-4 text-nova-success ml-auto shrink-0" />
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Progress bar */}
                  <div className="pt-2">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[10px] uppercase tracking-[0.2em] text-nova-textMuted font-bold">
                        {taskComplete ? (
                          <span className="text-nova-success">✓ TASK COMPLETED</span>
                        ) : (
                          'Execution'
                        )}
                      </span>
                      <span className={`text-[11px] font-semibold ${taskComplete ? 'text-nova-success' : 'text-nova-accent'}`}>
                        {taskComplete ? '100%' : `${progress}%`}
                      </span>
                    </div>
                    <div className="w-full h-1.5 bg-white/[0.06] rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-700 ease-out ${
                          taskComplete
                            ? 'bg-gradient-to-r from-nova-success to-nova-success'
                            : 'bg-gradient-to-r from-nova-accent to-nova-accentDeep'
                        }`}
                        style={{ width: `${taskComplete ? 100 : progress}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
