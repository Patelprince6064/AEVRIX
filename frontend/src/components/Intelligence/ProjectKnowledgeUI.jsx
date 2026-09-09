import React, { useState, useEffect } from 'react';
import { FolderOpen, Plus, Search, FileText, CheckCircle, Clock, Lightbulb, GitBranch } from 'lucide-react';
import { api } from '../../services/api';

export default function ProjectKnowledgeUI() {
  const [projects, setProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  const [stats, setStats] = useState(null);
  const [entities, setEntities] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [showCreate, setShowCreate] = useState(false);
  const [newProject, setNewProject] = useState({ name: '', description: '' });
  const [loading, setLoading] = useState(true);

  useEffect(() => { fetchProjects(); }, []);

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const res = await api.get('/api/projects');
      setProjects(res.data || []);
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  const selectProject = async (project) => {
    setSelectedProject(project);
    try {
      const [statsRes, entitiesRes] = await Promise.all([
        api.get(`/api/projects/${project.id}/stats`),
        api.get(`/api/projects/${project.id}/entities`),
      ]);
      setStats(statsRes.data);
      setEntities(entitiesRes.data || []);
    } catch (e) { console.error(e); }
  };

  const searchKnowledge = async () => {
    if (!selectedProject || !searchQuery.trim()) return;
    try {
      const res = await api.post(`/api/projects/${selectedProject.id}/search`, { query: searchQuery });
      setEntities(res.data.entities || []);
    } catch (e) { console.error(e); }
  };

  const createProject = async () => {
    if (!newProject.name.trim()) return;
    try {
      await api.post('/api/projects', newProject);
      setNewProject({ name: '', description: '' });
      setShowCreate(false);
      fetchProjects();
    } catch (e) { console.error(e); }
  };

  const entityIcons = { document: <FileText size={14} />, decision: <CheckCircle size={14} />, task: <Clock size={14} />, technology: <Lightbulb size={14} />, workflow: <GitBranch size={14} /> };

  return (
    <div className="flex h-full">
      <div className="w-72 border-r p-4 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold">Projects</h2>
          <button onClick={() => setShowCreate(true)} className="p-1 hover:bg-gray-100 rounded"><Plus size={18} /></button>
        </div>
        {showCreate && (
          <div className="space-y-2 p-2 bg-gray-50 dark:bg-gray-800 rounded">
            <input value={newProject.name} onChange={e => setNewProject(p => ({ ...p, name: e.target.value }))} placeholder="Project name" className="w-full px-2 py-1 text-sm border rounded" />
            <input value={newProject.description} onChange={e => setNewProject(p => ({ ...p, description: e.target.value }))} placeholder="Description" className="w-full px-2 py-1 text-sm border rounded" />
            <div className="flex gap-1">
              <button onClick={createProject} className="px-2 py-1 text-xs bg-blue-600 text-white rounded">Create</button>
              <button onClick={() => setShowCreate(false)} className="px-2 py-1 text-xs bg-gray-200 rounded">Cancel</button>
            </div>
          </div>
        )}
        <div className="space-y-1">
          {projects.map(p => (
            <button key={p.id} onClick={() => selectProject(p)} className={`w-full text-left p-2 rounded text-sm ${selectedProject?.id === p.id ? 'bg-blue-100 dark:bg-blue-900/30' : 'hover:bg-gray-100'}`}>
              <FolderOpen size={14} className="inline mr-1" />{p.name}
            </button>
          ))}
          {projects.length === 0 && <div className="text-sm text-gray-400">No projects yet</div>}
        </div>
      </div>

      <div className="flex-1 p-4 space-y-4">
        {selectedProject ? (
          <>
            <h2 className="text-xl font-bold">{selectedProject.name}</h2>
            {stats && (
              <div className="grid grid-cols-3 gap-3">
                <div className="p-3 bg-blue-50 rounded border text-center"><div className="text-2xl font-bold">{stats.document_count}</div><div className="text-xs">Documents</div></div>
                <div className="p-3 bg-green-50 rounded border text-center"><div className="text-2xl font-bold">{stats.decision_count}</div><div className="text-xs">Decisions</div></div>
                <div className="p-3 bg-purple-50 rounded border text-center"><div className="text-2xl font-bold">{stats.task_count}</div><div className="text-xs">Tasks</div></div>
              </div>
            )}
            <div className="flex gap-2">
              <input value={searchQuery} onChange={e => setSearchQuery(e.target.value)} placeholder="Search project knowledge..." className="flex-1 px-3 py-2 border rounded" onKeyDown={e => e.key === 'Enter' && searchKnowledge()} />
              <button onClick={searchKnowledge} className="px-4 py-2 bg-blue-600 text-white rounded"><Search size={16} /></button>
            </div>
            <div className="space-y-2">
              {entities.map((e, i) => (
                <div key={e.id || i} className="p-3 bg-white dark:bg-gray-800 rounded border">
                  <div className="flex items-center gap-2 mb-1">
                    {entityIcons[e.entity_type] || <FileText size={14} />}
                    <span className="font-semibold text-sm">{e.name}</span>
                    <span className="text-xs px-2 py-0.5 bg-gray-100 dark:bg-gray-700 rounded">{e.entity_type}</span>
                  </div>
                  {e.content && <div className="text-sm text-gray-600 mt-1">{e.content}</div>}
                </div>
              ))}
            </div>
          </>
        ) : (
          <div className="flex items-center justify-center h-full text-gray-400">Select a project to view its knowledge</div>
        )}
      </div>
    </div>
  );
}
