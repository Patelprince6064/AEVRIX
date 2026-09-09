import React, { useState, useEffect } from 'react';
import { Database, Search, Trash2, Edit3, Plus, RefreshCw } from 'lucide-react';
import { api } from '../../services/api';

export default function MemoryDashboard() {
  const [memories, setMemories] = useState([]);
  const [stats, setStats] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [memRes, statsRes] = await Promise.all([
        api.get('/api/memory?limit=50'),
        api.get('/api/intelligence/stats'),
      ]);
      setMemories(memRes.data.memories || memRes.data || []);
      setStats(statsRes.data);
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  const searchMemories = async () => {
    if (!searchQuery.trim()) return;
    try {
      const res = await api.post('/api/memory/search', { query: searchQuery, top_k: 10 });
      setSearchResults(res.data.results || []);
    } catch (e) { console.error(e); }
  };

  const filteredMemories = memories.filter(m => {
    if (filter === 'all') return true;
    return m.memory_type === filter;
  });

  if (loading) return <div className="flex items-center justify-center h-64"><RefreshCw className="animate-spin" size={24} /></div>;

  return (
    <div className="space-y-6 p-6">
      <h1 className="text-2xl font-bold flex items-center gap-2"><Database size={28} /> Memory Dashboard</h1>

      <div className="flex gap-4 items-center">
        <div className="flex-1 flex gap-2">
          <input value={searchQuery} onChange={e => setSearchQuery(e.target.value)} placeholder="Search memories..." className="flex-1 px-3 py-2 border rounded-lg" onKeyDown={e => e.key === 'Enter' && searchMemories()} />
          <button onClick={searchMemories} className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"><Search size={18} /></button>
        </div>
        <select value={filter} onChange={e => setFilter(e.target.value)} className="px-3 py-2 border rounded-lg">
          <option value="all">All Types</option>
          <option value="semantic">Semantic</option>
          <option value="episodic">Episodic</option>
          <option value="preference">Preference</option>
          <option value="project">Project</option>
          <option value="task">Task</option>
          <option value="workflow">Workflow</option>
          <option value="document">Document</option>
          <option value="temporary">Temporary</option>
        </select>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-4 border border-blue-200">
          <div className="text-sm text-gray-600">Total Memories</div>
          <div className="text-2xl font-bold">{memories.length}</div>
        </div>
        <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-4 border border-green-200">
          <div className="text-sm text-gray-600">Active</div>
          <div className="text-2xl font-bold">{memories.filter(m => m.status === 'active').length}</div>
        </div>
        <div className="bg-purple-50 dark:bg-purple-900/20 rounded-lg p-4 border border-purple-200">
          <div className="text-sm text-gray-600">Cache Hit Rate</div>
          <div className="text-2xl font-bold">{((stats?.telemetry?.retrieval?.cache_hit_rate || 0) * 100).toFixed(1)}%</div>
        </div>
      </div>

      {searchResults.length > 0 && (
        <div className="bg-yellow-50 dark:bg-yellow-900/20 rounded-lg p-4 border">
          <h3 className="font-semibold mb-2">Search Results</h3>
          <div className="space-y-2">
            {searchResults.map((r, i) => (
              <div key={i} className="p-2 bg-white dark:bg-gray-800 rounded border text-sm">
                <div className="flex justify-between"><span className="font-mono text-xs">{r.memory_type || 'unknown'}</span><span className="text-xs text-gray-500">Score: {(r.score || 0).toFixed(3)}</span></div>
                <div className="mt-1">{r.content || r.text || ''}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2">
        <h3 className="font-semibold">Memories ({filteredMemories.length})</h3>
        {filteredMemories.length === 0 && <div className="text-gray-500">No memories found</div>}
        {filteredMemories.map((m, i) => (
          <div key={m.id || i} className="p-3 bg-white dark:bg-gray-800 rounded-lg border flex items-start justify-between">
            <div className="flex-1">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs px-2 py-0.5 rounded bg-gray-100 dark:bg-gray-700 font-mono">{m.memory_type}</span>
                <span className="text-xs text-gray-500">Imp: {(m.importance || 0).toFixed(2)} | Conf: {(m.confidence || 0).toFixed(2)}</span>
              </div>
              <div className="text-sm">{m.content}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
