import React, { useState } from 'react';
import { X, Plus, Trash2, Play, Check } from 'lucide-react';

const AGENT_TYPES = ['general', 'research', 'coding', 'data_analysis', 'file', 'browser', 'writing', 'planning', 'verification'];
const SCHEDULE_OPTIONS = ['daily', 'weekly', 'monthly', 'hourly'];

export default function WorkflowBuilder({ onClose, editWorkflow = null }) {
  const [name, setName] = useState(editWorkflow?.name || '');
  const [description, setDescription] = useState(editWorkflow?.description || '');
  const [triggerType, setTriggerType] = useState(editWorkflow?.trigger?.type || 'schedule');
  const [scheduleFreq, setScheduleFreq] = useState(editWorkflow?.trigger?.schedule_frequency || 'daily');
  const [scheduleTime, setScheduleTime] = useState(editWorkflow?.trigger?.schedule_time || '08:00');
  const [steps, setSteps] = useState(editWorkflow?.steps || []);
  const [requiresApproval, setRequiresApproval] = useState(false);
  const [saving, setSaving] = useState(false);

  const addStep = () => setSteps([...steps, { step_id: `step_${steps.length + 1}`, agent_type: 'research', task_description: '' }]);
  const removeStep = (idx) => setSteps(steps.filter((_, i) => i !== idx));
  const updateStep = (idx, field, value) => {
    const updated = [...steps];
    updated[idx] = { ...updated[idx], [field]: value };
    setSteps(updated);
  };

  const handleSave = async (activate = false) => {
    if (!name.trim() || steps.length === 0) return;
    setSaving(true);
    try {
      const body = {
        name, description,
        trigger: { type: triggerType, schedule_frequency: scheduleFreq, schedule_time: scheduleTime },
        steps: steps.map((s, i) => ({ ...s, step_id: `step_${i + 1}` })),
        permissions: { requires_approval_for: requiresApproval ? ['external_publish'] : [] },
      };
      const url = editWorkflow ? `/api/workflows/${editWorkflow.id}` : '/api/workflows';
      const method = editWorkflow ? 'PATCH' : 'POST';
      const resp = await fetch(url, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const wf = await resp.json();
      if (activate && wf.id) {
        await fetch(`/api/workflows/${wf.id}/activate`, { method: 'POST' });
      }
      onClose?.();
    } catch (err) {
      console.error('Save failed:', err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-800 rounded-lg w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <h3 className="text-lg font-semibold text-white">{editWorkflow ? 'Edit' : 'Create'} Workflow</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white"><X size={20} /></button>
        </div>

        <div className="p-4 space-y-4">
          <div>
            <label className="block text-sm text-gray-300 mb-1">Name</label>
            <input value={name} onChange={e => setName(e.target.value)} placeholder="Daily AI News"
              className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-sm text-gray-300 mb-1">Description</label>
            <textarea value={description} onChange={e => setDescription(e.target.value)} rows={2}
              className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm" />
          </div>

          <div className="border border-gray-700 rounded p-3">
            <h4 className="text-sm font-medium text-gray-300 mb-2">WHEN</h4>
            <div className="flex gap-3">
              <select value={triggerType} onChange={e => setTriggerType(e.target.value)}
                className="bg-gray-700 text-white rounded px-3 py-2 text-sm">
                <option value="schedule">Schedule</option>
                <option value="condition">Condition</option>
                <option value="manual">Manual</option>
              </select>
              {triggerType === 'schedule' && (
                <>
                  <select value={scheduleFreq} onChange={e => setScheduleFreq(e.target.value)}
                    className="bg-gray-700 text-white rounded px-3 py-2 text-sm">
                    {SCHEDULE_OPTIONS.map(f => <option key={f} value={f}>{f}</option>)}
                  </select>
                  <input type="time" value={scheduleTime} onChange={e => setScheduleTime(e.target.value)}
                    className="bg-gray-700 text-white rounded px-3 py-2 text-sm" />
                </>
              )}
            </div>
          </div>

          <div className="border border-gray-700 rounded p-3">
            <div className="flex items-center justify-between mb-2">
              <h4 className="text-sm font-medium text-gray-300">DO ({steps.length} steps)</h4>
              <button onClick={addStep} className="text-blue-400 hover:text-blue-300 text-sm flex items-center gap-1">
                <Plus size={14} /> Add Step
              </button>
            </div>
            {steps.map((step, i) => (
              <div key={i} className="flex gap-2 mb-2 items-center">
                <span className="text-gray-500 text-sm w-6">{i + 1}.</span>
                <select value={step.agent_type} onChange={e => updateStep(i, 'agent_type', e.target.value)}
                  className="bg-gray-700 text-white rounded px-2 py-1.5 text-sm w-36">
                  {AGENT_TYPES.map(a => <option key={a} value={a}>{a}</option>)}
                </select>
                <input value={step.task_description} onChange={e => updateStep(i, 'task_description', e.target.value)}
                  placeholder="Task description..." className="flex-1 bg-gray-700 text-white rounded px-2 py-1.5 text-sm" />
                <button onClick={() => removeStep(i)} className="text-red-400 hover:text-red-300">
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>

          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 text-sm text-gray-300">
              <input type="checkbox" checked={requiresApproval} onChange={e => setRequiresApproval(e.target.checked)}
                className="rounded" />
              Require approval for sensitive actions
            </label>
          </div>
        </div>

        <div className="flex gap-3 p-4 border-t border-gray-700 justify-end">
          <button onClick={() => handleSave(false)} disabled={saving || !name.trim()}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-500 text-white rounded text-sm disabled:opacity-50">
            Save Draft
          </button>
          <button onClick={() => handleSave(true)} disabled={saving || !name.trim()}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm disabled:opacity-50 flex items-center gap-2">
            <Play size={14} /> Activate
          </button>
        </div>
      </div>
    </div>
  );
}
