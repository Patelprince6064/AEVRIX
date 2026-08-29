import React from 'react';
import { CAPABILITY_STATUS } from '../../data/novaContent';

export default function CapabilityStatus() {
  return (
    <section className="py-24 section-reveal">
      <div className="max-w-4xl mx-auto px-6">
        <h2 className="font-display text-3xl md:text-4xl text-center text-white font-semibold mb-16">
          AEVRIX System Status
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div>
            <h3 className="text-green-400 font-semibold text-sm uppercase tracking-widest mb-6">
              ● Available
            </h3>
            <div className="space-y-3">
              {CAPABILITY_STATUS.available.map((cap, index) => (
                <div
                  key={index}
                  className="nova-card rounded-lg px-5 py-3 font-mono text-sm flex justify-between items-center border border-white/[0.06]"
                >
                  <span className="flex items-center gap-3">
                    <span className="text-green-400">●</span>
                    <span className="text-nova-textPrimary">{cap}</span>
                  </span>
                  <span className="text-[10px] uppercase tracking-widest text-green-400/80 border border-green-400/20 rounded px-2 py-0.5">
                    READY
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="text-amber-400 font-semibold text-sm uppercase tracking-widest mb-6">
              ◐ In Development
            </h3>
            <div className="space-y-3">
              {CAPABILITY_STATUS.building.map((cap, index) => (
                <div
                  key={index}
                  className="nova-card rounded-lg px-5 py-3 font-mono text-sm flex justify-between items-center border border-white/[0.06]"
                >
                  <span className="flex items-center gap-3">
                    <span className="text-amber-400">◐</span>
                    <span className="text-nova-textPrimary">{cap}</span>
                  </span>
                  <span className="text-[10px] uppercase tracking-widest text-amber-400/80 border border-amber-400/20 rounded px-2 py-0.5">
                    BUILDING
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <p className="text-center text-nova-textMuted text-sm mt-12">
          Status reflects current development state. Capabilities are continuously being added and improved.
        </p>
      </div>
    </section>
  );
}
