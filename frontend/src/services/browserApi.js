import { api } from './api';

const BROWSER_API = '/browser';

export const browserApi = {
  createSession: async (metadata = {}) => {
    const response = await api.request(`${BROWSER_API}/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ metadata }),
    });
    return response;
  },

  listSessions: async () => {
    const response = await api.request(`${BROWSER_API}/sessions`);
    return response;
  },

  getSession: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}`);
    return response;
  },

  closeSession: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}`, {
      method: 'DELETE',
    });
    return response;
  },

  navigate: async (sessionId, url) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/navigate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    return response;
  },

  click: async (sessionId, target, selector = null) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/click`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target, selector }),
    });
    return response;
  },

  typeText: async (sessionId, target, text, selector = null) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/type`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target, text, selector }),
    });
    return response;
  },

  selectOption: async (sessionId, target, value, selector = null) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/select`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target, value, selector }),
    });
    return response;
  },

  scroll: async (sessionId, direction = 'down', amount = 500) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/scroll`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ direction, amount }),
    });
    return response;
  },

  goBack: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/back`, {
      method: 'POST',
    });
    return response;
  },

  goForward: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/forward`, {
      method: 'POST',
    });
    return response;
  },

  reload: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/reload`, {
      method: 'POST',
    });
    return response;
  },

  waitFor: async (sessionId, condition = 'load', timeout = 10) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/wait`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ condition, timeout }),
    });
    return response;
  },

  screenshot: async (sessionId, fullPage = false) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/screenshot`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ full_page: fullPage }),
    });
    return response;
  },

  extractText: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/observe`, {
      method: 'POST',
    });
    return response;
  },

  observe: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/observe`, {
      method: 'POST',
    });
    return response;
  },

  executeAction: async (sessionId, actionType, target = '', parameters = {}) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/action`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action_type: actionType, target, parameters }),
    });
    return response;
  },

  getActions: async (sessionId) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/actions`);
    return response;
  },

  getPendingApprovals: async (sessionId = null) => {
    const url = sessionId
      ? `${BROWSER_API}/approvals/pending?session_id=${sessionId}`
      : `${BROWSER_API}/approvals/pending`;
    const response = await api.request(url);
    return response;
  },

  handleApproval: async (requestId, action) => {
    const response = await api.request(`${BROWSER_API}/approvals/${requestId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action }),
    });
    return response;
  },

  download: async (sessionId, url) => {
    const response = await api.request(`${BROWSER_API}/sessions/${sessionId}/download`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    return response;
  },

  // ─── Autonomous Browser Use Tasks (Phase 24) ──────────────────────────

  createUseTask: async (task, startUrl = null, maxSteps = 10) => {
    const body = { task, max_steps: maxSteps, require_approval_for_sensitive_actions: true };
    if (startUrl) body.start_url = startUrl;
    const response = await api.request(`${BROWSER_API}/use/tasks`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    return response;
  },

  listUseTasks: async (limit = 20, offset = 0) => {
    const response = await api.request(`${BROWSER_API}/use/tasks?limit=${limit}&offset=${offset}`);
    return response;
  },

  getUseTask: async (taskId) => {
    const response = await api.request(`${BROWSER_API}/use/tasks/${taskId}`);
    return response;
  },

  cancelUseTask: async (taskId) => {
    const response = await api.request(`${BROWSER_API}/use/tasks/${taskId}/cancel`, {
      method: 'POST',
    });
    return response;
  },

  decideUseTask: async (taskId, decision, reason = '') => {
    const response = await api.request(`${BROWSER_API}/use/tasks/${taskId}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision, reason }),
    });
    return response;
  },
};
