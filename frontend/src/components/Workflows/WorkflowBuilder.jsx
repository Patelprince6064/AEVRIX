import React, { useState } from 'react';
import { X, Plus, Trash2, Play, Check, ChevronDown, ChevronUp } from 'lucide-react';

const AGENT_TYPES = ['general', 'research', 'coding', 'data_analysis', 'file', 'browser', 'writing', 'planning', 'verification', 'document'];
const STEP_TYPES = ['agent', 'tool', 'transform', 'condition', 'verify', 'output', 'wait'];
const SCHEDULE_OPTIONS = ['daily', 'weekly', 'monthly', 'hourly'];
const FAILURE_POLICIES = ['stop', 'retry', 'continue', 'skip'];

export default function WorkflowBuilder({ onClose, editWorkflow = null }) {
  const [name, setName] = useState(editWorkflow?.name || '');
  const [description, setDescription] = useState(editWorkflow?.description || '');
  const [triggerType, setTriggerType] = useState(editWorkflow?.trigger?.type || 'manual');
  const [scheduleFreq, setScheduleFreq] = useState(editWorkflow?.trigger?.schedule_frequency || 'daily');
  const [scheduleTime, setScheduleTime] = useState(editWorkflow?.trigger?.schedule_time || '08:00');
  const [steps, setSteps] = useState(editWorkflow?.steps || []);
  const [expandedStep, setExpandedStep] = useState(null);
  const [saving, setSaving] = useState(false);
  const [validationErrors, setValidationErrors] = useState([]);

  const addStep = () => {
    const newStep = {
      step_id: `step_${steps.length + 1}`,
      step_type: 'agent',
      agent_type: 'general',
      task_description: '',
      dependencies: [],
      failure_policy: 'stop',
      timeout_seconds: 120,
      retry_policy: { max_retries: 3, retry_delay: 1.0 },
    };
    setSteps([...steps, newStep]);
    setExpandedStep(`step_${steps.length + 1}`);
  };

  const removeStep = (idx) => {
    const stepId = steps[idx].step_id;
    const updated = steps.filter((_, i) => i !== idx);
    const updatedSteps = updated.map(s => ({
      ...s,
      dependencies: s.dependencies.filter(d => d !== stepId),
    }));
    setSteps(updatedSteps);
  };

  const updateStep = (idx, field, value) => {
    const updated = [...steps];
    updated[idx] = { ...updated[idx], [field]: value };
    setSteps(updated);
  };

  const toggleDependency = (stepIdx, depId) => {
    const current = steps[stepIdx].dependencies || [];
    const updated = [...steps];
    if (current.includes(depId)) {
      updated[stepIdx] = { ...updated[stepIdx], dependencies: current.filter(d => d !== depId) };
    } else {
      updated[stepIdx] = { ...updated[stepIdx], dependencies: [...current, depId] };
    }
    setSteps(updated);
  };

  const validateLocally = () => {
    const errors = [];
    if (!name.trim()) errors.push('Name is required');
    if (steps.length === 0) errors.push('At least one step is required');

    const stepIds = steps.map(s => s.step_id);
    const seenIds = new Set();
    steps.forEach(s => {
      if (seenIds.has(s.step_id)) errors.push(`Duplicate step ID: ${s.step_id}`);
      seenIds.add(s.step_id);
      s.dependencies?.forEach(dep => {
        if (!stepIds.includes(dep)) errors.push(`Step ${s.step_id} depends on unknown step ${dep}`);
      });
      if (s.step_id in (s.dependencies || [])) errors.push(`Step ${s.step_id} depends on itself`);
    });

    setValidationErrors(errors);
    return errors.length === 0;
  };

  const handleSave = async (activate = false) => {
    if (!validateLocally()) return;
    setSaving(true);
    try {
      const body = {
        name, description,
        trigger: { type: triggerType, schedule_frequency: scheduleFreq, schedule_time: scheduleTime },
        steps: steps.map((s, i) => ({
          ...s,
          step_id: s.step_id || `step_${i + 1}`,
          step_type: s.step_type || 'agent',
          failure_policy: s.failure_policy || 'stop',
          dependencies: s.dependencies || [],
        })),
      };
      const url = editWorkflow ? `/api/workflows/${editWorkflow.id}` : '/api/workflows';
      const method = editWorkflow ? 'PATCH' : 'POST';
      const resp = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const wf = await resp.json();
      if (!resp.ok) {
        setValidationErrors([wf.detail || 'Save failed']);
        return;
      }
      if (activate && wf.id) {
        await fetch(`/api/workflows/${wf.id}/activate`, { method: 'POST' });
      }
      onClose?.();
    } catch (err) {
      console.error('Save failed:', err);
      setValidationErrors(['Network error']);
    } finally {
      setSaving(false);
    }
  };

  const availableDeps = (currentIdx) => {
    return steps.filter((s, i) => i < currentIdx);
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-800 rounded-lg w-full max-w-3xl max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <h3 className="text-lg font-semibold text-white">{editWorkflow ? 'Edit' : 'Create'} Workflow</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-white"><X size={20} /></button>
        </div>

        {validationErrors.length > 0 && (
          <div className="mx-4 mt-4 p-3 bg-red-900/30 border border-red-700 rounded">
            {validationErrors.map((err, i) => (
              <p key={i} className="text-red-400 text-sm">{err}</p>
            ))}
          </div>
        )}

        <div className="p-4 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-gray-300 mb-1">Name *</label>
              <input value={name} onChange={e => setName(e.target.value)} placeholder="My Workflow"
                className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-sm text-gray-300 mb-1">Trigger</label>
              <select value={triggerType} onChange={e => setTriggerType(e.target.value)}
                className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm">
                <option value="manual">Manual</option>
                <option value="schedule">Schedule</option>
                <option value="condition">Condition</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm text-gray-300 mb-1">Description</label>
            <textarea value={description} onChange={e => setDescription(e.target.value)} rows={2}
              className="w-full bg-gray-700 text-white rounded px-3 py-2 text-sm" />
          </div>

          {triggerType === 'schedule' && (
            <div className="flex gap-3">
              <select value={scheduleFreq} onChange={e => setScheduleFreq(e.target.value)}
                className="bg-gray-700 text-white rounded px-3 py-2 text-sm">
                {SCHEDULE_OPTIONS.map(f => <option key={f} value={f}>{f}</option>)}
              </select>
              <input type="time" value={scheduleTime} onChange={e => setScheduleTime(e.target.value)}
                className="bg-gray-700 text-white rounded px-3 py-2 text-sm" />
            </div>
          )}

          <div className="border border-gray-700 rounded p-3">
            <div className="flex items-center justify-between mb-3">
              <h4 className="text-sm font-medium text-gray-300">Steps ({steps.length})</h4>
              <button onClick={addStep} className="text-blue-400 hover:text-blue-300 text-sm flex items-center gap-1">
                <Plus size={14} /> Add Step
              </button>
            </div>

            {steps.length === 0 ? (
              <p className="text-gray-500 text-sm text-center py-4">No steps added yet</p>
            ) : (
              <div className="space-y-2">
                {steps.map((step, i) => (
                  <div key={i} className="bg-gray-750 rounded border border-gray-600">
                    <div className="flex items-center gap-2 p-2 cursor-pointer hover:bg-gray-700/50"
                      onClick={() => setExpandedStep(expandedStep === step.step_id ? null : step.step_id)}>
                      <span className="text-gray-500 text-sm w-6">{i + 1}.</span>
                      <span className="text-xs px-2 py-0.5 rounded bg-gray-600 text-gray-300">{step.step_type}</span>
                      <span className="text-xs px-2 py-0.5 rounded bg-gray-600 text-gray-300">{step.agent_type}</span>
                      <span className="flex-1 text-sm text-white truncate">{step.task_description || 'Untitled step'}</span>
                      {step.dependencies?.length > 0 && (
                        <span className="text-xs text-yellow-400">{step.dependencies.length} deps</span>
                      )}
                      <button onClick={(e) => { e.stopPropagation(); removeStep(i); }} className="text-red-400 hover:text-red-300">
                        <Trash2 size={14} />
                      </button>
                      {expandedStep === step.step_id ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </div>

                    {expandedStep === step.step_id && (
                      <div className="p-3 border-t border-gray-600 space-y-3">
                        <div className="grid grid-cols-3 gap-3">
                          <div>
                            <label className="block text-xs text-gray-400 mb-1">Step ID</label>
                            <input value={step.step_id} onChange={e => updateStep(i, 'step_id', e.target.value)}
                              className="w-full bg-gray-700 text-white rounded px-2 py-1 text-xs" />
                          </div>
                          <div>
                            <label className="block text-xs text-gray-400 mb-1">Type</label>
                            <select value={step.step_type} onChange={e => updateStep(i, 'step_type', e.target.value)}
                              className="w-full bg-gray-700 text-white rounded px-2 py-1 text-xs">
                              {STEP_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                            </select>
                          </div>
                          <div>
                            <label className="block text-xs text-gray-400 mb-1">Agent</label>
                            <select value={step.agent_type} onChange={e => updateStep(i, 'agent_type', e.target.value)}
                              className="w-full bg-gray-700 text-white rounded px-2 py-1 text-xs">
                              {AGENT_TYPES.map(a => <option key={a} value={a}>{a}</option>)}
                            </select>
                          </div>
                        </div>

                        <div>
                          <label className="block text-xs text-gray-400 mb-1">Task Description</label>
                          <input value={step.task_description} onChange={e => updateStep(i, 'task_description', e.target.value)}
                            placeholder="What this step does..." className="w-full bg-gray-700 text-white rounded px-2 py-1 text-xs" />
                        </div>

                        {availableDeps(i).length > 0 && (
                          <div>
                            <label className="block text-xs text-gray-400 mb-1">Dependencies</label>
                            <div className="flex flex-wrap gap-1">
                              {availableDeps(i).map(dep => (
                                <button key={dep.step_id}
                                  onClick={() => toggleDependency(i, dep.step_id)}
                                  className={`text-xs px-2 py-0.5 rounded ${
                                    step.dependencies?.includes(dep.step_id)
                                      ? 'bg-blue-600 text-white'
                                      : 'bg-gray-600 text-gray-300 hover:bg-gray-500'
                                  }`}>
                                  {dep.step_id}
                                </button>
                              ))}
                            </div>
                          </div>
                        )}

                        <div className="grid grid-cols-3 gap-3">
                          <div>
                            <label className="block text-xs text-gray-400 mb-1">Failure Policy</label>
                            <select value={step.failure_policy} onChange={e => updateStep(i, 'failure_policy', e.target.value)}
                              className="w-full bg-gray-700 text-white rounded px-2 py-1 text-xs">
                              {FAILURE_POLICIES.map(p => <option key={p} value={p}>{p}</option>)}
                            </select>
                          </div>
                          <div>
                            <label className="block text-xs text-gray-400 mb-1">Timeout (s)</label>
                            <input type="number" value={step.timeout_seconds || 120}
                              onChange={e => updateStep(i, 'timeout_seconds', parseInt(e.target.value) || 120)}
                              className="w-full bg-gray-700 text-white rounded px-2 py-1 text-xs" />
                          </div>
                          <div>
                            <label className="block text-xs text-gray-400 mb-1">Max Retries</label>
                            <input type="number" value={step.retry_policy?.max_retries ?? 3}
                              onChange={e => updateStep(i, 'retry_policy', { ...step.retry_policy, max_retries: parseInt(e.target.value) || 0 })}
                              className="w-full bg-gray-700 text-white rounded px-2 py-1 text-xs" />
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="flex gap-3 p-4 border-t border-gray-700 justify-end">
          <button onClick={() => handleSave(false)} disabled={saving || !name.trim()}
            className="px-4 py-2 bg-gray-600 hover:bg-gray-500 text-white rounded text-sm disabled:opacity-50">
            Save Draft
          </button>
          <button onClick={() => handleSave(true)} disabled={saving || !name.trim()}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm disabled:opacity-50 flex items-center gap-2">
            <Play size={14} /> Save & Activate
          </button>
        </div>
      </div>
    </div>
  );
}
