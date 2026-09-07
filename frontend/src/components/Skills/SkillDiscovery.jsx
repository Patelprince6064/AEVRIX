import React, { useState } from 'react';
import { Search, Zap } from 'lucide-react';

export function SkillDiscovery({ onSelectSkill }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [searching, setSearching] = useState(false);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const token = localStorage.getItem('nova_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;

      const res = await fetch('/api/skills/discover', {
        method: 'POST',
        headers,
        body: JSON.stringify({ request: query }),
      });
      const data = await res.json();
      setResults(data);
    } catch (err) {
      console.error('Discovery failed:', err);
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="bg-white/[0.03] border border-white/[0.08] rounded-xl p-4 mb-6">
      <div className="flex items-center gap-2 text-xs text-gray-400 mb-2">
        <Search className="w-3.5 h-3.5" />
        Skill Discovery
      </div>
      <div className="flex gap-2">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          placeholder="Describe what you need... (e.g., 'Research AI agents')"
          className="flex-1 bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-white/20"
        />
        <button
          onClick={handleSearch}
          disabled={searching}
          className="px-4 py-2 bg-white/[0.08] hover:bg-white/[0.12] text-white rounded-lg text-sm transition-colors border border-white/[0.08] disabled:opacity-50"
        >
          {searching ? 'Searching...' : 'Find'}
        </button>
      </div>

      {results && (
        <div className="mt-3">
          {results.best_match && (
            <div className="p-3 bg-green-500/5 border border-green-500/15 rounded-lg mb-2">
              <div className="flex items-center gap-2 text-xs text-green-400 mb-1">
                <Zap className="w-3 h-3" />
                Best Match ({(results.confidence * 100).toFixed(0)}% confidence)
              </div>
              <p className="text-sm text-white">{results.best_match.name}</p>
              <p className="text-xs text-gray-400 mt-0.5">{results.best_match.description}</p>
              {onSelectSkill && (
                <button
                  onClick={() => onSelectSkill(results.best_match)}
                  className="mt-2 text-xs text-green-400 hover:text-green-300"
                >
                  View Skill &rarr;
                </button>
              )}
            </div>
          )}

          {results.skills && results.skills.length > 0 && (
            <div className="space-y-1">
              {results.skills.slice(0, 5).map((match, i) => (
                <div key={i} className="flex items-center justify-between px-3 py-2 rounded-lg bg-white/[0.02] hover:bg-white/[0.04] transition-colors">
                  <div>
                    <span className="text-sm text-white">{match.skill.name}</span>
                    <span className="text-xs text-gray-500 ml-2">{match.skill.category}</span>
                  </div>
                  <span className="text-xs text-gray-400">{(match.confidence * 100).toFixed(0)}%</span>
                </div>
              ))}
            </div>
          )}

          {results.skills && results.skills.length === 0 && (
            <p className="text-xs text-gray-500 text-center py-2">No matching skills found</p>
          )}
        </div>
      )}
    </div>
  );
}
