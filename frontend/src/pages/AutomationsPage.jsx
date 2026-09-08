import React, { useState, useEffect, useCallback } from 'react';
import { api } from '../services/api';

const TIMEZONES = [
  'UTC', 'Asia/Kolkata', 'America/New_York', 'America/Chicago',
  'America/Denver', 'America/Los_Angeles', 'Europe/London', 'Europe/Berlin',
  'Asia/Tokyo', 'Asia/Shanghai', 'Australia/Sydney', 'Pacific/Auckland',
];

const STATUS_COLORS = {
  active: 'text-emerald-400',
  paused: 'text-yellow-400',
  running: 'text-blue-400',
  completed: 'text-gray-400',
  failed: 'text-red-400',
  cancelled: 'text-gray-500',
  expired: 'text-gray-500',
  waiting_approval: 'text-orange-400',
};

const EXEC_STATUS_COLORS = {
  completed: 'text-emerald-400',
  failed: 'text-red-400',
  running: 'text-blue-400',
  pending: 'text-yellow-400',
  timed_out: 'text-orange-400',
  cancelled: 'text-gray-500',
};

function formatSchedule(schedule, tz) {
  if (!schedule || !schedule.type) return 'Unknown';
  const type = schedule.type;
  if (type === 'one_time') {
    const date = schedule.date === 'tomorrow' ? 'Tomorrow' : schedule.date === 'today' ? 'Today' : schedule.date || 'Next';
    return `${date} at ${schedule.time || '09:00'}`;
  }
  if (type === 'recurring') {
    const freq = schedule.frequency || 'daily';
    const time = schedule.time || '09:00';
    if (freq === 'daily') return `Every day at ${time}`;
    if (freq === 'weekly') {
      const day = schedule.day_of_week || 'monday';
      return `Every ${day} at ${time}`;
    }
    if (freq === 'monthly') {
      const dom = schedule.day_of_month || 1;
      return `Every month on the ${dom} at ${time}`;
    }
    if (freq === 'hourly') return 'Every hour';
  }
  if (type === 'interval') {
    const secs = schedule.interval_seconds || 3600;
    if (secs >= 3600) return `Every ${Math.round(secs / 3600)} hour(s)`;
    return `Every ${Math.round(secs / 60)} minute(s)`;
  }
  if (type === 'delay') {
    const secs = schedule.delay_seconds || 3600;
    if (secs >= 86400) return `After ${Math.round(secs / 86400)} day(s)`;
    if (secs >= 3600) return `After ${Math.round(secs / 3600)} hour(s)`;
    return `After ${Math.round(secs / 60)} minute(s)`;
  }
  if (type === 'condition_watch') return 'Condition watch';
  return type;
}

function formatDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function TaskCard({ task, onPause, onResume, onCancel, onRunNow, onEdit, onViewHistory, onDelete }) {
  const [confirmDelete, setConfirmDelete] = useState(false);

  return (
    <div className="border border-white/[0.08] rounded-xl p-4 bg-white/[0.02] hover:bg-white/[0.04] transition-colors">
      <div className="flex items-start justify-between mb-2">
        <div className="flex-1 min-w-0">
          <h3 className="text-sm font-medium text-white truncate">{task.name}</h3>
          <p className="text-xs text-gray-400 mt-1 line-clamp-2">{task.description || task.prompt?.substring(0, 100)}</p>
        </div>
        <span className={`text-xs font-medium ml-2 ${STATUS_COLORS[task.status] || 'text-gray-400'}`}>
          {task.status === 'active' && '●'} {task.status}
        </span>
      </div>

      <div className="flex items-center gap-4 text-xs text-gray-500 mb-3">
        <span>{formatSchedule(task.schedule, task.timezone)}</span>
        <span>{task.timezone}</span>
      </div>

      <div className="flex items-center gap-2 text-xs text-gray-500 mb-3">
        {task.next_run_at && <span>Next: {formatDate(task.next_run_at)}</span>}
        {task.last_run_at && <span>Last: {formatDate(task.last_run_at)}</span>}
        {task.run_count > 0 && <span>Runs: {task.run_count}</span>}
      </div>

      <div className="flex items-center gap-2 flex-wrap">
        {task.status === 'active' && (
          <button onClick={() => onPause(task.id)} className="px-2.5 py-1 text-xs bg-yellow-500/10 text-yellow-400 rounded-lg hover:bg-yellow-500/20 transition-colors">
            Pause
          </button>
        )}
        {task.status === 'paused' && (
          <button onClick={() => onResume(task.id)} className="px-2.5 py-1 text-xs bg-emerald-500/10 text-emerald-400 rounded-lg hover:bg-emerald-500/20 transition-colors">
            Resume
          </button>
        )}
        {task.status !== 'running' && task.status !== 'completed' && task.status !== 'cancelled' && (
          <button onClick={() => onRunNow(task.id)} className="px-2.5 py-1 text-xs bg-blue-500/10 text-blue-400 rounded-lg hover:bg-blue-500/20 transition-colors">
            Run Now
          </button>
        )}
        <button onClick={() => onEdit(task)} className="px-2.5 py-1 text-xs bg-white/[0.05] text-gray-400 rounded-lg hover:bg-white/[0.1] transition-colors">
          Edit
        </button>
        <button onClick={() => onViewHistory(task)} className="px-2.5 py-1 text-xs bg-white/[0.05] text-gray-400 rounded-lg hover:bg-white/[0.1] transition-colors">
          History
        </button>
        {task.status !== 'completed' && task.status !== 'cancelled' && (
          <button onClick={() => onCancel(task.id)} className="px-2.5 py-1 text-xs bg-red-500/10 text-red-400 rounded-lg hover:bg-red-500/20 transition-colors">
            Cancel
          </button>
        )}
        {!confirmDelete ? (
          <button onClick={() => setConfirmDelete(true)} className="px-2.5 py-1 text-xs text-gray-600 hover:text-red-400 transition-colors">
            Delete
          </button>
        ) : (
          <div className="flex items-center gap-1">
            <span className="text-xs text-red-400">Confirm?</span>
            <button onClick={() => { onDelete(task.id); setConfirmDelete(false); }} className="px-2 py-0.5 text-xs bg-red-500/20 text-red-400 rounded hover:bg-red-500/30">
              Yes
            </button>
            <button onClick={() => setConfirmDelete(false)} className="px-2 py-0.5 text-xs bg-white/[0.05] text-gray-400 rounded hover:bg-white/[0.1]">
              No
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function CreateAutomationModal({ onClose, onCreated }) {
  const [mode, setMode] = useState('natural'); // 'natural' | 'form'
  const [naturalText, setNaturalText] = useState('');
  const [parsed, setParsed] = useState(null);
  const [parsing, setParsing] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [prompt, setPrompt] = useState('');
  const [timezone, setTimezone] = useState('Asia/Kolkata');
  const [scheduleType, setScheduleType] = useState('recurring');
  const [frequency, setFrequency] = useState('daily');
  const [time, setTime] = useState('09:00');
  const [dayOfWeek, setDayOfWeek] = useState('monday');
  const [dayOfMonth, setDayOfMonth] = useState(1);
  const [intervalSeconds, setIntervalSeconds] = useState(3600);
  const [delaySeconds, setDelaySeconds] = useState(3600);
  const [maxRetries, setMaxRetries] = useState(3);
  const [timeoutSeconds, setTimeoutSeconds] = useState(300);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleParse = async () => {
    if (!naturalText.trim()) return;
    setParsing(true);
    setError('');
    try {
      const result = await api.parseSchedule(naturalText, timezone);
      if (result.parsed) {
        setParsed(result.parsed);
        setScheduleType(result.parsed.type || 'recurring');
        if (result.parsed.frequency) setFrequency(result.parsed.frequency);
        if (result.parsed.time) setTime(result.parsed.time);
        if (result.parsed.day_of_week) setDayOfWeek(result.parsed.day_of_week);
        if (result.parsed.day_of_month) setDayOfMonth(result.parsed.day_of_month);
        if (result.parsed.interval_seconds) setIntervalSeconds(result.parsed.interval_seconds);
        if (result.parsed.delay_seconds) setDelaySeconds(result.parsed.delay_seconds);
        if (!name) setName(naturalText.substring(0, 50));
        if (!prompt) setPrompt(naturalText);
      } else {
        setError('Could not parse schedule. Try the form mode instead.');
      }
    } catch (e) {
      setError('Failed to parse schedule');
    } finally {
      setParsing(false);
    }
  };

  const handleSubmit = async () => {
    if (!name.trim() || !prompt.trim()) {
      setError('Name and prompt are required');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const schedule = {
        type: scheduleType,
        frequency: scheduleType === 'recurring' ? frequency : undefined,
        time: time,
        day_of_week: frequency === 'weekly' ? dayOfWeek : undefined,
        day_of_month: frequency === 'monthly' ? dayOfMonth : undefined,
        interval_seconds: scheduleType === 'interval' ? intervalSeconds : undefined,
        delay_seconds: scheduleType === 'delay' ? delaySeconds : undefined,
      };
      await api.createScheduledTask({
        name, description, prompt, schedule, timezone,
        max_retries: maxRetries, timeout_seconds: timeoutSeconds,
      });
      onCreated();
    } catch (e) {
      setError(e.message || 'Failed to create task');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-[#0a0a0a] border border-white/[0.08] rounded-2xl w-full max-w-lg mx-4 max-h-[85vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-white/[0.08]">
          <h2 className="text-sm font-medium text-white">New Automation</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-white transition-colors">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>

        <div className="p-4 space-y-4">
          {/* Mode Toggle */}
          <div className="flex gap-2 p-1 bg-white/[0.03] rounded-lg">
            <button onClick={() => setMode('natural')} className={`flex-1 py-1.5 text-xs rounded-md transition-colors ${mode === 'natural' ? 'bg-white/[0.1] text-white' : 'text-gray-500 hover:text-gray-300'}`}>
              Natural Language
            </button>
            <button onClick={() => setMode('form')} className={`flex-1 py-1.5 text-xs rounded-md transition-colors ${mode === 'form' ? 'bg-white/[0.1] text-white' : 'text-gray-500 hover:text-gray-300'}`}>
              Form
            </button>
          </div>

          {mode === 'natural' ? (
            <>
              <div>
                <label className="block text-xs text-gray-400 mb-1.5">When should AEVRIX run this?</label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={naturalText}
                    onChange={e => setNaturalText(e.target.value)}
                    placeholder="e.g. Every Monday at 9 AM"
                    className="flex-1 bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-white/20"
                    onKeyDown={e => e.key === 'Enter' && handleParse()}
                  />
                  <button onClick={handleParse} disabled={parsing} className="px-3 py-2 bg-white/[0.08] text-white text-xs rounded-lg hover:bg-white/[0.12] transition-colors disabled:opacity-50">
                    {parsing ? '...' : 'Parse'}
                  </button>
                </div>
              </div>

              {parsed && (
                <div className="p-3 bg-emerald-500/5 border border-emerald-500/20 rounded-lg text-xs text-emerald-400">
                  Parsed: {formatSchedule(parsed, timezone)}
                </div>
              )}
            </>
          ) : (
            <>
              <div>
                <label className="block text-xs text-gray-400 mb-1.5">Schedule Type</label>
                <select value={scheduleType} onChange={e => setScheduleType(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20">
                  <option value="one_time">One Time</option>
                  <option value="recurring">Recurring</option>
                  <option value="interval">Interval</option>
                  <option value="delay">Delayed</option>
                </select>
              </div>

              {scheduleType === 'recurring' && (
                <>
                  <div>
                    <label className="block text-xs text-gray-400 mb-1.5">Frequency</label>
                    <select value={frequency} onChange={e => setFrequency(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20">
                      <option value="daily">Daily</option>
                      <option value="weekly">Weekly</option>
                      <option value="monthly">Monthly</option>
                      <option value="hourly">Hourly</option>
                    </select>
                  </div>
                  {frequency === 'weekly' && (
                    <div>
                      <label className="block text-xs text-gray-400 mb-1.5">Day of Week</label>
                      <select value={dayOfWeek} onChange={e => setDayOfWeek(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20">
                        {['monday','tuesday','wednesday','thursday','friday','saturday','sunday'].map(d => (
                          <option key={d} value={d}>{d.charAt(0).toUpperCase() + d.slice(1)}</option>
                        ))}
                      </select>
                    </div>
                  )}
                  {frequency === 'monthly' && (
                    <div>
                      <label className="block text-xs text-gray-400 mb-1.5">Day of Month</label>
                      <input type="number" min="1" max="31" value={dayOfMonth} onChange={e => setDayOfMonth(parseInt(e.target.value) || 1)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
                    </div>
                  )}
                  {frequency !== 'hourly' && (
                    <div>
                      <label className="block text-xs text-gray-400 mb-1.5">Time</label>
                      <input type="time" value={time} onChange={e => setTime(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
                    </div>
                  )}
                </>
              )}

              {scheduleType === 'interval' && (
                <div>
                  <label className="block text-xs text-gray-400 mb-1.5">Interval (seconds)</label>
                  <input type="number" min="60" value={intervalSeconds} onChange={e => setIntervalSeconds(parseInt(e.target.value) || 3600)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
                </div>
              )}

              {scheduleType === 'delay' && (
                <div>
                  <label className="block text-xs text-gray-400 mb-1.5">Delay (seconds)</label>
                  <input type="number" min="1" value={delaySeconds} onChange={e => setDelaySeconds(parseInt(e.target.value) || 3600)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
                </div>
              )}
            </>
          )}

          <div>
            <label className="block text-xs text-gray-400 mb-1.5">Task Name</label>
            <input type="text" value={name} onChange={e => setName(e.target.value)} placeholder="e.g. Daily AI News Summary" className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-white/20" />
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1.5">What should AEVRIX do?</label>
            <textarea value={prompt} onChange={e => setPrompt(e.target.value)} rows={3} placeholder="Describe the task..." className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-white/20 resize-none" />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1.5">Timezone</label>
              <select value={timezone} onChange={e => setTimezone(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20">
                {TIMEZONES.map(tz => <option key={tz} value={tz}>{tz}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1.5">Max Retries</label>
              <input type="number" min="0" max="10" value={maxRetries} onChange={e => setMaxRetries(parseInt(e.target.value) || 3)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
            </div>
          </div>

          <div>
            <label className="block text-xs text-gray-400 mb-1.5">Description (optional)</label>
            <input type="text" value={description} onChange={e => setDescription(e.target.value)} placeholder="Brief description" className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white placeholder-gray-600 focus:outline-none focus:border-white/20" />
          </div>

          {error && <p className="text-xs text-red-400">{error}</p>}

          <div className="flex gap-2 pt-2">
            <button onClick={onClose} className="flex-1 py-2 text-xs text-gray-400 bg-white/[0.04] rounded-lg hover:bg-white/[0.08] transition-colors">
              Cancel
            </button>
            <button onClick={handleSubmit} disabled={submitting || !name.trim() || !prompt.trim()} className="flex-1 py-2 text-xs text-black bg-white rounded-lg hover:bg-gray-200 transition-colors disabled:opacity-40 disabled:cursor-not-allowed font-medium">
              {submitting ? 'Creating...' : 'Create Automation'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function EditTaskModal({ task, onClose, onUpdated }) {
  const [name, setName] = useState(task.name);
  const [description, setDescription] = useState(task.description || '');
  const [prompt, setPrompt] = useState(task.prompt);
  const [timezone, setTimezone] = useState(task.timezone);
  const [maxRetries, setMaxRetries] = useState(task.max_retries);
  const [timeoutSeconds, setTimeoutSeconds] = useState(task.timeout_seconds);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async () => {
    setSubmitting(true);
    setError('');
    try {
      await api.updateScheduledTask(task.id, {
        name, description, prompt, timezone, max_retries: maxRetries, timeout_seconds: timeoutSeconds,
      });
      onUpdated();
    } catch (e) {
      setError(e.message || 'Failed to update');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-[#0a0a0a] border border-white/[0.08] rounded-2xl w-full max-w-lg mx-4" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-white/[0.08]">
          <h2 className="text-sm font-medium text-white">Edit Automation</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-white transition-colors">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>
        <div className="p-4 space-y-4">
          <div>
            <label className="block text-xs text-gray-400 mb-1.5">Name</label>
            <input type="text" value={name} onChange={e => setName(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1.5">Prompt</label>
            <textarea value={prompt} onChange={e => setPrompt(e.target.value)} rows={3} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20 resize-none" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-gray-400 mb-1.5">Timezone</label>
              <select value={timezone} onChange={e => setTimezone(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20">
                {TIMEZONES.map(tz => <option key={tz} value={tz}>{tz}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1.5">Max Retries</label>
              <input type="number" min="0" max="10" value={maxRetries} onChange={e => setMaxRetries(parseInt(e.target.value) || 3)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
            </div>
          </div>
          <div>
            <label className="block text-xs text-gray-400 mb-1.5">Description</label>
            <input type="text" value={description} onChange={e => setDescription(e.target.value)} className="w-full bg-white/[0.04] border border-white/[0.08] rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-white/20" />
          </div>
          {error && <p className="text-xs text-red-400">{error}</p>}
          <div className="flex gap-2 pt-2">
            <button onClick={onClose} className="flex-1 py-2 text-xs text-gray-400 bg-white/[0.04] rounded-lg hover:bg-white/[0.08] transition-colors">Cancel</button>
            <button onClick={handleSubmit} disabled={submitting} className="flex-1 py-2 text-xs text-black bg-white rounded-lg hover:bg-gray-200 transition-colors disabled:opacity-40 font-medium">
              {submitting ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function ExecutionHistoryModal({ task, onClose }) {
  const [executions, setExecutions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const result = await api.getTaskExecutions(task.id, 50);
        setExecutions(result.executions || []);
      } catch (e) {
        console.error('Failed to load executions', e);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [task.id]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-[#0a0a0a] border border-white/[0.08] rounded-2xl w-full max-w-lg mx-4 max-h-[80vh] overflow-hidden flex flex-col" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between p-4 border-b border-white/[0.08]">
          <div>
            <h2 className="text-sm font-medium text-white">Execution History</h2>
            <p className="text-xs text-gray-500 mt-0.5">{task.name}</p>
          </div>
          <button onClick={onClose} className="text-gray-500 hover:text-white transition-colors">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" /></svg>
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-4">
          {loading ? (
            <div className="text-center text-gray-500 text-xs py-8">Loading...</div>
          ) : executions.length === 0 ? (
            <div className="text-center text-gray-500 text-xs py-8">No executions yet</div>
          ) : (
            <div className="space-y-2">
              {executions.map(exec => (
                <div key={exec.id} className="flex items-center gap-3 p-3 bg-white/[0.02] rounded-lg border border-white/[0.05]">
                  <span className={`text-xs ${EXEC_STATUS_COLORS[exec.status] || 'text-gray-400'}`}>
                    {exec.status === 'completed' ? '✓' : exec.status === 'failed' ? '✕' : exec.status === 'running' ? '●' : '○'}
                  </span>
                  <div className="flex-1 min-w-0">
                    <div className="text-xs text-gray-300">{formatDate(exec.scheduled_for)}</div>
                    {exec.error_message && <div className="text-xs text-red-400 mt-0.5 truncate">{exec.error_message}</div>}
                  </div>
                  <div className="text-xs text-gray-500">
                    {exec.duration_ms ? `${(exec.duration_ms / 1000).toFixed(1)}s` : '—'}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function AutomationsPage() {
  const [tasks, setTasks] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [editTask, setEditTask] = useState(null);
  const [historyTask, setHistoryTask] = useState(null);
  const [filter, setFilter] = useState('all');

  const loadTasks = useCallback(async () => {
    setLoading(true);
    try {
      const statusParam = filter === 'all' ? null : filter;
      const result = await api.listScheduledTasks(statusParam);
      setTasks(result.tasks || []);
      setTotal(result.total || 0);
    } catch (e) {
      console.error('Failed to load tasks', e);
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { loadTasks(); }, [loadTasks]);

  const handlePause = async (id) => { try { await api.pauseScheduledTask(id); loadTasks(); } catch (e) { console.error(e); } };
  const handleResume = async (id) => { try { await api.resumeScheduledTask(id); loadTasks(); } catch (e) { console.error(e); } };
  const handleCancel = async (id) => { try { await api.cancelScheduledTask(id); loadTasks(); } catch (e) { console.error(e); } };
  const handleRunNow = async (id) => { try { await api.runScheduledTaskNow(id); } catch (e) { console.error(e); } };
  const handleDelete = async (id) => { try { await api.deleteScheduledTask(id); loadTasks(); } catch (e) { console.error(e); } };

  const activeCount = tasks.filter(t => t.status === 'active').length;
  const pausedCount = tasks.filter(t => t.status === 'paused').length;

  return (
    <div className="h-full flex flex-col bg-[#050505]">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-white/[0.08]">
        <div>
          <h1 className="text-lg font-medium text-white">Automations</h1>
          <p className="text-xs text-gray-500 mt-0.5">{total} total &middot; {activeCount} active &middot; {pausedCount} paused</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="px-4 py-2 bg-white text-black text-xs font-medium rounded-lg hover:bg-gray-200 transition-colors">
          + New Automation
        </button>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-2 px-6 py-3 border-b border-white/[0.05]">
        {['all', 'active', 'paused', 'completed', 'failed'].map(f => (
          <button key={f} onClick={() => setFilter(f)} className={`px-3 py-1 text-xs rounded-lg transition-colors ${filter === f ? 'bg-white/[0.1] text-white' : 'text-gray-500 hover:text-gray-300'}`}>
            {f.charAt(0).toUpperCase() + f.slice(1)}
          </button>
        ))}
      </div>

      {/* Task List */}
      <div className="flex-1 overflow-y-auto px-6 py-4">
        {loading ? (
          <div className="text-center text-gray-500 text-sm py-12">Loading automations...</div>
        ) : tasks.length === 0 ? (
          <div className="text-center py-12">
            <div className="text-gray-600 text-4xl mb-3">⚡</div>
            <p className="text-sm text-gray-400 mb-1">No automations yet</p>
            <p className="text-xs text-gray-600">Create your first automation to get started</p>
          </div>
        ) : (
          <div className="space-y-3">
            {tasks.map(task => (
              <TaskCard
                key={task.id}
                task={task}
                onPause={handlePause}
                onResume={handleResume}
                onCancel={handleCancel}
                onRunNow={handleRunNow}
                onEdit={setEditTask}
                onViewHistory={setHistoryTask}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </div>

      {/* Modals */}
      {showCreate && <CreateAutomationModal onClose={() => setShowCreate(false)} onCreated={() => { setShowCreate(false); loadTasks(); }} />}
      {editTask && <EditTaskModal task={editTask} onClose={() => setEditTask(null)} onUpdated={() => { setEditTask(null); loadTasks(); }} />}
      {historyTask && <ExecutionHistoryModal task={historyTask} onClose={() => setHistoryTask(null)} />}
    </div>
  );
}
