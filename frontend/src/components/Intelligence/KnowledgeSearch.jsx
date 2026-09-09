import React, { useState } from 'react';
import { Search, Filter, FileText, Code, Globe, Database } from 'lucide-react';
import { api } from '../../services/api';

export default function KnowledgeSearch() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchMode, setSearchMode] = useState('hybrid');
  const [projectId, setProjectId] = useState('');
  const [totalCandidates, setTotalCandidates] = useState(0);

  const search = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const res = await api.post('/api/intelligence/search', {
        query,
        project_id: projectId || undefined,
        top_k: 15,
      });
      setResults(res.data.results || []);
      setTotalCandidates(res.data.total_candidates || 0);
      setSearchMode(res.data.search_mode || 'hybrid');
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  const rewriteQuery = async () => {
    if (!query.trim()) return;
    try {
      const res = await api.post(`/api/intelligence/query-rewrite?query=${encodeURIComponent(query)}`);
      const rewritten = res.data.rewritten;
      setQuery(rewritten);
    } catch (e) { console.error(e); }
  };

  return (
    <div className="space-y-6 p-6">
      <h1 className="text-2xl font-bold flex items-center gap-2"><Search size={28} /> Knowledge Search</h1>

      <div className="flex gap-3">
        <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search knowledge base..." className="flex-1 px-4 py-3 border rounded-lg text-lg" onKeyDown={e => e.key === 'Enter' && search()} />
        <input value={projectId} onChange={e => setProjectId(e.target.value)} placeholder="Project ID (optional)" className="w-48 px-3 py-3 border rounded-lg" />
        <button onClick={search} disabled={loading} className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50">
          {loading ? 'Searching...' : 'Search'}
        </button>
        <button onClick={rewriteQuery} className="px-4 py-3 bg-gray-200 dark:bg-gray-700 rounded-lg hover:bg-gray-300" title="Rewrite query"><Filter size={20} /></button>
      </div>

      <div className="text-sm text-gray-500">Mode: {searchMode} | Candidates: {totalCandidates} | Results: {results.length}</div>

      <div className="space-y-3">
        {results.map((r, i) => (
          <div key={r.chunk_id || i} className="p-4 bg-white dark:bg-gray-800 rounded-lg border hover:shadow-md transition-shadow">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                {r.source_type === 'code' ? <Code size={16} /> : r.source_type === 'web' ? <Globe size={16} /> : <FileText size={16} />}
                <span className="font-semibold text-sm">{r.source_title || r.document_id || 'Unknown'}</span>
              </div>
              <div className="flex items-center gap-3 text-xs text-gray-500">
                <span>Score: {(r.final_score || 0).toFixed(3)}</span>
                <span>Sem: {(r.semantic_score || 0).toFixed(2)}</span>
                <span>KW: {(r.keyword_score || 0).toFixed(2)}</span>
              </div>
            </div>
            <div className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap line-clamp-4">{r.content}</div>
            {r.metadata && Object.keys(r.metadata).length > 0 && (
              <div className="mt-2 flex gap-2 flex-wrap">
                {Object.entries(r.metadata).slice(0, 5).map(([k, v]) => (
                  <span key={k} className="text-xs px-2 py-0.5 bg-gray-100 dark:bg-gray-700 rounded">{k}: {String(v)}</span>
                ))}
              </div>
            )}
          </div>
        ))}
        {results.length === 0 && !loading && <div className="text-center text-gray-400 py-8">No results found</div>}
      </div>
    </div>
  );
}
