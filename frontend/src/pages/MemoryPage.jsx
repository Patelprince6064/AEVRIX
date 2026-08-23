import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Plus, BrainCircuit, RefreshCw } from 'lucide-react';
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
  const debounceRef = useRef(null);

  // --- Settings ---
  const loadSettings = useCallback(async () => {
    try {
      const data = await memoryApi.getSettings();
      setSettings(data);
    } catch {
      setSettings({ enabled: true, min_importance: 0.6, max_memories: 8 });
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

  // --- Memory load ---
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
      setMemories(data.items ?? data.results ?? []);
      setTotal(data.total ?? 0);
    } catch (e) {
      setError('Failed to load memories: ' + e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSettings();
    loadMemories();
  }, [loadSettings, loadMemories]);

  // Debounced search
  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      loadMemories(searchQuery, selectedCategory);
    }, DEBOUNCE_MS);
    return () => clearTimeout(debounceRef.current);
  }, [searchQuery, selectedCategory, loadMemories]);

  // --- CRUD ---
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
      {/* Header */}
      <header className="flex items-center justify-between px-6 py-4 border-b border-white/[0.12] flex-shrink-0">
        <div className="flex items-center gap-3">
          <BrainCircuit className="w-5 h-5 text-white" />
          <div>
            <h1 className="font-mono text-sm uppercase tracking-widest font-bold text-white">
              Memory Archive
            </h1>
            <p className="font-mono text-[10px] text-gray-500 uppercase tracking-wider">
              {total} stored {total === 1 ? 'entry' : 'entries'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => loadMemories(searchQuery, selectedCategory)}
            className="p-2 text-gray-400 hover:text-white transition-colors"
            title="Refresh"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={openCreate}
            id="memory-create-btn"
            className="flex items-center gap-2 px-3.5 py-1.5 font-mono text-xs uppercase tracking-wider text-black bg-white hover:bg-gray-200 transition-colors font-bold"
          >
            <Plus className="w-3.5 h-3.5" />
            New Memory
          </button>
        </div>
      </header>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* Settings Block */}
        <MemorySettings
          settings={settings}
          onUpdateSettings={handleUpdateSettings}
          loading={settingsLoading}
        />

        {/* Search Bar */}
        <MemorySearch
          query={searchQuery}
          onChange={setSearchQuery}
          onClear={() => setSearchQuery('')}
        />

        {/* Error */}
        {error && (
          <div className="p-3 bg-red-950/50 border border-red-800/50 font-mono text-xs text-red-300">
            {error}
          </div>
        )}

        {/* List */}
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

      {/* Modals */}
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
