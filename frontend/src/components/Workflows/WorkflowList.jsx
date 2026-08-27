import React, { useState, useEffect } from 'react';
import { Plus, Filter } from 'lucide-react';
import WorkflowCard from './WorkflowCard';
import WorkflowBuilder from './WorkflowBuilder';

const STATUS_TABS = ['all', 'active', 'paused', 'failed', 'draft'];

export default function WorkflowList() {
  const [workflows, setWorkflows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('all');
  const [showBuilder, setShowBuilder] = useState(false);

  useEffect(() => { loadWorkflows(); }, [activeTab]);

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

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-white">Workflows</h2>
        <button
          onClick={() => setShowBuilder(true)}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg"
        >
          <Plus size={16} /> Create Workflow
        </button>
      </div>

      <div className="flex gap-2 mb-4">
        {STATUS_TABS.map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-3 py-1.5 rounded text-sm capitalize ${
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
          <p className="text-sm">Create your first workflow to get started</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {workflows.map(wf => (
            <WorkflowCard key={wf.id} workflow={wf} onUpdate={loadWorkflows} />
          ))}
        </div>
      )}

      {showBuilder && (
        <WorkflowBuilder onClose={() => { setShowBuilder(false); loadWorkflows(); }} />
      )}
    </div>
  );
}
