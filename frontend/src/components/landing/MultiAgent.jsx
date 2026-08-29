import React from 'react';

export default function MultiAgent() {
  return (
    <section className="py-24 overflow-hidden section-reveal">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Heading */}
        <div className="text-center mb-16">
          <h2 className="font-display text-3xl md:text-4xl text-white mb-4">
            One Goal. Multiple Specialists.
          </h2>
        </div>

        {/* Diagram */}
        <div className="flex flex-col items-center gap-0 relative">
          <style>{`
            @keyframes pulse-flow {
              0%, 100% { opacity: 0.3; }
              50% { opacity: 0.8; }
            }
            .ma-flow-line {
              width: 1px;
              height: 32px;
              background: var(--color-nova-border, rgba(139, 92, 246, 0.3));
              position: relative;
            }
            .ma-flow-line::after {
              content: '';
              position: absolute;
              inset: 0;
              background: linear-gradient(to bottom, transparent, var(--color-nova-border, rgba(139, 92, 246, 0.5)), transparent);
              animation: pulse-flow 3s ease-in-out infinite;
            }
            .ma-branch-line {
              width: 1px;
              height: 24px;
              background: var(--color-nova-border, rgba(139, 92, 246, 0.3));
            }
            .ma-branch-h {
              height: 1px;
              background: var(--color-nova-border, rgba(139, 92, 246, 0.3));
            }
            .ma-node {
              transition: box-shadow 0.3s ease, transform 0.3s ease, border-color 0.3s ease;
            }
            .ma-node:hover {
              transform: translateY(-2px);
              box-shadow: 0 0 24px rgba(139, 92, 246, 0.3), 0 0 8px rgba(139, 92, 246, 0.15);
              border-color: rgba(139, 92, 246, 0.5);
            }
            @media (max-width: 639px) {
              .ma-branch { display: none; }
              .ma-branch-mobile { display: flex !important; }
            }
          `}</style>

          {/* NOVA */}
          <div className="ma-node flex items-center justify-center gap-2 rounded-lg border border-nova-accent/40 bg-nova-accent/10 px-6 py-3">
            <svg className="w-4 h-4 text-nova-accent" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" />
            </svg>
            <span className="font-mono text-sm tracking-wider text-nova-accent font-semibold">AEVRIX</span>
          </div>

          <div className="ma-flow-line hidden sm:block" />
          <div className="sm:hidden h-6" />

          {/* ORCHESTRATOR */}
          <div className="ma-node flex items-center justify-center gap-2 rounded-lg border border-nova-accent/30 bg-white/[0.04] px-5 py-2.5">
            <svg className="w-3.5 h-3.5 text-nova-accent/80" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="3" />
              <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
            </svg>
            <span className="font-mono text-xs tracking-wider text-nova-accent/90 uppercase">Orchestrator</span>
          </div>

          <div className="ma-flow-line hidden sm:block" />
          <div className="sm:hidden h-6" />

          {/* Agent Branch */}
          <div className="hidden sm:flex flex-col items-center">
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="ma-branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '360px', top: 0 }} />
              <div className="absolute left-[calc(50%-180px)] top-0 ma-branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 ma-branch-line" />
              <div className="absolute left-[calc(50%+180px)] top-0 ma-branch-line" />
            </div>
            <div className="flex items-start justify-center gap-10 -mt-2">
              <AgentNode icon={<svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>} label="RESEARCH" sublabel="AGENT" />
              <AgentNode icon={<svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>} label="CODING" sublabel="AGENT" />
              <AgentNode icon={<svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>} label="DATA" sublabel="AGENT" />
            </div>
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="absolute left-[calc(50%-180px)] top-0 ma-branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 ma-branch-line" />
              <div className="absolute left-[calc(50%+180px)] top-0 ma-branch-line" />
              <div className="ma-branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '360px', bottom: 0 }} />
            </div>
          </div>

          {/* Mobile: vertical agents */}
          <div className="ma-branch-mobile hidden flex-col items-center">
            <AgentNode icon={<svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>} label="RESEARCH" sublabel="AGENT" />
            <div className="h-5" />
            <AgentNode icon={<svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>} label="CODING" sublabel="AGENT" />
            <div className="h-5" />
            <AgentNode icon={<svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>} label="DATA" sublabel="AGENT" />
            <div className="h-5" />
          </div>

          {/* VERIFICATION */}
          <div className="ma-node flex items-center justify-center gap-2 rounded-lg border border-green-500/30 bg-green-500/[0.06] px-5 py-2.5">
            <svg className="w-3.5 h-3.5 text-green-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <polyline points="22 4 12 14.01 9 11.01" />
            </svg>
            <span className="font-mono text-xs tracking-wider text-green-400 uppercase">Verification</span>
          </div>
        </div>

        {/* Description */}
        <p className="text-center text-nova-textSecondary text-sm md:text-base mt-14 max-w-xl mx-auto leading-relaxed">
          Instead of forcing one agent to handle every task, AEVRIX can divide complex work into specialized responsibilities.
        </p>

        {/* In Development Badge */}
        <div className="flex justify-center mt-8">
          <span className="inline-flex items-center gap-2 text-[10px] uppercase tracking-[0.2em] text-amber-400/80 border border-amber-400/20 rounded-full px-4 py-1.5 bg-amber-400/[0.04]">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
            In Development
          </span>
        </div>
      </div>
    </section>
  );
}

function AgentNode({ icon, label, sublabel }) {
  return (
    <div className="ma-node flex flex-col items-center gap-1.5 rounded-lg border border-white/[0.08] bg-white/[0.03] px-4 py-3 text-center cursor-default" style={{ minWidth: '110px' }}>
      <div className="text-nova-textMuted">{icon}</div>
      <span className="font-mono text-[10px] tracking-[0.15em] text-white/80 leading-tight">{label}</span>
      <span className="font-mono text-[9px] tracking-[0.12em] text-white/40 uppercase">{sublabel}</span>
    </div>
  );
}
