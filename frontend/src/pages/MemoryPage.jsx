import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Plus, BrainCircuit, RefreshCw, BarChart3, History, Trash2 } from 'lucide-react';
import { MemorySettings } from '../components/Memory/MemorySettings';
import { MemorySearch } from '../components/Memory/MemorySearch';
import { MemoryList } from '../components/Memory/MemoryList';
import { MemoryEdit } from '../components/Memory/MemoryEdit';
import { MemoryDeleteDialog } from '../components/Memory/MemoryDeleteDialog';
import { memoryApi } from '../services/memoryApi';

const DEBOUNCE_MS = 350;

export function MemoryPage() {
  const [settings, setSettings] = useState(null);
  const [memories, setMemories] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [settingsLoading, setSettingsLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [editTarget, setEditTarget] = useState(null);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [error, setError] = useState('');
  const [stats, setStats] = useState(null);
  const [auditLog, setAuditLog] = useState([]);
  const [showAudit, setShowAudit] = useState(false);
  const [showStats, setShowStats] = useState(false);
  const debounceRef = useRef(null);

  const loadSettings = useCallback(async () => {
    try {
      const data = await memoryApi.getSettings();
      setSettings(data);
    } catch {
      setSettings({ enabled: true, automatic_memory: true, min_importance: 0.6, max_memories: 8 });
    }
  }, []);

  const handleUpdateSettings = async (patch) => {
    setSettingsLoading(true);
    try {
      const data = await memoryApi.updateSettings(patch);
      setSettings(data);
    } finally {
      setSettingsLoading(false);
    }
  };

  const loadMemories = useCallback(async (query = '', category = 'all') => {
    setLoading(true);
    setError('');
    try {
      let data;
      if (query.trim().length >= 2) {
        data = await memoryApi.searchMemories(query, { limit: 30 });
      } else {
        data = await memoryApi.listMemories({
          memory_type: category === 'all' ? undefined : category,
          limit: 50,
        });
      }
      setMemories(data?.memories ?? data?.results ?? data?.items ?? []);
      setTotal(data?.total ?? 0);
    } catch (e) {
      setError('Failed to load memories: ' + e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadStats = useCallback(async () => {
    try {
      const data = await memoryApi.getStats();
      setStats(data);
    } catch { /* ignore */ }
  }, []);

  const loadAuditLog = useCallback(async () => {
    try {
      const data = await memoryApi.getAuditLog({ limit: 30 });
      setAuditLog(data?.entries ?? []);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => {
    loadSettings();
    loadMemories();
  }, [loadSettings, loadMemories]);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      loadMemories(searchQuery, selectedCategory);
    }, DEBOUNCE_MS);
    return () => clearTimeout(debounceRef.current);
  }, [searchQuery, selectedCategory, loadMemories]);

  const handleSave = async (data) => {
    if (editTarget?.id) {
      await memoryApi.updateMemory(editTarget.id, data);
    } else {
      await memoryApi.createMemory(data);
    }
    setIsEditOpen(false);
    setEditTarget(null);
    loadMemories(searchQuery, selectedCategory);
  };

  const handleDelete = async (id) => {
    await memoryApi.deleteMemory(id);
    setDeleteTarget(null);
    loadMemories(searchQuery, selectedCategory);
  };

  const handleForget = async (forgetData) => {
    try {
      await memoryApi.forgetMemories(forgetData);
      loadMemories(searchQuery, selectedCategory);
    } catch (e) {
      setError('Failed to forget: ' + e.message);
    }
  };

  const openCreate = () => {
    setEditTarget(null);
    setIsEditOpen(true);
  };

  const openEdit = (mem) => {
    setEditTarget(mem);
    setIsEditOpen(true);
  };

  return (
    <div className="flex flex-col h-screen bg-black text-[#F5F5F5] overflow-hidden">
      <header className="flex items-center justify-between px-6 py-4 border-b border-white/[0.08] flex-shrink-0">
        <div className="flex items-center gap-3">
          <BrainCircuit className="w-5 h-5 text-gray-400" />
          <div>
            <h1 className="text-sm text-white">Memory</h1>
            <p className="text-[10px] text-gray-500">
              {total} {total === 1 ? 'entry' : 'entries'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => { setShowStats(!showStats); if (!showStats) loadStats(); }}
            className={`p-2 transition-colors ${showStats ? 'text-blue-400' : 'text-gray-500 hover:text-white'}`}
            title="Stats"
          >
            <BarChart3 className="w-4 h-4" />
          </button>
          <button
            onClick={() => { setShowAudit(!showAudit); if (!showAudit) loadAuditLog(); }}
            className={`p-2 transition-colors ${showAudit ? 'text-blue-400' : 'text-gray-500 hover:text-white'}`}
            title="Audit Log"
          >
            <History className="w-4 h-4" />
          </button>
          <button
            onClick={() => loadMemories(searchQuery, selectedCategory)}
            className="p-2 text-gray-500 hover:text-white transition-colors"
            title="Refresh"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={openCreate}
            id="memory-create-btn"
            className="flex items-center gap-2 px-3 py-1.5 text-xs text-black bg-white hover:bg-gray-200 transition-colors"
          >
            <Plus className="w-3.5 h-3.5 stroke-[2]" />
            New Memory
          </button>
        </div>
      </header>

      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        <MemorySettings
          settings={settings}
          onUpdateSettings={handleUpdateSettings}
          loading={settingsLoading}
        />

        {showStats && stats && (
          <div className="p-4 border border-white/[0.08] bg-white/[0.02] space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-medium text-gray-400 uppercase tracking-wider">Statistics</h3>
              <button onClick={() => setShowStats(false)} className="text-gray-600 hover:text-gray-400 text-xs">Close</button>
            </div>
            <div className="grid grid-cols-3 gap-4 text-center">
              <div>
                <div className="text-lg text-white">{stats.active_memories}</div>
                <div className="text-[10px] text-gray-500">Active</div>
              </div>
              <div>
                <div className="text-lg text-white">{stats.total_memories}</div>
                <div className="text-[10px] text-gray-500">Total</div>
              </div>
              <div>
                <div className="text-lg text-white">{stats.audit_events}</div>
                <div className="text-[10px] text-gray-500">Events</div>
              </div>
            </div>
            {stats.type_distribution && Object.keys(stats.type_distribution).length > 0 && (
              <div className="flex flex-wrap gap-2 pt-2">
                {Object.entries(stats.type_distribution).map(([type, count]) => (
                  <span key={type} className="px-2 py-0.5 text-[10px] bg-white/[0.06] text-gray-400">
                    {type}: {count}
                  </span>
                ))}
              </div>
            )}
          </div>
        )}

        {showAudit && (
          <div className="p-4 border border-white/[0.08] bg-white/[0.02] space-y-3 max-h-64 overflow-y-auto">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-medium text-gray-400 uppercase tracking-wider">Recent Activity</h3>
              <button onClick={() => setShowAudit(false)} className="text-gray-600 hover:text-gray-400 text-xs">Close</button>
            </div>
            {auditLog.length === 0 ? (
              <p className="text-[10px] text-gray-600">No activity recorded yet.</p>
            ) : (
              auditLog.map((entry) => (
                <div key={entry.id} className="flex items-start gap-2 text-[10px] text-gray-500">
                  <span className="font-mono text-gray-600 shrink-0">{new Date(entry.created_at).toLocaleTimeString()}</span>
                  <span className={`shrink-0 px-1 py-0 ${
                    entry.action === 'create' ? 'text-green-400' :
                    entry.action === 'delete' || entry.action === 'forget' ? 'text-red-400' :
                    entry.action === 'update' ? 'text-yellow-400' : 'text-gray-400'
                  }`}>{entry.action}</span>
                  <span className="text-gray-600">{entry.source}</span>
                  {entry.details && <span className="text-gray-700 truncate">{entry.details}</span>}
                </div>
              ))
            )}
          </div>
        )}

        <MemorySearch
          query={searchQuery}
          onChange={setSearchQuery}
          onClear={() => setSearchQuery('')}
        />

        {error && (
          <div className="p-3 bg-red-950/30 border border-red-900/50 text-xs text-red-300">
            {error}
          </div>
        )}

        <MemoryList
          memories={memories}
          selectedCategory={selectedCategory}
          onSelectCategory={(cat) => {
            setSelectedCategory(cat);
            setSearchQuery('');
          }}
          onEdit={openEdit}
          onDelete={setDeleteTarget}
          loading={loading}
        />
      </div>

      <MemoryEdit
        isOpen={isEditOpen}
        onClose={() => { setIsEditOpen(false); setEditTarget(null); }}
        onSave={handleSave}
        memory={editTarget}
      />

      <MemoryDeleteDialog
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        memory={deleteTarget}
      />
    </div>
  );
}
