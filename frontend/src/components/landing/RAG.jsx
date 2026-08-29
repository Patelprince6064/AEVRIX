export default function RAG() {
  const steps = [
    { icon: "📄", label: "Documents" },
    { icon: "⚙️", label: "Processing" },
    { icon: "🧠", label: "Embeddings" },
    { icon: "🔍", label: "Vector Search" },
    { icon: "🔗", label: "Relevant Context" },
    { icon: "⚡", label: "AEVRIX" },
  ];

  return (
    <section className="py-24 section-reveal opacity-60">
      <div className="max-w-3xl mx-auto px-6">
        {/* COMING NEXT Badge */}
        <div className="flex justify-center mb-10">
          <span className="inline-flex items-center gap-2 text-[10px] uppercase tracking-[0.2em] text-amber-400/80 border border-amber-400/20 rounded-full px-4 py-1.5 bg-amber-400/[0.04]">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
            Coming Next
          </span>
        </div>

        <h2 className="font-display text-3xl md:text-4xl text-center text-nova-text mb-16">
          Your Knowledge. In Context.
        </h2>

        {/* Desktop flow */}
        <div className="hidden md:flex items-center justify-center gap-2 mb-12">
          {steps.map((step, i) => (
            <div key={step.label} className="flex items-center gap-2">
              <div className="nova-card rounded-lg px-4 py-3 flex flex-col items-center gap-2 min-w-[100px] opacity-70">
                <span className="text-lg">{step.icon}</span>
                <span className="font-mono text-xs text-nova-text text-center leading-tight">
                  {step.label}
                </span>
              </div>
              {i < steps.length - 1 && (
                <span className="text-nova-accent/50 text-lg font-mono">→</span>
              )}
            </div>
          ))}
        </div>

        {/* Mobile flow */}
        <div className="flex md:hidden flex-col items-center gap-3 mb-12">
          {steps.map((step, i) => (
            <div key={step.label} className="flex flex-col items-center gap-3">
              <div className="nova-card rounded-lg px-6 py-4 flex items-center gap-3 w-full max-w-[220px] opacity-70">
                <span className="text-lg">{step.icon}</span>
                <span className="font-mono text-xs text-nova-text">
                  {step.label}
                </span>
              </div>
              {i < steps.length - 1 && (
                <span className="text-nova-accent/50 text-lg font-mono">→</span>
              )}
            </div>
          ))}
        </div>

        <p className="text-nova-textSecondary text-center text-base leading-relaxed">
          RAG will enable AEVRIX to work with project documents, PDFs, knowledge
          bases, internal documentation, and structured project knowledge.
        </p>
      </div>
    </section>
  );
}
