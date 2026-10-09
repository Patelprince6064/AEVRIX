/**
 * Computer Use API Service for AEVRIX Agent frontend.
 */
import { API_BASE, resolveApiUrl } from './api';

async function computerRequest(endpoint, options = {}) {
  const cleanEndpoint = endpoint.startsWith('/computer') ? endpoint : `/computer${endpoint}`;
  const url = resolveApiUrl(cleanEndpoint);
  const defaultHeaders = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('nova_token');
  if (token) {
    defaultHeaders['Authorization'] = `Bearer ${token}`;
  }
  const response = await fetch(url, {
    ...options,
    headers: { ...defaultHeaders, ...options.headers },
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(data?.detail || `Request failed: ${response.status}`);
  }
  return data;
}

export const computerApi = {
  createSession: async (opts = {}) =>
    computerRequest('/sessions', {
      method: 'POST',
      body: JSON.stringify(opts),
    }),

  listSessions: async (userId) =>
    computerRequest(`/sessions${userId ? `?user_id=${userId}` : ''}`),

  getSession: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}`),

  startSession: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/start`, { method: 'POST' }),

  pauseSession: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/pause`, { method: 'POST' }),

  resumeSession: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/resume`, { method: 'POST' }),

  cancelSession: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/cancel`, { method: 'POST' }),

  terminateSession: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/terminate`, { method: 'POST' }),

  getStatus: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/status`),

  executeAction: async (sessionId, action) =>
    computerRequest(`/sessions/${sessionId}/actions`, {
      method: 'POST',
      body: JSON.stringify(action),
    }),

  getActions: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/actions`),

  getScreenshots: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/screenshots`),

  executeGoal: async (sessionId, goal, context) => {
    const url = `${API_BASE}/computer/sessions/${sessionId}/execute`;
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ goal, context }),
    });
    if (!response.ok) throw new Error(`Execute goal failed: ${response.status}`);
    return response;
  },

  getCheckpoint: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/checkpoint`),

  restoreCheckpoint: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/checkpoint/restore`, { method: 'POST' }),

  getVerification: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/verification`),

  getRecovery: async (sessionId) =>
    computerRequest(`/sessions/${sessionId}/recovery`),
};
