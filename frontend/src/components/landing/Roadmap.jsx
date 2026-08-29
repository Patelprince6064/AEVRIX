import { ROADMAP } from '../../data/novaContent';

const Roadmap = () => {
  const columns = [
    {
      label: 'NOW',
      color: 'text-green-400',
      borderColor: 'border-green-400',
      bgAccent: 'bg-green-400/10',
      items: ROADMAP.now,
      icon: '✓',
    },
    {
      label: 'NEXT',
      color: 'text-amber-400',
      borderColor: 'border-amber-400',
      bgAccent: 'bg-amber-400/10',
      items: ROADMAP.next,
      icon: '→',
    },
    {
      label: 'FUTURE',
      color: 'text-violet-400',
      borderColor: 'border-violet-400',
      bgAccent: 'bg-violet-400/10',
      items: ROADMAP.future,
      icon: '→',
    },
  ];

  return (
    <section id="roadmap" className="py-24 section-reveal">
      <div className="max-w-6xl mx-auto">
        <h2 className="font-display text-3xl md:text-4xl text-center mb-4">
          Where AEVRIX Goes Next
        </h2>
        <p className="nova-textSecondary text-center mb-16 max-w-2xl mx-auto">
          A transparent view of what is available today and what is coming soon.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {columns.map((col) => (
            <div
              key={col.label}
              className={`nova-card p-6 transition-all duration-300 hover:scale-[1.02] hover:shadow-lg hover:shadow-purple-500/10 border-t-4 ${col.borderColor}`}
            >
              <h3
                className={`font-display text-2xl mb-6 ${col.color}`}
              >
                {col.label}
              </h3>
              <ul className="space-y-3">
                {col.items.map((item) => (
                  <li
                    key={item}
                    className="flex items-center gap-3 text-sm text-gray-200"
                  >
                    <span
                      className={`flex-shrink-0 w-5 h-5 flex items-center justify-center rounded text-xs ${col.bgAccent} ${col.color}`}
                    >
                      {col.icon}
                    </span>
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Roadmap;
