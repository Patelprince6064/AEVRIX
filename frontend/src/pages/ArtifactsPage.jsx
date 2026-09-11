import React, { useState, useEffect, useCallback } from 'react';
import { FileText, FileSpreadsheet, Presentation, Download, Trash2, Eye, RefreshCw, Plus, Search, X, File, Clock, CheckCircle, AlertCircle, Loader } from 'lucide-react';
import { artifactApi } from '../services/artifactApi';

const FORMAT_ICONS = {
  pdf: FileText,
  docx: FileText,
  xlsx: FileSpreadsheet,
  pptx: Presentation,
};

const FORMAT_COLORS = {
  pdf: 'text-red-400',
  docx: 'text-blue-400',
  xlsx: 'text-green-400',
  pptx: 'text-orange-400',
};

const STATUS_ICONS = {
  ready: CheckCircle,
  generating: Loader,
  failed: AlertCircle,
  deleted: Trash2,
  expired: Clock,
};

const STATUS_COLORS = {
  ready: 'text-green-400',
  generating: 'text-yellow-400',
  failed: 'text-red-400',
  deleted: 'text-gray-500',
  expired: 'text-gray-500',
};

function formatFileSize(bytes) {
  if (!bytes || bytes === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`;
}

function ArtifactCard({ artifact, onDelete, onDownload, downloading }) {
  const FormatIcon = FORMAT_ICONS[artifact.format] || File;
  const StatusIcon = STATUS_ICONS[artifact.status] || Clock;
  const formatColor = FORMAT_COLORS[artifact.format] || 'text-gray-400';
  const statusColor = STATUS_COLORS[artifact.status] || 'text-gray-400';
  const isDownloading = downloading === artifact.id;

  return (
    <div className="group bg-[#080808] border border-white/[0.06] hover:border-white/[0.15] p-4 transition-all flex flex-col justify-between space-y-3">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FormatIcon className={`w-4 h-4 ${formatColor}`} />
            <span className="text-[10px] uppercase font-mono text-gray-500">{artifact.format}</span>
          </div>
          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            {artifact.status === 'ready' && (
              <>
                <button
                  onClick={() => onDownload(artifact)}
                  disabled={isDownloading}
                  className="p-1 text-gray-500 hover:text-white transition-colors disabled:opacity-40"
                  title={isDownloading ? 'Downloading...' : 'Download'}
                >
                  {isDownloading ? <Loader className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                </button>
                <button
                  onClick={() => onDelete(artifact.id)}
                  className="p-1 text-gray-500 hover:text-red-400 transition-colors"
                  title="Delete"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </>
            )}
          </div>
        </div>
        <p className="text-xs text-gray-300 leading-relaxed break-words font-medium">{artifact.title}</p>
        <p className="text-[10px] text-gray-600 truncate">{artifact.filename}</p>
      </div>
      <div className="pt-2 border-t border-white/[0.04] flex items-center justify-between text-[10px] text-gray-600">
        <div className="flex items-center gap-2">
          <StatusIcon className={`w-3 h-3 ${statusColor}`} />
          <span className={statusColor}>{artifact.status}</span>
        </div>
        <div className="flex items-center gap-3">
          <span>{formatFileSize(artifact.size_bytes)}</span>
          <span>{new Date(artifact.created_at).toLocaleDateString()}</span>
        </div>
      </div>
    </div>
  );
}

function GenerateModal({ isOpen, onClose, onGenerate, templates }) {
  const [format, setFormat] = useState('pdf');
  const [title, setTitle] = useState('');
  const [subtitle, setSubtitle] = useState('');
  const [content, setContent] = useState('');
  const [selectedTemplate, setSelectedTemplate] = useState('');
  const [generating, setGenerating] = useState(false);
  const [progress, setProgress] = useState('');

  if (!isOpen) return null;

  const handleGenerate = async () => {
    if (!title.trim()) return;
    setGenerating(true);
    setProgress('Preparing content...');
    try {
      await onGenerate({
        format,
        title: title.trim(),
        subtitle: subtitle.trim() || undefined,
        content: content.trim() || undefined,
        template_id: selectedTemplate || undefined,
        options: { include_toc: true, include_sources: true },
      });
      onClose();
    } catch (e) {
      setProgress(`Error: ${e.message}`);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm">
      <div className="w-full max-w-lg bg-[#080808] border border-white/[0.12] shadow-2xl max-h-[85vh] flex flex-col">
        <div className="flex items-center justify-between px-5 py-4 border-b border-white/[0.08]">
          <div className="flex items-center gap-2">
            <Plus className="w-4 h-4 text-purple-400" />
            <h3 className="text-sm font-medium text-white">Generate Artifact</h3>
          </div>
          <button onClick={onClose} className="p-1 text-gray-500 hover:text-white transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          <div>
            <label className="block text-[10px] text-gray-500 uppercase tracking-wider mb-1.5">Format</label>
            <div className="flex gap-2">
              {['pdf', 'docx', 'xlsx', 'pptx'].map((f) => {
                const Icon = FORMAT_ICONS[f];
                return (
                  <button
                    key={f}
                    onClick={() => setFormat(f)}
                    className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono border transition-colors ${
                      format === f
                        ? 'border-purple-500/50 bg-purple-500/10 text-purple-300'
                        : 'border-white/[0.08] text-gray-500 hover:text-gray-300 hover:border-white/[0.15]'
                    }`}
                  >
                    <Icon className="w-3 h-3" />
                    {f.toUpperCase()}
                  </button>
                );
              })}
            </div>
          </div>
          <div>
            <label className="block text-[10px] text-gray-500 uppercase tracking-wider mb-1.5">Title *</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Document title..."
              className="w-full px-3 py-2 bg-black border border-white/[0.08] text-sm text-white placeholder-gray-600 focus:outline-none focus:border-white/[0.2]"
            />
          </div>
          <div>
            <label className="block text-[10px] text-gray-500 uppercase tracking-wider mb-1.5">Subtitle</label>
            <input
              type="text"
              value={subtitle}
              onChange={(e) => setSubtitle(e.target.value)}
              placeholder="Optional subtitle..."
              className="w-full px-3 py-2 bg-black border border-white/[0.08] text-sm text-white placeholder-gray-600 focus:outline-none focus:border-white/[0.2]"
            />
          </div>
          {templates.length > 0 && (
            <div>
              <label className="block text-[10px] text-gray-500 uppercase tracking-wider mb-1.5">Template</label>
              <select
                value={selectedTemplate}
                onChange={(e) => setSelectedTemplate(e.target.value)}
                className="w-full px-3 py-2 bg-black border border-white/[0.08] text-sm text-white focus:outline-none focus:border-white/[0.2]"
              >
                <option value="">No template</option>
                {templates.map((t) => (
                  <option key={t.id} value={t.id}>{t.name}</option>
                ))}
              </select>
            </div>
          )}
          <div>
            <label className="block text-[10px] text-gray-500 uppercase tracking-wider mb-1.5">Content</label>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Describe the content to generate, or paste your content here..."
              rows={5}
              className="w-full px-3 py-2 bg-black border border-white/[0.08] text-sm text-white placeholder-gray-600 focus:outline-none focus:border-white/[0.2] resize-none"
            />
          </div>
          {progress && (
            <p className="text-xs text-yellow-400 font-mono">{progress}</p>
          )}
        </div>
        <div className="px-5 py-3 border-t border-white/[0.08] flex justify-end gap-2">
          <button
            onClick={onClose}
            className="px-4 py-1.5 text-xs text-gray-400 hover:text-white border border-white/[0.08] hover:border-white/[0.15] transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleGenerate}
            disabled={!title.trim() || generating}
            className="px-4 py-1.5 text-xs text-white bg-purple-600 hover:bg-purple-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            {generating ? 'Generating...' : 'Generate'}
          </button>
        </div>
      </div>
    </div>
  );
}

export function ArtifactsPage() {
  const [artifacts, setArtifacts] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [showGenerate, setShowGenerate] = useState(false);
  const [templates, setTemplates] = useState([]);

  const loadArtifacts = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await artifactApi.listArtifacts({ limit: 50 });
      setArtifacts(data?.items ?? []);
      setTotal(data?.total ?? 0);
    } catch (e) {
      setError('Failed to load artifacts: ' + e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadTemplates = useCallback(async () => {
    try {
      const data = await artifactApi.getTemplates();
      setTemplates(data ?? []);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => {
    loadArtifacts();
    loadTemplates();
  }, [loadArtifacts, loadTemplates]);

  const handleDelete = async (artifactId) => {
    if (!confirm('Delete this artifact?')) return;
    try {
      await artifactApi.deleteArtifact(artifactId);
      setArtifacts((prev) => prev.filter((a) => a.id !== artifactId));
      setTotal((prev) => prev - 1);
    } catch (e) {
      setError('Failed to delete: ' + e.message);
    }
  };

  const [downloading, setDownloading] = useState(null);

  const handleDownload = async (artifact) => {
    setDownloading(artifact.id);
    try {
      await artifactApi.downloadArtifact(artifact.id, artifact.filename);
    } catch (e) {
      setError('Download failed: ' + e.message);
    } finally {
      setDownloading(null);
    }
  };

  const handleGenerate = async (data) => {
    const result = await artifactApi.generateArtifact(data);
    if (result.artifact) {
      setArtifacts((prev) => [result.artifact, ...prev]);
      setTotal((prev) => prev + 1);
    }
    return result;
  };

  const filtered = artifacts.filter((a) =>
    a.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    a.filename.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex flex-col h-screen bg-black text-[#F5F5F5] overflow-hidden">
      <header className="flex items-center justify-between px-6 py-4 border-b border-white/[0.08]">
        <div className="flex items-center gap-3">
          <FileText className="w-5 h-5 text-purple-400" />
          <div>
            <h1 className="text-sm font-medium text-white">Artifacts</h1>
            <p className="text-[10px] text-gray-600">{total} generated files</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-600" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search..."
              className="pl-8 pr-3 py-1.5 bg-[#080808] border border-white/[0.08] text-xs text-white placeholder-gray-600 focus:outline-none focus:border-white/[0.2] w-48"
            />
          </div>
          <button
            onClick={loadArtifacts}
            className="p-1.5 text-gray-500 hover:text-white border border-white/[0.08] hover:border-white/[0.15] transition-colors"
            title="Refresh"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setShowGenerate(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-white bg-purple-600 hover:bg-purple-500 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            Generate
          </button>
        </div>
      </header>

      <div className="flex-1 overflow-y-auto p-6">
        {error && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
            {error}
          </div>
        )}

        {loading && artifacts.length === 0 ? (
          <div className="flex items-center justify-center h-40">
            <RefreshCw className="w-5 h-5 text-gray-600 animate-spin" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-40 text-center">
            <FileText className="w-8 h-8 text-gray-700 mb-3" />
            <p className="text-sm text-gray-500">No artifacts yet</p>
            <p className="text-[10px] text-gray-600 mt-1">Generate your first document to get started</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {filtered.map((artifact) => (
              <ArtifactCard
                key={artifact.id}
                artifact={artifact}
                onDelete={handleDelete}
                onDownload={handleDownload}
                downloading={downloading}
              />
            ))}
          </div>
        )}
      </div>

      <GenerateModal
        isOpen={showGenerate}
        onClose={() => setShowGenerate(false)}
        onGenerate={handleGenerate}
        templates={templates}
      />
    </div>
  );
}
