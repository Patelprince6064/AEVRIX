import React, { useState, useEffect, useCallback } from 'react';
import { missionApi } from '../../services/missionApi';

const STATUS_COLORS = {
  draft: 'bg-gray-600',
  planning: 'bg-yellow-600',
  ready: 'bg-blue-600',
  running: 'bg-green-600',
  waiting: 'bg-orange-600',
  waiting_for_approval: 'bg-amber-600',
  paused: 'bg-purple-600',
  replanning: 'bg-cyan-600',
  completed: 'bg-emerald-600',
  failed: 'bg-red-600',
  cancelled: 'bg-gray-500',
  expired: 'bg-red-800',
  timed_out: 'bg-red-700',
};

function StatusBadge({ status }) {
  const color = STATUS_COLORS[status] || 'bg-gray-600';
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium text-white ${color}`}>
      {status.replace(/_/g, ' ')}
    </span>
  );
}

function ProgressBar({ progress }) {
  const pct = Math.round((progress || 0) * 100);
  return (
    <div className="w-full bg-white/10 rounded-full h-2">
      <div
        className="bg-blue-500 h-2 rounded-full transition-all duration-500"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

function MissionCard({ mission, onClick }) {
  return (
    <div
      onClick={() => onClick(mission)}
      className="bg-white/[0.03] border border-white/[0.08] rounded-lg p-4 hover:bg-white/[0.06] cursor-pointer transition-colors"
    >
      <div className="flex items-start justify-between mb-2">
        <h3 className="text-sm font-medium text-white truncate flex-1 mr-2">{mission.title}</h3>
        <StatusBadge status={mission.status} />
      </div>
      <p className="text-xs text-gray-400 mb-3 line-clamp-2">{mission.objective}</p>
      <ProgressBar progress={mission.progress} />
      <div className="flex items-center justify-between mt-2 text-xs text-gray-500">
        <span>{mission.current_step}/{mission.total_steps} steps</span>
        <span>{Math.round(mission.progress * 100)}%</span>
      </div>
    </div>
  );
}

function CreateMissionModal({ onClose, onCreated }) {
  const [objective, setObjective] = useState('');
  const [priority, setPriority] = useState('normal');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleCreate = async () => {
    if (!objective.trim()) return;
    setLoading(true);
    setError('');
    try {
      const mission = await missionApi.create({ objective: objective.trim(), priority });
      await missionApi.plan(mission.id);
      onCreated(mission);
      onClose();
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
      <div className="bg-[#111] border border-white/[0.1] rounded-xl p-6 w-full max-w-lg">
        <h2 className="text-lg font-semibold text-white mb-4">Create New Mission</h2>
        {error && <p className="text-red-400 text-sm mb-3">{error}</p>}
        <textarea
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          placeholder="Describe your objective... (e.g., 'Research AI agent frameworks and create a PDF report')"
          className="w-full bg-white/[0.05] border border-white/[0.1] rounded-lg p-3 text-sm text-white placeholder-gray-500 resize-none h-28 mb-3"
        />
        <select
          value={priority}
          onChange={(e) => setPriority(e.target.value)}
          className="w-full bg-white/[0.05] border border-white/[0.1] rounded-lg p-2 text-sm text-white mb-4"
        >
          <option value="low">Low Priority</option>
          <option value="normal">Normal Priority</option>
          <option value="high">High Priority</option>
          <option value="critical">Critical</option>
        </select>
        <div className="flex gap-3 justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm text-gray-400 hover:text-white transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleCreate}
            disabled={loading || !objective.trim()}
            className="px-4 py-2 text-sm bg-blue-600 hover:bg-blue-500 text-white rounded-lg disabled:opacity-50"
          >
            {loading ? 'Creating...' : 'Create Mission'}
          </button>
        </div>
      </div>
    </div>
  );
}

function MissionDetail({ mission, onBack }) {
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  const fetchDetail = useCallback(async () => {
    try {
      const data = await missionApi.get(mission.id);
      setDetail(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [mission.id]);

  useEffect(() => {
    fetchDetail();
    const cleanup = missionApi.streamEvents(mission.id, (event) => {
      fetchDetail();
    });
    return cleanup;
  }, [mission.id, fetchDetail]);

  const handleAction = async (action) => {
    setActionLoading(true);
    try {
      await missionApi[action](mission.id);
      await fetchDetail();
    } catch (e) {
      console.error(e);
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading mission details...</div>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="text-center py-12 text-gray-400">Mission not found</div>
    );
  }

  return (
    <div className="h-full overflow-y-auto p-6">
      <button onClick={onBack} className="text-sm text-gray-400 hover:text-white mb-4 flex items-center gap-1">
        <span>&larr;</span> Back to Missions
      </button>

      <div className="mb-6">
        <div className="flex items-center gap-3 mb-2">
          <h1 className="text-xl font-semibold text-white">{detail.title}</h1>
          <StatusBadge status={detail.status} />
        </div>
        <p className="text-sm text-gray-400">{detail.objective}</p>
      </div>

      <div className="mb-6">
        <ProgressBar progress={detail.progress} />
        <div className="flex gap-4 mt-2 text-xs text-gray-500">
          <span>Step {detail.current_step}/{detail.total_steps}</span>
          <span>{Math.round(detail.progress * 100)}% complete</span>
          <span>{detail.total_tool_calls} tool calls</span>
          <span>{detail.replan_count} replans</span>
        </div>
      </div>

      <div className="flex gap-2 mb-6">
        {['running', 'ready', 'planning'].includes(detail.status) && (
          <button
            onClick={() => handleAction('pause')}
            disabled={actionLoading}
            className="px-3 py-1.5 text-xs bg-yellow-600/20 text-yellow-400 border border-yellow-600/30 rounded-lg hover:bg-yellow-600/30"
          >
            Pause
          </button>
        )}
        {detail.status === 'paused' && (
          <button
            onClick={() => handleAction('resume')}
            disabled={actionLoading}
            className="px-3 py-1.5 text-xs bg-green-600/20 text-green-400 border border-green-600/30 rounded-lg hover:bg-green-600/30"
          >
            Resume
          </button>
        )}
        {['draft', 'ready'].includes(detail.status) && (
          <button
            onClick={() => handleAction('run')}
            disabled={actionLoading}
            className="px-3 py-1.5 text-xs bg-blue-600/20 text-blue-400 border border-blue-600/30 rounded-lg hover:bg-blue-600/30"
          >
            Run
          </button>
        )}
        {!['completed', 'cancelled', 'failed'].includes(detail.status) && (
          <button
            onClick={() => handleAction('cancel')}
            disabled={actionLoading}
            className="px-3 py-1.5 text-xs bg-red-600/20 text-red-400 border border-red-600/30 rounded-lg hover:bg-red-600/30"
          >
            Cancel
          </button>
        )}
      </div>

      {detail.tasks && detail.tasks.length > 0 && (
        <div className="mb-6">
          <h2 className="text-sm font-medium text-white mb-3">Tasks</h2>
          <div className="space-y-2">
            {detail.tasks.map((task) => (
              <div key={task.id} className="bg-white/[0.03] border border-white/[0.06] rounded-lg p-3">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs text-gray-500">Step {task.step_number}</span>
                  <StatusBadge status={task.status} />
                </div>
                <p className="text-sm text-white">{task.title}</p>
                {task.error && <p className="text-xs text-red-400 mt-1">{task.error}</p>}
              </div>
            ))}
          </div>
        </div>
      )}

      {detail.recent_events && detail.recent_events.length > 0 && (
        <div>
          <h2 className="text-sm font-medium text-white mb-3">Timeline</h2>
          <div className="space-y-1">
            {detail.recent_events.map((event) => (
              <div key={event.id} className="flex items-start gap-2 text-xs">
                <span className="text-gray-600 whitespace-nowrap">
                  {new Date(event.created_at).toLocaleTimeString()}
                </span>
                <span className="text-gray-400">{event.event_type.replace(/_/g, ' ')}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function MissionsPage() {
  const [missions, setMissions] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedMission, setSelectedMission] = useState(null);
  const [showCreate, setShowCreate] = useState(false);
  const [filter, setFilter] = useState('');

  const fetchData = useCallback(async () => {
    try {
      const [missionsData, statsData] = await Promise.all([
        missionApi.list({ status: filter || undefined, limit: 50 }),
        missionApi.getStats(),
      ]);
      setMissions(missionsData.missions || []);
      setStats(statsData);
    } catch (e) {
      console.error('Failed to load missions:', e);
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [fetchData]);

  if (selectedMission) {
    return (
      <MissionDetail
        mission={selectedMission}
        onBack={() => setSelectedMission(null)}
      />
    );
  }

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-semibold text-white">Missions</h1>
          <p className="text-sm text-gray-400 mt-1">Long-running autonomous agent tasks</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="px-4 py-2 text-sm bg-blue-600 hover:bg-blue-500 text-white rounded-lg"
        >
          + New Mission
        </button>
      </div>

      {stats && (
        <div className="grid grid-cols-4 gap-3 mb-6">
          {[
            { label: 'Total', value: stats.total },
            { label: 'Active', value: stats.active, color: 'text-green-400' },
            { label: 'Completed', value: stats.completed, color: 'text-emerald-400' },
            { label: 'Failed', value: stats.failed, color: 'text-red-400' },
          ].map((s) => (
            <div key={s.label} className="bg-white/[0.03] border border-white/[0.06] rounded-lg p-3">
              <div className={`text-lg font-semibold ${s.color || 'text-white'}`}>{s.value}</div>
              <div className="text-xs text-gray-500">{s.label}</div>
            </div>
          ))}
        </div>
      )}

      <div className="flex gap-2 mb-4">
        {['', 'running', 'completed', 'failed', 'paused'].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-3 py-1 text-xs rounded-lg border transition-colors ${
              filter === f
                ? 'bg-white/10 border-white/20 text-white'
                : 'bg-transparent border-white/[0.06] text-gray-500 hover:text-white'
            }`}
          >
            {f || 'All'}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-center py-12 text-gray-400">Loading missions...</div>
      ) : missions.length === 0 ? (
        <div className="text-center py-12">
          <div className="text-gray-500 mb-2">No missions yet</div>
          <button
            onClick={() => setShowCreate(true)}
            className="text-sm text-blue-400 hover:text-blue-300"
          >
            Create your first mission
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {missions.map((m) => (
            <MissionCard key={m.id} mission={m} onClick={setSelectedMission} />
          ))}
        </div>
      )}

      {showCreate && (
        <CreateMissionModal
          onClose={() => setShowCreate(false)}
          onCreated={(m) => {
            fetchData();
            setSelectedMission(m);
          }}
        />
      )}
    </div>
  );
}
