/**
 * API Service for AEVRIX Agent Memory & Knowledge Management.
 */
import { API_BASE, resolveApiUrl } from './api';

export class MemoryApiError extends Error {
  constructor(message, status, code, details) {
    super(message);
    this.name = 'MemoryApiError';
    this.status = status;
    this.code = code || 'MEMORY_API_ERROR';
    this.details = details;
  }
}

function handleAuthError() {
  localStorage.removeItem('nova_token');
  localStorage.removeItem('nova_user');
  if (window.location.pathname !== '/agent') {
    window.location.href = '/agent';
  }
}

async function request(endpoint, options = {}) {
  const url = resolveApiUrl(endpoint);
  const defaultHeaders = {
    'Content-Type': 'application/json',
  };

  const token = localStorage.getItem('nova_token');
  if (token) {
    defaultHeaders['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options.headers,
    },
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const errorInfo = data?.error || {};
    if (response.status === 401) {
      handleAuthError();
    }
    throw new MemoryApiError(
      errorInfo.message || data?.detail || `Request failed with status ${response.status}`,
      response.status,
      errorInfo.code,
      errorInfo.details
    );
  }

  return data;
}

export const memoryApi = {
  listMemories: async ({ memory_type, status = 'active', project_id, limit = 50, offset = 0 } = {}) => {
    const params = new URLSearchParams();
    if (memory_type && memory_type !== 'all') params.append('memory_type', memory_type);
    if (status) params.append('status', status);
    if (project_id) params.append('project_id', project_id);
    params.append('limit', limit.toString());
    params.append('offset', offset.toString());
    return request(`/memory?${params.toString()}`);
  },

  searchMemories: async (query, { project_id, limit = 10 } = {}) => {
    const params = new URLSearchParams();
    params.append('q', query);
    if (project_id) params.append('project_id', project_id);
    params.append('limit', limit.toString());
    return request(`/memory/search?${params.toString()}`);
  },

  getMemory: async (id) => request(`/memory/${id}`),

  createMemory: async (data) =>
    request('/memory', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateMemory: async (id, data) =>
    request(`/memory/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  deleteMemory: async (id) =>
    request(`/memory/${id}`, {
      method: 'DELETE',
    }),

  forgetMemories: async (data) =>
    request('/memory/forget', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getAuditLog: async ({ memory_id, action, limit = 50 } = {}) => {
    const params = new URLSearchParams();
    if (memory_id) params.append('memory_id', memory_id);
    if (action) params.append('action', action);
    params.append('limit', limit.toString());
    return request(`/memory/audit?${params.toString()}`);
  },

  getStats: async () => request('/memory/stats'),

  getSettings: async () => request('/settings/memory'),

  updateSettings: async (data) =>
    request('/settings/memory', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
};
