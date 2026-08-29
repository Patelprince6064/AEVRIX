import React, { useState, useEffect, useRef } from 'react';
import { CAPABILITIES } from '../../data/novaContent';

// Capability-specific icon animations
const CAPABILITY_ICONS = {
  'Intelligent Planning': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <circle cx="12" cy="5" r="2" className="transition-all duration-300" />
      <circle cx="5" cy="19" r="2" className="transition-all duration-300" />
      <circle cx="19" cy="19" r="2" className="transition-all duration-300" />
      <path d="M12 7v4M7 17l3.5-6M17 17l-3.5-6" strokeLinecap="round" />
    </svg>
  ),
  'Tool Calling': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  'Web Intelligence': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <circle cx="12" cy="12" r="10" />
      <path d="M2 12h20M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z" />
    </svg>
  ),
  'Code Execution': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <polyline points="16 18 22 12 16 6" />
      <polyline points="8 6 2 12 8 18" />
      <line x1="14" y1="4" x2="10" y2="20" strokeDasharray="2 2" className="animate-pulse" />
    </svg>
  ),
  'Memory': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M12 2a10 10 0 100 20 10 10 0 000-20z" />
      <path d="M12 6v6l4 2" strokeLinecap="round" />
      <circle cx="12" cy="12" r="2" className="animate-pulse" />
    </svg>
  ),
  'Knowledge Retrieval': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M4 19.5A2.5 2.5 0 016.5 17H20" />
      <path d="M6.5 2H20v20H6.5A2.5 2.5 0 014 19.5v-15A2.5 2.5 0 016.5 2z" />
      <path d="M8 7h8M8 11h6" strokeLinecap="round" />
    </svg>
  ),
  'Verification': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M9 12l2 2 4-4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  ),
  'Agent Orchestration': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <circle cx="12" cy="5" r="3" />
      <circle cx="5" cy="19" r="3" />
      <circle cx="19" cy="19" r="3" />
      <path d="M12 8v3M8.5 17.5l2-3M15.5 17.5l-2-3" strokeLinecap="round" />
    </svg>
  ),
  'Workflow Automation': (
    <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
      <path d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
};

export default function Capabilities() {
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
            CAPABILITIES.forEach((_, i) => {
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
    <section id="capabilities" ref={sectionRef} className="py-24 nova-grid-bg section-reveal">
      <div className="max-w-6xl mx-auto px-6">
        <h2 className="font-display text-3xl md:text-4xl text-center text-white font-semibold mb-16">
          One Agent. Many Capabilities.
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {CAPABILITIES.map((capability, index) => {
            const isVisible = visibleCards.has(index);
            const isHovered = hoveredCard === index;

            return (
              <div
                key={index}
                className={`nova-card rounded-xl p-8 border border-white/[0.06] card-hover-lift group cursor-default transition-all duration-500 ${
                  isVisible
                    ? 'opacity-100 translate-y-0'
                    : 'opacity-0 translate-y-4'
                } ${
                  isHovered ? 'border-nova-accent/40' : ''
                }`}
                style={{ transitionDelay: `${index * 50}ms` }}
                onMouseEnter={() => setHoveredCard(index)}
                onMouseLeave={() => setHoveredCard(-1)}
              >
                {/* Icon with subtle animation */}
                <div className={`text-nova-accent mb-4 transition-all duration-300 ${
                  isHovered ? 'scale-110' : 'scale-100'
                }`}>
                  {CAPABILITY_ICONS[capability.title] || (
                    <span className="text-2xl">{capability.icon}</span>
                  )}
                </div>

                <h3 className="font-display text-white font-semibold mb-2 transition-colors duration-300 group-hover:text-nova-accent">
                  {capability.title}
                </h3>

                <p className="text-nova-textSecondary text-sm leading-relaxed">
                  {capability.description}
                </p>

                {/* Hover glow effect */}
                {isHovered && (
                  <div className="absolute inset-0 rounded-xl pointer-events-none">
                    <div className="absolute inset-0 bg-gradient-to-br from-nova-accent/5 to-transparent opacity-50" />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
