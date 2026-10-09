/**
 * Mission API Service for Phase 21
 */
import { API_BASE, resolveApiUrl } from './api';

function getAuthHeaders() {
  const token = localStorage.getItem('nova_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(endpoint, options = {}) {
  const url = resolveApiUrl(endpoint.startsWith('/missions') ? endpoint : `/missions${endpoint}`);
  const headers = {
    'Content-Type': 'application/json',
    ...getAuthHeaders(),
    ...options.headers,
  };

  const response = await fetch(url, { ...options, headers });

  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const err = data?.error || {};
    throw new Error(err.message || `Request failed (${response.status})`);
  }

  return data;
}

export const missionApi = {
  create: (body) => request('/missions/', { method: 'POST', body: JSON.stringify(body) }),

  list: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.status) qs.set('status', params.status);
    if (params.limit) qs.set('limit', params.limit);
    if (params.offset) qs.set('offset', params.offset);
    return request(`/missions/?${qs.toString()}`);
  },

  get: (id) => request(`/missions/${id}`),

  update: (id, body) => request(`/missions/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  plan: (id) => request(`/missions/${id}/plan`, { method: 'POST' }),

  run: (id) => request(`/missions/${id}/run`, { method: 'POST' }),

  pause: (id) => request(`/missions/${id}/pause`, { method: 'POST' }),

  resume: (id) => request(`/missions/${id}/resume`, { method: 'POST' }),

  cancel: (id) => request(`/missions/${id}/cancel`, { method: 'POST' }),

  getTasks: (id) => request(`/missions/${id}/tasks`),

  getExecutions: (id, params = {}) => {
    const qs = new URLSearchParams();
    if (params.limit) qs.set('limit', params.limit);
    if (params.offset) qs.set('offset', params.offset);
    return request(`/missions/${id}/executions?${qs.toString()}`);
  },

  getEvents: (id, limit = 100) => request(`/missions/${id}/events?limit=${limit}`),

  getCheckpoints: (id) => request(`/missions/${id}/checkpoints`),

  getStats: () => request('/missions/stats'),

  previewPlan: (body) => request('/missions/preview-plan', { method: 'POST', body: JSON.stringify(body) }),

  streamEvents: (id, onEvent) => {
    const token = localStorage.getItem('nova_token');
    const url = `${API_BASE}/missions/stream/${id}`;
    const eventSource = new EventSource(`${url}?token=${token}`);

    eventSource.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        onEvent(data);
      } catch (err) {
        console.error('SSE parse error:', err);
      }
    };

    eventSource.onerror = () => {
      eventSource.close();
    };

    return () => eventSource.close();
  },
};
