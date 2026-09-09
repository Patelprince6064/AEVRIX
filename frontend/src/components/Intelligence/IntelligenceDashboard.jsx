import React, { useState, useEffect } from 'react';
import { Activity, Brain, Database, Search, BarChart3, Settings, RefreshCw, Zap, Target, TrendingUp } from 'lucide-react';
import { api } from '../../services/api';

export default function IntelligenceDashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => { fetchStats(); }, []);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const res = await api.get('/api/intelligence/stats');
      setStats(res.data);
      setError(null);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  if (loading) return <div className="flex items-center justify-center h-64"><RefreshCw className="animate-spin" size={24} /></div>;
  if (error) return <div className="text-red-500 p-4">Error: {error}</div>;
  if (!stats) return null;

  const t = stats.telemetry || {};
  const cache = stats.cache || {};
  const kg = stats.knowledge_graph || {};

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold flex items-center gap-2"><Brain size={28} /> Intelligence Dashboard</h1>
        <button onClick={fetchStats} className="flex items-center gap-2 px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700"><RefreshCw size={16} /> Refresh</button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={<Search size={20} />} label="Retrieval Success" value={`${((t.retrieval?.success_rate || 0) * 100).toFixed(1)}%`} color="blue" />
        <StatCard icon={<Target size={20} />} label="Task Success" value={`${((t.tasks?.success_rate || 0) * 100).toFixed(1)}%`} color="green" />
        <StatCard icon={<Zap size={20} />} label="Cache Hit Rate" value={`${((t.retrieval?.cache_hit_rate || 0) * 100).toFixed(1)}%`} color="purple" />
        <StatCard icon={<Activity size={20} />} label="Avg Context" value={`${t.context?.average_tokens || 0} tokens`} color="orange" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border">
          <h3 className="font-semibold mb-3 flex items-center gap-2"><BarChart3 size={18} /> Retrieval Metrics</h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between"><span>Total Queries</span><span>{t.retrieval?.total_queries || 0}</span></div>
            <div className="flex justify-between"><span>Avg Latency</span><span>{(t.retrieval?.average_latency_ms || 0).toFixed(1)}ms</span></div>
            <div className="flex justify-between"><span>Avg Results</span><span>{(t.retrieval?.average_results_count || 0).toFixed(1)}</span></div>
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border">
          <h3 className="font-semibold mb-3 flex items-center gap-2"><Database size={18} /> Knowledge Graph</h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between"><span>Entities</span><span>{kg.entities || 0}</span></div>
            <div className="flex justify-between"><span>Relationships</span><span>{kg.relationships || 0}</span></div>
            <div className="flex justify-between"><span>Projects</span><span>{stats.projects?.length || 0}</span></div>
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border">
          <h3 className="font-semibold mb-3 flex items-center gap-2"><TrendingUp size={18} /> Agent Performance</h3>
          <div className="space-y-2 text-sm">
            {Object.entries(stats.agent_performance || {}).slice(0, 5).map(([id, perf]) => (
              <div key={id} className="flex justify-between">
                <span className="truncate">{id}</span>
                <span>{(perf.success_rate * 100).toFixed(0)}% ({perf.task_count} tasks)</span>
              </div>
            ))}
            {Object.keys(stats.agent_performance || {}).length === 0 && <div className="text-gray-400">No data yet</div>}
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-lg p-4 border">
          <h3 className="font-semibold mb-3 flex items-center gap-2"><Settings size={18} /> Cache Status</h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between"><span>Total Entries</span><span>{cache.total_entries || 0}</span></div>
            <div className="flex justify-between"><span>Access Count</span><span>{cache.total_access_count || 0}</span></div>
            <div className="flex justify-between"><span>Max Entries</span><span>{cache.max_entries || 0}</span></div>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value, color }) {
  const colors = { blue: 'bg-blue-50 border-blue-200', green: 'bg-green-50 border-green-200', purple: 'bg-purple-50 border-purple-200', orange: 'bg-orange-50 border-orange-200' };
  return (
    <div className={`rounded-lg p-4 border ${colors[color] || colors.blue}`}>
      <div className="flex items-center gap-2 text-gray-600 mb-1">{icon}<span className="text-sm">{label}</span></div>
      <div className="text-xl font-bold">{value}</div>
    </div>
  );
}
