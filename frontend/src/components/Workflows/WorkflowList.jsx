import React, { useState, useEffect } from 'react';
import { Plus, Filter, LayoutTemplate } from 'lucide-react';
import WorkflowCard from './WorkflowCard';
import WorkflowBuilder from './WorkflowBuilder';
import ExecutionDetails from './ExecutionDetails';

const STATUS_TABS = ['all', 'active', 'paused', 'failed', 'draft', 'completed'];

export default function WorkflowList() {
  const [workflows, setWorkflows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('all');
  const [showBuilder, setShowBuilder] = useState(false);
  const [editWorkflow, setEditWorkflow] = useState(null);
  const [viewExecution, setViewExecution] = useState(null);
  const [templates, setTemplates] = useState([]);
  const [showTemplates, setShowTemplates] = useState(false);

  useEffect(() => { loadWorkflows(); }, [activeTab]);
  useEffect(() => { loadTemplates(); }, []);

  const loadWorkflows = async () => {
    setLoading(true);
    try {
      const params = activeTab !== 'all' ? `?status=${activeTab}` : '';
      const response = await fetch(`/api/workflows${params}`);
      const data = await response.json();
      setWorkflows(data.workflows || []);
    } catch (err) {
      console.error('Failed to load workflows:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadTemplates = async () => {
    try {
      const response = await fetch('/api/workflows/templates');
      const data = await response.json();
      setTemplates(data.templates || []);
    } catch (err) {
      console.error('Failed to load templates:', err);
    }
  };

  const handleCreateFromTemplate = async (templateId) => {
    try {
      const resp = await fetch(`/api/workflows/templates/${templateId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      if (resp.ok) {
        setShowTemplates(false);
        loadWorkflows();
      }
    } catch (err) {
      console.error('Failed to create from template:', err);
    }
  };

  if (viewExecution) {
    return (
      <ExecutionDetails
        execution={viewExecution}
        onBack={() => setViewExecution(null)}
      />
    );
  }

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-white">Workflows</h2>
        <div className="flex gap-2">
          <button
            onClick={() => setShowTemplates(true)}
            className="flex items-center gap-2 px-4 py-2 bg-gray-600 hover:bg-gray-500 text-white rounded-lg text-sm"
          >
            <LayoutTemplate size={16} /> Templates
          </button>
          <button
            onClick={() => { setEditWorkflow(null); setShowBuilder(true); }}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm"
          >
            <Plus size={16} /> Create Workflow
          </button>
        </div>
      </div>

      <div className="flex gap-2 mb-4 flex-wrap">
        {STATUS_TABS.map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-3 py-1.5 rounded text-sm capitalize transition-colors ${
              activeTab === tab ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-gray-400 text-center py-12">Loading workflows...</div>
      ) : workflows.length === 0 ? (
        <div className="text-gray-400 text-center py-12">
          <p className="text-lg mb-2">No workflows yet</p>
          <p className="text-sm mb-4">Create your first workflow or use a template</p>
          <button
            onClick={() => setShowTemplates(true)}
            className="text-blue-400 hover:text-blue-300 text-sm"
          >
            Browse Templates
          </button>
        </div>
      ) : (
        <div className="grid gap-4">
          {workflows.map(wf => (
            <WorkflowCard
              key={wf.id}
              workflow={wf}
              onUpdate={loadWorkflows}
              onEdit={(wf) => { setEditWorkflow(wf); setShowBuilder(true); }}
              onViewExecution={(exec) => setViewExecution(exec)}
            />
          ))}
        </div>
      )}

      {showBuilder && (
        <WorkflowBuilder
          editWorkflow={editWorkflow}
          onClose={() => { setShowBuilder(false); setEditWorkflow(null); loadWorkflows(); }}
        />
      )}

      {showTemplates && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
          <div className="bg-gray-800 rounded-lg w-full max-w-lg max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between p-4 border-b border-gray-700">
              <h3 className="text-lg font-semibold text-white">Workflow Templates</h3>
              <button onClick={() => setShowTemplates(false)} className="text-gray-400 hover:text-white text-xl">&times;</button>
            </div>
            <div className="p-4 space-y-3">
              {templates.length === 0 ? (
                <p className="text-gray-400 text-center py-4">No templates available</p>
              ) : (
                templates.map(t => (
                  <div key={t.id} className="bg-gray-700 rounded-lg p-4 flex items-center justify-between">
                    <div>
                      <h4 className="text-white font-medium">{t.name}</h4>
                      <p className="text-gray-400 text-sm">{t.description}</p>
                    </div>
                    <button
                      onClick={() => handleCreateFromTemplate(t.id)}
                      className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white text-sm rounded"
                    >
                      Use
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
