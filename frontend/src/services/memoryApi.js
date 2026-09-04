/**
 * API Service for AEVRIX Agent Memory & Knowledge Management.
 */

const API_BASE = '/api';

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
  const url = `${API_BASE}${endpoint}`;
  const defaultHeaders = {
    'Content-Type': 'application/json',
  };

  // Attach JWT auth token if present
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
      errorInfo.message || `Request failed with status ${response.status}`,
      response.status,
      errorInfo.code,
      errorInfo.details
    );
  }

  return data;
}

export const memoryApi = {
  // List memories with optional filtering
  listMemories: async ({ memory_type, status = 'active', project_id, limit = 50, offset = 0 } = {}) => {
    const params = new URLSearchParams();
    if (memory_type && memory_type !== 'all') params.append('memory_type', memory_type);
    if (status) params.append('status', status);
    if (project_id) params.append('project_id', project_id);
    params.append('limit', limit.toString());
    params.append('offset', offset.toString());
    return request(`/memory?${params.toString()}`);
  },

  // Semantic & keyword hybrid search
  searchMemories: async (query, { project_id, limit = 10 } = {}) => {
    const params = new URLSearchParams();
    params.append('q', query);
    if (project_id) params.append('project_id', project_id);
    params.append('limit', limit.toString());
    return request(`/memory/search?${params.toString()}`);
  },

  // Get single memory
  getMemory: async (id) => request(`/memory/${id}`),

  // Create new memory
  createMemory: async (data) =>
    request('/memory', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Update memory
  updateMemory: async (id, data) =>
    request(`/memory/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  // Delete memory
  deleteMemory: async (id) =>
    request(`/memory/${id}`, {
      method: 'DELETE',
    }),

  // Get user memory settings
  getSettings: async () => request('/settings/memory'),

  // Update user memory settings
  updateSettings: async (data) =>
    request('/settings/memory', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),
};
