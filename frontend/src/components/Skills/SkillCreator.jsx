import React, { useState } from 'react';
import { ArrowLeft, Plus, X } from 'lucide-react';

const CATEGORIES = [
  { value: 'research', label: 'Research' },
  { value: 'coding', label: 'Coding' },
  { value: 'document', label: 'Document' },
  { value: 'data_analysis', label: 'Data Analysis' },
  { value: 'writing', label: 'Writing' },
  { value: 'verification', label: 'Verification' },
  { value: 'productivity', label: 'Productivity' },
  { value: 'general', label: 'General' },
];

export function SkillCreator({ onBack, onCreated }) {
  const [form, setForm] = useState({
    name: '',
    description: '',
    category: 'general',
    version: '1.0.0',
    required_tools: [],
    required_agents: [],
    input_schema: {},
    output_schema: {},
    max_depth: 3,
    max_retries: 3,
    timeout_seconds: 300,
  });
  const [toolInput, setToolInput] = useState('');
  const [agentInput, setAgentInput] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [validation, setValidation] = useState(null);

  const handleValidate = async () => {
    try {
      const token = localStorage.getItem('nova_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;

      const res = await fetch('/api/skills/validate', {
        method: 'POST',
        headers,
        body: JSON.stringify(form),
      });
      const data = await res.json();
      setValidation(data);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setError('');
    try {
      const token = localStorage.getItem('nova_token');
      const headers = { 'Content-Type': 'application/json' };
      if (token) headers['Authorization'] = `Bearer ${token}`;

      const res = await fetch('/api/skills', {
        method: 'POST',
        headers,
        body: JSON.stringify(form),
      });

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data?.error?.message || 'Failed to create skill');
      }

      onCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const addTool = () => {
    if (toolInput.trim() && !form.required_tools.includes(toolInput.trim())) {
      setForm({ ...form, required_tools: [...form.required_tools, toolInput.trim()] });
      setToolInput('');
    }
  };

  const removeTool = (t) => {
    setForm({ ...form, required_tools: form.required_tools.filter((x) => x !== t) });
  };

  const addAgent = () => {
    if (agentInput.trim() && !form.required_agents.includes(agentInput.trim())) {
      setForm({ ...form, required_agents: [...form.required_agents, agentInput.trim()] });
      setAgentInput('');
    }
  };

  const removeAgent = (a) => {
    setForm({ ...form, required_agents: form.required_agents.filter((x) => x !== a) });
  };

  return (
    <div>
      <button onClick={onBack} className="flex items-center gap-2 text-gray-400 hover:text-white text-sm mb-4 transition-colors">
        <ArrowLeft className="w-4 h-4" />
        Back to Skills
      </button>

      <div className="bg-white/[0.03] border border-white/[0.08] rounded-xl p-6">
        <h2 className="text-xl font-semibold text-white mb-4">Create Skill</h2>

        {error && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm">{error}</div>
        )}

        {validation && (
          <div className={`mb-4 p-3 rounded-lg text-sm ${validation.valid ? 'bg-green-500/10 border border-green-500/20 text-green-400' : 'bg-red-500/10 border border-red-500/20 text-red-400'}`}>
            {validation.valid ? 'Validation passed' : validation.errors.map((e, i) => <div key={i}>{e.message}</div>)}
          </div>
        )}

        <div className="space-y-4">
          <Field label="Name" required>
            <input
              type="text"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="My Custom Skill"
              className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-white/20"
            />
          </Field>

          <Field label="Description" required>
            <textarea
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="What this skill does..."
              className="w-full h-20 bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-white/20 resize-none"
            />
          </Field>

          <div className="grid grid-cols-2 gap-4">
            <Field label="Category">
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20"
              >
                {CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value} className="bg-black">{c.label}</option>
                ))}
              </select>
            </Field>
            <Field label="Version">
              <input
                type="text"
                value={form.version}
                onChange={(e) => setForm({ ...form, version: e.target.value })}
                className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20"
              />
            </Field>
          </div>

          <Field label="Required Tools">
            <div className="flex gap-2">
              <input
                type="text"
                value={toolInput}
                onChange={(e) => setToolInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addTool())}
                placeholder="tool_name"
                className="flex-1 bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-white/20"
              />
              <button onClick={addTool} className="px-3 py-2 bg-white/[0.08] rounded-lg text-white text-sm hover:bg-white/[0.12]">
                <Plus className="w-4 h-4" />
              </button>
            </div>
            <div className="flex flex-wrap gap-2 mt-2">
              {form.required_tools.map((t) => (
                <Tag key={t} label={t} onRemove={() => removeTool(t)} />
              ))}
            </div>
          </Field>

          <Field label="Required Agents">
            <div className="flex gap-2">
              <input
                type="text"
                value={agentInput}
                onChange={(e) => setAgentInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addAgent())}
                placeholder="agent_type"
                className="flex-1 bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-white/20"
              />
              <button onClick={addAgent} className="px-3 py-2 bg-white/[0.08] rounded-lg text-white text-sm hover:bg-white/[0.12]">
                <Plus className="w-4 h-4" />
              </button>
            </div>
            <div className="flex flex-wrap gap-2 mt-2">
              {form.required_agents.map((a) => (
                <Tag key={a} label={a} onRemove={() => removeAgent(a)} />
              ))}
            </div>
          </Field>

          <div className="grid grid-cols-3 gap-4">
            <Field label="Max Depth">
              <input
                type="number"
                value={form.max_depth}
                onChange={(e) => setForm({ ...form, max_depth: parseInt(e.target.value) || 3 })}
                min={1}
                max={10}
                className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20"
              />
            </Field>
            <Field label="Max Retries">
              <input
                type="number"
                value={form.max_retries}
                onChange={(e) => setForm({ ...form, max_retries: parseInt(e.target.value) || 3 })}
                min={0}
                max={10}
                className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20"
              />
            </Field>
            <Field label="Timeout (s)">
              <input
                type="number"
                value={form.timeout_seconds}
                onChange={(e) => setForm({ ...form, timeout_seconds: parseFloat(e.target.value) || 300 })}
                min={1}
                max={3600}
                className="w-full bg-white/[0.03] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20"
              />
            </Field>
          </div>
        </div>

        <div className="flex gap-3 mt-6">
          <button
            onClick={handleValidate}
            className="px-4 py-2 bg-white/[0.05] hover:bg-white/[0.08] text-gray-300 rounded-lg text-sm transition-colors border border-white/[0.08]"
          >
            Validate
          </button>
          <button
            onClick={handleSave}
            disabled={saving || !form.name || !form.description}
            className="px-4 py-2 bg-white/[0.1] hover:bg-white/[0.15] text-white rounded-lg text-sm font-medium transition-colors border border-white/[0.08] disabled:opacity-40"
          >
            {saving ? 'Creating...' : 'Create Skill'}
          </button>
        </div>
      </div>
    </div>
  );
}

function Field({ label, required, children }) {
  return (
    <div>
      <label className="block text-xs text-gray-400 mb-1">
        {label} {required && <span className="text-red-400">*</span>}
      </label>
      {children}
    </div>
  );
}

function Tag({ label, onRemove }) {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-white/[0.06] text-gray-300 text-xs border border-white/[0.08]">
      {label}
      <button onClick={onRemove} className="text-gray-500 hover:text-white">
        <X className="w-3 h-3" />
      </button>
    </span>
  );
}
