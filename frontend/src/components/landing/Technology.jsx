import { TECHNOLOGY_STACK } from '../../data/novaContent';

const Technology = () => {
  return (
    <section id="technology" className="py-24 section-reveal">
      <div className="max-w-6xl mx-auto">
        <h2 className="font-display text-3xl md:text-4xl text-center mb-4">
          Built as an AI Engineering System
        </h2>
        <p className="nova-textSecondary text-center mb-16 max-w-2xl mx-auto">
          AEVRIX is built on a purposefully chosen stack designed for autonomous
          intelligence, reliability, and scale.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {Object.entries(TECHNOLOGY_STACK).map(([key, category]) => (
            <div
              key={key}
              className="nova-card p-6 transition-all duration-300 hover:scale-[1.02] hover:shadow-lg hover:shadow-purple-500/10"
            >
              <h3 className="uppercase text-xs tracking-[0.2em] nova-textMuted mb-4">
                {category.label}
              </h3>
              <div className="flex flex-wrap gap-2">
                {category.items.map((item) => (
                  <span
                    key={item}
                    className="nova-card px-3 py-1.5 text-xs font-mono border border-white/5 hover:border-purple-500/30 transition-colors duration-200 cursor-default"
                  >
                    {item}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Technology;
