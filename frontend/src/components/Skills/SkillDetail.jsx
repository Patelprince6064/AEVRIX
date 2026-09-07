import React, { useState } from 'react';
import { ArrowLeft, Play, Pause, Trash2, Edit3, Shield, Wrench, Bot, CheckCircle, XCircle } from 'lucide-react';

export function SkillDetail({ skill, onBack, onExecute, onRefresh }) {
  const [executing, setExecuting] = useState(false);
  const [inputData, setInputData] = useState('');
  const [enabling, setEnabling] = useState(false);

  const handleExecute = async () => {
    setExecuting(true);
    try {
      const token = localStorage.getItem('nova_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;

      let input = {};
      if (inputData.trim()) {
        try {
          input = JSON.parse(inputData);
        } catch {
          input = { query: inputData };
        }
      }

      const res = await fetch(`/api/skills/${skill.id}/execute`, {
        method: 'POST',
        headers,
        body: JSON.stringify({ input }),
      });

      const data = await res.json();
      onExecute(data);
    } catch (err) {
      onExecute({ status: 'failed', error: err.message });
    } finally {
      setExecuting(false);
    }
  };

  const handleToggle = async () => {
    setEnabling(true);
    try {
      const token = localStorage.getItem('nova_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;

      const endpoint = skill.enabled ? 'disable' : 'enable';
      await fetch(`/api/skills/${skill.id}/${endpoint}`, {
        method: 'POST',
        headers,
      });
      onRefresh();
    } catch (err) {
      console.error('Toggle failed:', err);
    } finally {
      setEnabling(false);
    }
  };

  const handleDelete = async () => {
    if (skill.is_system) return;
    if (!window.confirm('Delete this skill?')) return;

    try {
      const token = localStorage.getItem('nova_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;

      await fetch(`/api/skills/${skill.id}`, { method: 'DELETE', headers });
      onBack();
      onRefresh();
    } catch (err) {
      console.error('Delete failed:', err);
    }
  };

  return (
    <div>
      <button onClick={onBack} className="flex items-center gap-2 text-gray-400 hover:text-white text-sm mb-4 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        Back to Skills
      </button>

      <div className="bg-white/[0.03] border border-white/[0.08] rounded-xl p-6">
        <div className="flex items-start justify-between mb-4">
          <div>
            <h2 className="text-xl font-semibold text-white">{skill.name}</h2>
            <p className="text-gray-400 text-sm mt-1">{skill.description}</p>
          </div>
          <div className="flex items-center gap-2">
            {!skill.is_system && (
              <>
                <button
                  onClick={handleToggle}
                  disabled={enabling}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    skill.enabled
                      ? 'bg-yellow-500/10 text-yellow-400 hover:bg-yellow-500/20 border border-yellow-500/20'
                      : 'bg-green-500/10 text-green-400 hover:bg-green-500/20 border border-green-500/20'
                  }`}
                >
                  {skill.enabled ? 'Disable' : 'Enable'}
                </button>
                <button
                  onClick={handleDelete}
                  className="p-1.5 text-gray-400 hover:text-red-400 rounded-lg hover:bg-red-500/10 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
          <InfoPill label="Category" value={skill.category} />
          <InfoPill label="Version" value={`v${skill.version}`} />
          <InfoPill label="Status" value={skill.status} />
          <InfoPill label="Owner" value={skill.owner} />
        </div>

        {skill.required_agents && skill.required_agents.length > 0 && (
          <Section title="Required Agents" icon={<Bot className="w-3.5 h-3.5" />}>
            <div className="flex flex-wrap gap-2">
              {skill.required_agents.map((a) => (
                <span key={a} className="px-2 py-1 rounded-md bg-blue-500/10 text-blue-400 text-xs border border-blue-500/20">{a}</span>
              ))}
            </div>
          </Section>
        )}

        {skill.required_tools && skill.required_tools.length > 0 && (
          <Section title="Required Tools" icon={<Wrench className="w-3.5 h-3.5" />}>
            <div className="flex flex-wrap gap-2">
              {skill.required_tools.map((t) => (
                <span key={t} className="px-2 py-1 rounded-md bg-green-500/10 text-green-400 text-xs border border-green-500/20">{t}</span>
              ))}
            </div>
          </Section>
        )}

        {skill.permissions && Object.keys(skill.permissions).length > 0 && (
          <Section title="Permissions" icon={<Shield className="w-3.5 h-3.5" />}>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <span className="text-gray-500">Max Model Calls:</span>
                <span className="text-gray-300 ml-2">{skill.permissions.max_model_calls}</span>
              </div>
              <div>
                <span className="text-gray-500">Max Tool Calls:</span>
                <span className="text-gray-300 ml-2">{skill.permissions.max_tool_calls}</span>
              </div>
            </div>
          </Section>
        )}

        <div className="mt-6 border-t border-white/[0.06] pt-4">
          <h3 className="text-sm font-medium text-white mb-2">Execute Skill</h3>
          <textarea
            value={inputData}
            onChange={(e) => setInputData(e.target.value)}
            placeholder='{"topic": "AI agents"} or just type your request...'
            className="w-full h-24 bg-white/[0.03] border border-white/[0.08] rounded-lg p-3 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-white/20 resize-none font-mono"
          />
          <button
            onClick={handleExecute}
            disabled={executing}
            className="mt-2 flex items-center gap-2 px-4 py-2 bg-white/[0.08] hover:bg-white/[0.12] text-white rounded-lg text-sm font-medium transition-colors border border-white/[0.08] disabled:opacity-50"
          >
            {executing ? (
              <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
            ) : (
              <Play className="w-4 h-4" />
            )}
            {executing ? 'Executing...' : 'Run Skill'}
          </button>
        </div>
      </div>
    </div>
  );
}

function InfoPill({ label, value }) {
  return (
    <div className="px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.06]">
      <div className="text-[10px] text-gray-500 uppercase tracking-wider">{label}</div>
      <div className="text-sm text-white mt-0.5">{value}</div>
    </div>
  );
}

function Section({ title, icon, children }) {
  return (
    <div className="mb-4">
      <div className="flex items-center gap-2 text-xs text-gray-400 mb-2">
        {icon}
        {title}
      </div>
      {children}
    </div>
  );
}
