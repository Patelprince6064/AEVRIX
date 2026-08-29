import React, { useState, useEffect, useRef } from 'react';

const ARCH_NODES = [
  { id: 'user', label: 'USER', accent: false },
  { id: 'nova-ui', label: 'AEVRIX UI', accent: true },
  { id: 'api', label: 'API / GATEWAY', accent: false },
  { id: 'auth', label: 'AUTHENTICATION / SECURITY', accent: false },
  { id: 'context', label: 'CONTEXT MANAGEMENT', accent: true },
  { id: 'planner', label: 'PLANNER', accent: true },
  { id: 'orchestrator', label: 'ORCHESTRATOR', accent: true },
  { id: 'tools', label: 'TOOLS', accent: true },
  { id: 'verification', label: 'VERIFICATION', accent: true },
  { id: 'pass', label: 'PASS', accent: false },
  { id: 'fail', label: 'FAIL', accent: false },
  { id: 'replan', label: 'REPLAN', accent: false },
  { id: 'result', label: 'RESULT', accent: true },
];

const BRANCH_GROUPS = [
  { parent: 'context', nodes: ['MEMORY', 'RAG'] },
  { parent: 'orchestrator', nodes: ['RESEARCH AGENT', 'CODING AGENT', 'DATA AGENT'] },
  { parent: 'tools', nodes: ['SEARCH', 'PYTHON', 'BROWSER'] },
  { parent: 'verification', nodes: ['PASS', 'FAIL → REPLAN'] },
];

export default function Architecture() {
  const [activeNode, setActiveNode] = useState(-1);
  const [visibleNodes, setVisibleNodes] = useState(new Set());
  const sectionRef = useRef(null);
  const hasAnimated = useRef(false);

  // Animate nodes sequentially on scroll into view
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && !hasAnimated.current) {
            hasAnimated.current = true;
            // Sequential node activation
            ARCH_NODES.forEach((_, i) => {
              setTimeout(() => {
                setVisibleNodes(prev => new Set([...prev, i]));
                setActiveNode(i);
              }, i * 200);
            });
            // Reset active node after sequence
            setTimeout(() => {
              setActiveNode(-1);
              // Start cycling
              let cycleIndex = 0;
              const cycleInterval = setInterval(() => {
                setActiveNode(cycleIndex % ARCH_NODES.length);
                cycleIndex++;
              }, 1500);
              // Store interval for cleanup
              return () => clearInterval(cycleInterval);
            }, ARCH_NODES.length * 200 + 1000);
          }
        });
      },
      { threshold: 0.2 }
    );

    if (sectionRef.current) {
      observer.observe(sectionRef.current);
    }

    return () => observer.disconnect();
  }, []);

  return (
    <section id="architecture" ref={sectionRef} className="relative py-24 overflow-hidden">
      {/* Background glow */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-nova-radial-glow opacity-20 blur-3xl" />
      </div>

      <div className="relative max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Heading */}
        <div className="text-center mb-16 section-reveal">
          <h2 className="font-display text-3xl md:text-4xl text-white mb-4">
            Inside AEVRIX
          </h2>
          <p className="text-white/50 max-w-xl mx-auto">
            A modular, multi-agent architecture designed for reliability and depth.
          </p>
        </div>

        {/* Architecture Diagram */}
        <div className="section-reveal flex flex-col items-center gap-0 relative">
          {/* Flow line styles */}
          <style>{`
            @keyframes pulse-flow {
              0%, 100% { opacity: 0.3; }
              50% { opacity: 0.8; }
            }
            @keyframes node-glow {
              0%, 100% { box-shadow: 0 0 8px rgba(139, 92, 246, 0.1); }
              50% { box-shadow: 0 0 20px rgba(139, 92, 246, 0.25); }
            }
            @keyframes data-particle {
              0% { top: 0%; opacity: 0; }
              10% { opacity: 1; }
              90% { opacity: 1; }
              100% { top: 100%; opacity: 0; }
            }
            .flow-line {
              width: 1px;
              height: 32px;
              background: var(--color-nova-border, rgba(139, 92, 246, 0.3));
              position: relative;
              overflow: hidden;
            }
            .flow-line::after {
              content: '';
              position: absolute;
              inset: 0;
              background: linear-gradient(to bottom, transparent, var(--color-nova-border, rgba(139, 92, 246, 0.5)), transparent);
              animation: pulse-flow 3s ease-in-out infinite;
            }
            .flow-line .particle {
              position: absolute;
              left: -2px;
              width: 5px;
              height: 5px;
              border-radius: 50%;
              background: #8B5CF6;
              box-shadow: 0 0 8px rgba(139, 92, 246, 0.8);
              animation: data-particle 2.5s ease-in-out infinite;
            }
            .arch-node {
              transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1);
            }
            .arch-node:hover {
              transform: translateY(-2px);
              box-shadow: 0 0 24px rgba(139, 92, 246, 0.3), 0 0 8px rgba(139, 92, 246, 0.15);
            }
            .arch-node.active {
              box-shadow: 0 0 20px rgba(139, 92, 246, 0.4);
              border-color: rgba(139, 92, 246, 0.6);
              transform: scale(1.05);
            }
            .branch-line {
              width: 1px;
              height: 24px;
              background: var(--color-nova-border, rgba(139, 92, 246, 0.3));
            }
            .branch-h {
              height: 1px;
              background: var(--color-nova-border, rgba(139, 92, 246, 0.3));
            }
            @media (max-width: 639px) {
              .arch-branch { display: none; }
              .arch-branch-mobile { display: flex !important; }
            }
          `}</style>

          {/* USER */}
          <ArchNode label="USER" isActive={activeNode === 0} isVisible={visibleNodes.has(0)} />

          <FlowLine delay={0.3} particleDelay={0} />

          {/* NOVA UI */}
          <ArchNode label="AEVRIX UI" accent isActive={activeNode === 1} isVisible={visibleNodes.has(1)} />

          <FlowLine delay={0.5} particleDelay={0.5} />

          {/* API / GATEWAY */}
          <ArchNode label="API / GATEWAY" isActive={activeNode === 2} isVisible={visibleNodes.has(2)} />

          <FlowLine delay={0.7} particleDelay={1} />

          {/* AUTHENTICATION / SECURITY */}
          <ArchNode label="AUTHENTICATION / SECURITY" isActive={activeNode === 3} isVisible={visibleNodes.has(3)} />

          <FlowLine delay={0.9} particleDelay={1.5} />

          {/* CONTEXT MANAGEMENT */}
          <ArchNode label="CONTEXT MANAGEMENT" accent isActive={activeNode === 4} isVisible={visibleNodes.has(4)} />

          <FlowLine delay={1.1} particleDelay={2} />

          {/* MEMORY + RAG Branch */}
          <div className="hidden sm:flex flex-col items-center">
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '280px', top: 0 }} />
              <div className="absolute left-[calc(50%-140px)] top-0 branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 branch-line" />
              <div className="absolute left-[calc(50%+140px)] top-0 branch-line" />
            </div>
            <div className="flex items-start justify-center gap-40 -mt-2">
              <ArchNode label="MEMORY" isActive={activeNode === 5} isVisible={visibleNodes.has(5)} />
              <ArchNode label="RAG" isActive={activeNode === 5} isVisible={visibleNodes.has(5)} />
            </div>
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="absolute left-[calc(50%-140px)] top-0 branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 branch-line" />
              <div className="absolute left-[calc(50%+140px)] top-0 branch-line" />
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '280px', bottom: 0 }} />
            </div>
          </div>

          {/* Mobile: vertical memory + RAG */}
          <div className="sm:hidden flex flex-col items-center">
            <ArchNode label="MEMORY" isActive={activeNode === 5} isVisible={visibleNodes.has(5)} />
            <div className="h-6" />
            <ArchNode label="RAG" isActive={activeNode === 5} isVisible={visibleNodes.has(5)} />
            <div className="h-6" />
          </div>

          {/* PLANNER */}
          <ArchNode label="PLANNER" accent isActive={activeNode === 5} isVisible={visibleNodes.has(5)} />

          <FlowLine delay={1.3} particleDelay={2.5} />

          {/* ORCHESTRATOR */}
          <ArchNode label="ORCHESTRATOR" accent isActive={activeNode === 6} isVisible={visibleNodes.has(6)} />

          <FlowLine delay={1.5} particleDelay={3} />

          {/* Agent Branch */}
          <div className="hidden sm:flex flex-col items-center">
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '360px', top: 0 }} />
              <div className="absolute left-[calc(50%-180px)] top-0 branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 branch-line" />
              <div className="absolute left-[calc(50%+180px)] top-0 branch-line" />
            </div>
            <div className="flex items-start justify-center gap-16 -mt-2">
              <ArchNode label="RESEARCH AGENT" isActive={activeNode === 6} isVisible={visibleNodes.has(6)} />
              <ArchNode label="CODING AGENT" isActive={activeNode === 6} isVisible={visibleNodes.has(6)} />
              <ArchNode label="DATA AGENT" isActive={activeNode === 6} isVisible={visibleNodes.has(6)} />
            </div>
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="absolute left-[calc(50%-180px)] top-0 branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 branch-line" />
              <div className="absolute left-[calc(50%+180px)] top-0 branch-line" />
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '360px', bottom: 0 }} />
            </div>
          </div>

          {/* Mobile: vertical agents */}
          <div className="sm:hidden flex flex-col items-center">
            <ArchNode label="RESEARCH AGENT" isActive={activeNode === 6} isVisible={visibleNodes.has(6)} />
            <div className="h-6" />
            <ArchNode label="CODING AGENT" isActive={activeNode === 6} isVisible={visibleNodes.has(6)} />
            <div className="h-6" />
            <ArchNode label="DATA AGENT" isActive={activeNode === 6} isVisible={visibleNodes.has(6)} />
            <div className="h-6" />
          </div>

          {/* TOOLS */}
          <ArchNode label="TOOLS" accent isActive={activeNode === 7} isVisible={visibleNodes.has(7)} />

          <FlowLine delay={1.7} particleDelay={3.5} />

          {/* Tool Branch */}
          <div className="hidden sm:flex flex-col items-center">
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '300px', top: 0 }} />
              <div className="absolute left-[calc(50%-150px)] top-0 branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 branch-line" />
              <div className="absolute left-[calc(50%+150px)] top-0 branch-line" />
            </div>
            <div className="flex items-start justify-center gap-20 -mt-2">
              <ArchNode label="SEARCH" isActive={activeNode === 7} isVisible={visibleNodes.has(7)} />
              <ArchNode label="PYTHON" isActive={activeNode === 7} isVisible={visibleNodes.has(7)} />
              <ArchNode label="BROWSER" isActive={activeNode === 7} isVisible={visibleNodes.has(7)} />
            </div>
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="absolute left-[calc(50%-150px)] top-0 branch-line" />
              <div className="absolute left-1/2 -translate-x-1/2 top-0 branch-line" />
              <div className="absolute left-[calc(50%+150px)] top-0 branch-line" />
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '300px', bottom: 0 }} />
            </div>
          </div>

          {/* Mobile: vertical tools */}
          <div className="sm:hidden flex flex-col items-center">
            <ArchNode label="SEARCH" isActive={activeNode === 7} isVisible={visibleNodes.has(7)} />
            <div className="h-6" />
            <ArchNode label="PYTHON" isActive={activeNode === 7} isVisible={visibleNodes.has(7)} />
            <div className="h-6" />
            <ArchNode label="BROWSER" isActive={activeNode === 7} isVisible={visibleNodes.has(7)} />
            <div className="h-6" />
          </div>

          {/* VERIFICATION */}
          <ArchNode label="VERIFICATION" accent isActive={activeNode === 8} isVisible={visibleNodes.has(8)} />

          <FlowLine delay={1.9} particleDelay={4} />

          {/* PASS / FAIL Branch */}
          <div className="hidden sm:flex flex-col items-center">
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '200px', top: 0 }} />
              <div className="absolute left-[calc(50%-100px)] top-0 branch-line" />
              <div className="absolute left-[calc(50%+100px)] top-0 branch-line" />
            </div>
            <div className="flex items-start justify-center gap-24 -mt-2">
              <ArchNode label="PASS" isActive={activeNode === 9} isVisible={visibleNodes.has(9)} />
              <div className="flex flex-col items-center">
                <ArchNode label="FAIL" isActive={activeNode === 10} isVisible={visibleNodes.has(10)} />
                <div className="flow-line">
                  <div className="particle" style={{ animationDelay: '0s' }} />
                </div>
                <ArchNode label="REPLAN" small isActive={activeNode === 11} isVisible={visibleNodes.has(11)} />
              </div>
            </div>
            <div className="flex items-start justify-center w-full relative" style={{ height: '24px' }}>
              <div className="absolute left-[calc(50%-100px)] top-0 branch-line" />
              <div className="absolute left-[calc(50%+100px)] top-0 branch-line" />
              <div className="branch-h absolute left-1/2 -translate-x-1/2" style={{ width: '200px', bottom: 0 }} />
            </div>
          </div>

          {/* Mobile: pass/fail */}
          <div className="sm:hidden flex flex-col items-center">
            <ArchNode label="PASS" isActive={activeNode === 9} isVisible={visibleNodes.has(9)} />
            <div className="h-6" />
            <ArchNode label="FAIL" isActive={activeNode === 10} isVisible={visibleNodes.has(10)} />
            <div className="h-6" />
            <ArchNode label="REPLAN" small isActive={activeNode === 11} isVisible={visibleNodes.has(11)} />
            <div className="h-6" />
          </div>

          {/* RESULT */}
          <FlowLine delay={2.1} particleDelay={4.5} />
          <ArchNode label="RESULT" accent isActive={activeNode === 12} isVisible={visibleNodes.has(12)} />
        </div>
      </div>
    </section>
  );
}

function ArchNode({ label, accent = false, small = false, isActive = false, isVisible = false }) {
  return (
    <div
      className={`arch-node font-mono ${small ? 'text-[10px]' : 'text-xs'} tracking-wider text-center rounded border px-4 py-2 transition-all duration-400 ${
        accent
          ? 'border-nova-accent/50 bg-nova-accent/10 text-nova-accent'
          : 'border-nova-border/50 bg-white/5 text-white/70'
      } ${
        isActive
          ? 'active shadow-[0_0_20px_rgba(139,92,246,0.4)]'
          : ''
      } ${
        isVisible
          ? 'opacity-100 translate-y-0'
          : 'opacity-0 translate-y-2'
      }`}
      style={{
        minWidth: small ? 'auto' : '120px',
        transitionDelay: isActive ? '0ms' : '0ms',
      }}
    >
      {label}
    </div>
  );
}

function FlowLine({ delay = 0, particleDelay = 0 }) {
  return (
    <div className="flow-line hidden sm:block">
      <div className="particle" style={{ animationDelay: `${particleDelay}s` }} />
    </div>
  );
}
