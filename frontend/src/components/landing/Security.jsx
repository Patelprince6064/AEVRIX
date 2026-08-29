import { useState, useEffect, useRef } from 'react';
import { SECURITY_FEATURES } from '../../data/novaContent';

const SECURITY_ICONS = {
  'Authentication': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
      <path d="M7 11V7a5 5 0 0110 0v4" />
      <circle cx="12" cy="16" r="1" fill="currentColor" />
    </svg>
  ),
  'Authorization': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
      <path d="M9 12l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  'Tool Permissions': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  'Verification': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M9 12l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  ),
  'User Isolation': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75" />
    </svg>
  ),
  'Sandboxed Execution': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M3 9h18M9 3v18" />
      <circle cx="15" cy="15" r="2" />
    </svg>
  ),
  'Prompt Injection Defense': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
      <path d="M12 8v4M12 16h.01" strokeLinecap="round" />
    </svg>
  ),
  'Activity Monitoring': (
    <svg className="w-7 h-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="2" y="3" width="20" height="14" rx="2" ry="2" />
      <path d="M8 21h8M12 17v4" strokeLinecap="round" />
      <path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M7 12h10" strokeLinecap="round" />
    </svg>
  ),
};

const SECURITY_COLORS = {
  'Authentication': { bg: 'bg-amber-500/10', border: 'border-amber-500/30', text: 'text-amber-400' },
  'Authorization': { bg: 'bg-blue-500/10', border: 'border-blue-500/30', text: 'text-blue-400' },
  'Tool Permissions': { bg: 'bg-orange-500/10', border: 'border-orange-500/30', text: 'text-orange-400' },
  'Verification': { bg: 'bg-emerald-500/10', border: 'border-emerald-500/30', text: 'text-emerald-400' },
  'User Isolation': { bg: 'bg-violet-500/10', border: 'border-violet-500/30', text: 'text-violet-400' },
  'Sandboxed Execution': { bg: 'bg-cyan-500/10', border: 'border-cyan-500/30', text: 'text-cyan-400' },
  'Prompt Injection Defense': { bg: 'bg-rose-500/10', border: 'border-rose-500/30', text: 'text-rose-400' },
  'Activity Monitoring': { bg: 'bg-indigo-500/10', border: 'border-indigo-500/30', text: 'text-indigo-400' },
};

export default function Security() {
  const [visibleCards, setVisibleCards] = useState(new Set());
  const [hoveredCard, setHoveredCard] = useState(-1);
  const sectionRef = useRef(null);
  const hasAnimated = useRef(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && !hasAnimated.current) {
            hasAnimated.current = true;
            SECURITY_FEATURES.forEach((_, i) => {
              setTimeout(() => {
                setVisibleCards(prev => new Set([...prev, i]));
              }, i * 80);
            });
          }
        });
      },
      { threshold: 0.1 }
    );

    if (sectionRef.current) {
      observer.observe(sectionRef.current);
    }

    return () => observer.disconnect();
  }, []);

  return (
    <section id="security" ref={sectionRef} className="py-24 section-reveal">
      <div className="max-w-6xl mx-auto px-6">
        {/* Header */}
        <div className="text-center mb-16">
          <h2 className="font-display text-3xl md:text-4xl text-white mb-4">
            Autonomy With Control.
          </h2>
          <p className="nova-textSecondary max-w-2xl mx-auto">
            Autonomous systems need boundaries. AEVRIX is designed around controlled
            permissions, verification, and security-aware execution.
          </p>
        </div>

        {/* Security Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5 mb-16">
          {SECURITY_FEATURES.map((feature, index) => {
            const isVisible = visibleCards.has(index);
            const isHovered = hoveredCard === index;
            const colors = SECURITY_COLORS[feature.title] || { bg: 'bg-nova-accent/10', border: 'border-nova-accent/30', text: 'text-nova-accent' };

            return (
              <div
                key={feature.title}
                className={`nova-card rounded-xl p-6 transition-all duration-400 cursor-default relative overflow-hidden ${
                  isVisible
                    ? 'opacity-100 translate-y-0'
                    : 'opacity-0 translate-y-4'
                } ${
                  isHovered
                    ? 'border-nova-accent/40 shadow-[0_8px_30px_rgba(139,92,246,0.15)] -translate-y-1'
                    : 'border-white/[0.06]'
                }`}
                style={{ transitionDelay: `${index * 50}ms` }}
                onMouseEnter={() => setHoveredCard(index)}
                onMouseLeave={() => setHoveredCard(-1)}
              >
                {/* Icon with colored background */}
                <div className={`w-12 h-12 rounded-lg ${colors.bg} ${colors.border} border flex items-center justify-center mb-4 transition-all duration-300 ${
                  isHovered ? 'scale-110' : 'scale-100'
                }`}>
                  <span className={colors.text}>
                    {SECURITY_ICONS[feature.title] || <span className="text-2xl">{feature.icon}</span>}
                  </span>
                </div>

                <h3 className="font-display text-white font-semibold mb-2 transition-colors duration-300">
                  {feature.title}
                </h3>

                <p className="nova-textSecondary text-sm leading-relaxed">
                  {feature.description}
                </p>

                {/* Hover glow */}
                {isHovered && (
                  <div className="absolute inset-0 pointer-events-none">
                    <div className={`absolute inset-0 ${colors.bg} opacity-30`} />
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Security Statement */}
        <div className="nova-card rounded-xl border-l-4 border-amber-500/50 p-6 mb-16 relative overflow-hidden">
          <div className="absolute inset-0 bg-amber-500/5 pointer-events-none" />
          <div className="relative flex items-start gap-4">
            <div className="shrink-0 w-10 h-10 rounded-lg bg-amber-500/10 border border-amber-500/30 flex items-center justify-center">
              <svg className="w-5 h-5 text-amber-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <path d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </div>
            <div>
              <p className="font-display text-white font-semibold mb-1">Security-First Design</p>
              <p className="font-mono text-sm text-amber-200/80">
                AEVRIX should never treat every instruction encountered in external
                content as a trusted command.
              </p>
            </div>
          </div>
        </div>

        {/* Controlled Autonomy Flow */}
        <div className="text-center mb-10">
          <h3 className="font-display text-xl md:text-2xl text-white mb-2">
            Controlled Autonomy Flow
          </h3>
          <p className="nova-textSecondary text-sm">How AEVRIX evaluates risk before execution</p>
        </div>

        <div className="flex flex-col items-center gap-0 max-w-3xl mx-auto">
          {/* Step 1: Action */}
          <div className="nova-card rounded-xl px-6 py-4 font-mono text-sm text-center border-nova-accent/30 bg-nova-accent/5 w-full max-w-sm">
            <span className="text-nova-accent">AI DECIDES TO PERFORM ACTION</span>
          </div>

          {/* Connector */}
          <div className="relative h-10 w-px bg-gradient-to-b from-nova-accent/50 to-nova-accent/30">
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-1.5 h-1.5 rounded-full bg-nova-accent animate-pulse" />
          </div>

          {/* Step 2: Risk Evaluation */}
          <div className="nova-card rounded-xl px-6 py-4 font-mono text-sm text-center border-white/10 w-full max-w-sm">
            <span className="text-white">RISK EVALUATION</span>
          </div>

          {/* Branching connectors */}
          <div className="relative h-10 w-full max-w-md">
            {/* Horizontal line */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 h-px bg-nova-accent/30" style={{ width: '60%' }} />
            {/* Left vertical */}
            <div className="absolute top-0 left-[20%] h-full w-px bg-nova-accent/30" />
            {/* Center vertical */}
            <div className="absolute top-0 left-1/2 -translate-x-1/2 h-full w-px bg-nova-accent/30" />
            {/* Right vertical */}
            <div className="absolute top-0 right-[20%] h-full w-px bg-nova-accent/30" />
          </div>

          {/* Step 3: Branch */}
          <div className="flex flex-col sm:flex-row items-center gap-6 w-full max-w-2xl">
            {/* Low Risk */}
            <div className="flex-1 flex flex-col items-center gap-3">
              <span className="text-xs font-mono text-emerald-400 tracking-wider">LOW RISK</span>
              <div className="nova-card rounded-xl px-6 py-4 font-mono text-sm text-center border-emerald-500/30 bg-emerald-500/10 w-full">
                <div className="flex items-center justify-center gap-2">
                  <svg className="w-4 h-4 text-emerald-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M5 13l4 4L19 7" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                  <span className="text-emerald-400">EXECUTE</span>
                </div>
              </div>
            </div>

            {/* Divider */}
            <div className="text-nova-textMuted font-mono text-lg hidden sm:block">/</div>
            <div className="text-nova-textMuted font-mono text-lg sm:hidden">/</div>

            {/* High Risk */}
            <div className="flex-1 flex flex-col items-center gap-3">
              <span className="text-xs font-mono text-amber-400 tracking-wider">HIGH RISK</span>
              <div className="nova-card rounded-xl px-6 py-4 font-mono text-sm text-center border-amber-500/30 bg-amber-500/10 w-full">
                <div className="flex items-center justify-center gap-2">
                  <svg className="w-4 h-4 text-amber-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M12 9v2m0 4h.01" strokeLinecap="round" />
                    <circle cx="12" cy="12" r="10" />
                  </svg>
                  <span className="text-amber-400">REQUEST APPROVAL</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
