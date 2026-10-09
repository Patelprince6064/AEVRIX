/**
 * API Service for AEVRIX Agent backend with Tool Calling SSE support.
 */

export function getApiBaseUrl() {
  const envUrl = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
  if (!envUrl) return '/api';
  if (envUrl.endsWith('/api')) return envUrl;
  return `${envUrl}/api`;
}

export const API_BASE = getApiBaseUrl();

export function resolveApiUrl(endpoint) {
  if (typeof endpoint !== 'string') return endpoint;
  if (endpoint.startsWith('http://') || endpoint.startsWith('https://')) {
    return endpoint;
  }
  const clean = endpoint.startsWith('/api')
    ? endpoint.slice(4)
    : endpoint.startsWith('/')
      ? endpoint
      : `/${endpoint}`;
  return `${API_BASE}${clean}`;
}

export class ApiError extends Error {
  constructor(message, status, code, details) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code || 'API_ERROR';
    this.details = details;
  }
}

function isAuthEndpoint(endpoint) {
  return endpoint.startsWith('/auth/');
}

function parseErrorMessage(data, fallback) {
  if (!data) return fallback;
  // Backend AuthService errors come as FastAPI HTTPException:
  // { detail: { code, message } } | { detail: "..." } | { detail: [...] }
  const detail = data.detail;
  if (detail) {
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail.map((d) => d.msg || d.message || JSON.stringify(d)).join(', ');
    }
    if (typeof detail === 'object') {
      if (detail.message) return detail.message;
      if (detail.msg) return detail.msg;
    }
  }
  const err = data.error || {};
  if (typeof err === 'string') return err;
  if (err.message) return err.message;
  if (data.message) return data.message;
  return fallback;
}

function parseErrorCode(data) {
  return data?.detail?.code || data?.error?.code || 'API_ERROR';
}

function handleAuthError() {
  localStorage.removeItem('nova_token');
  localStorage.removeItem('nova_user');
  window.dispatchEvent(new CustomEvent('nova:auth-error'));
  if (window.location.pathname !== '/agent' && !window.location.pathname.startsWith('/agent')) {
    window.location.href = '/agent';
  }
}

async function request(endpoint, options = {}) {
  const url = resolveApiUrl(endpoint);
  const defaultHeaders = {
    'Content-Type': 'application/json',
  };

  // Add authentication token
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
    // Never wipe the session for the auth endpoints themselves:
    // a failed login/register/Google attempt must not clear state or redirect.
    if (response.status === 401 && !isAuthEndpoint(endpoint)) {
      handleAuthError();
    }
    throw new ApiError(
      parseErrorMessage(data, `Request failed with status ${response.status}`),
      response.status,
      parseErrorCode(data),
      data?.detail?.details || data?.error?.details
    );
  }

  return data;
}

export const api = {
  get: async (url, options = {}) => {
    const fullUrl = resolveApiUrl(url);
    const token = localStorage.getItem('nova_token');
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const response = await fetch(fullUrl, { ...options, headers });
    if (!response.ok) throw new Error(`API error: ${response.status}`);
    return response.json();
  },
  post: async (url, body = {}, options = {}) => {
    const fullUrl = resolveApiUrl(url);
    const token = localStorage.getItem('nova_token');
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    const response = await fetch(fullUrl, { method: 'POST', body: JSON.stringify(body), ...options, headers });
    if (!response.ok) throw new Error(`API error: ${response.status}`);
    return response.json();
  },
  request,
  checkHealth: async () => request('/health'),

  listConversations: async (limit = 100, offset = 0) =>
    request(`/conversations?limit=${limit}&offset=${offset}`),

  createConversation: async (title = 'New Conversation') =>
    request('/conversations', {
      method: 'POST',
      body: JSON.stringify({ title }),
    }),

  getConversation: async (id) => request(`/conversations/${id}`),

  updateConversation: async (id, title) =>
    request(`/conversations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    }),

  deleteConversation: async (id) =>
    request(`/conversations/${id}`, {
      method: 'DELETE',
    }),

  cancelAgentTask: async (taskId) =>
    request(`/agent/${taskId}/cancel`, {
      method: 'POST',
    }),

  getAgentTask: async (taskId) => request(`/agent/${taskId}`),

  getTaskSteps: async (taskId) => request(`/agent/${taskId}/steps`),

  // Multi-Agent Orchestration API
  createOrchestratedTask: async (message, conversationId = null) =>
    request('/tasks', {
      method: 'POST',
      body: JSON.stringify({ message, conversation_id: conversationId }),
    }),

  getOrchestratedTask: async (taskId) => request(`/tasks/${taskId}`),

  getOrchestratedTaskStatus: async (taskId) => request(`/tasks/${taskId}/status`),

  getOrchestratedTaskAgents: async (taskId) => request(`/tasks/${taskId}/agents`),

  getOrchestratedTaskTree: async (taskId) => request(`/tasks/${taskId}/tree`),

  getOrchestratedTaskResults: async (taskId) => request(`/tasks/${taskId}/results`),

  getOrchestratedTaskTimeline: async (taskId) => request(`/tasks/${taskId}/timeline`),

  cancelOrchestratedTask: async (taskId) =>
    request(`/tasks/${taskId}/cancel`, { method: 'POST' }),

  getTaskApprovals: async (taskId) => request(`/tasks/${taskId}/approvals`),

  approveAction: async (approvalId) =>
    request(`/tasks/approvals/${approvalId}/approve`, { method: 'POST' }),

  rejectAction: async (approvalId) =>
    request(`/tasks/approvals/${approvalId}/reject`, { method: 'POST' }),

  streamOrchestration: async ({
    message,
    conversationId,
    onEvent,
    onDone,
    onError,
    signal,
  }) => {
    try {
      const headers = {
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream',
      };
      const token = localStorage.getItem('nova_token');
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }

      const response = await fetch(`${API_BASE}/tasks?stream=true`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          message,
          conversation_id: conversationId,
        }),
        signal,
      });

      if (!response.ok) {
        if (response.status === 401) {
          handleAuthError();
        }
        const errorData = await response.json().catch(() => null);
        throw new ApiError(
          parseErrorMessage(errorData, `Orchestration request failed (${response.status})`),
          response.status,
          parseErrorCode(errorData)
        );
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed || !trimmed.startsWith('data:')) continue;

          const jsonStr = trimmed.replace(/^data:\s*/, '');
          try {
            const parsed = JSON.parse(jsonStr);
            if (parsed.type === 'orchestration_completed') {
              onDone?.(parsed);
            } else if (parsed.type === 'error') {
              onError?.(new ApiError(parsed.error || 'Orchestration error', 500, 'ORCHESTRATION_ERROR'));
            } else {
              onEvent?.(parsed);
            }
          } catch (err) {
            console.warn('Failed to parse orchestration SSE line:', line, err);
          }
        }
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        console.log('Orchestration stream aborted by user');
        return;
      }
      onError?.(err instanceof ApiError ? err : new ApiError(err.message || 'Connection failed', 0, 'NETWORK_ERROR'));
    }
  },

  // File Upload & Management API
  uploadFile: async (file, conversationId = null) => {
    const formData = new FormData();
    formData.append('file', file);
    if (conversationId) formData.append('conversation_id', conversationId);

    const token = localStorage.getItem('nova_token');
    const headers = {};
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const response = await fetch(`${API_BASE}/files/upload`, {
      method: 'POST',
      headers,
      body: formData,
    });

    const data = await response.json();
    if (!response.ok) {
      throw new ApiError(
        data?.detail?.message || 'File upload failed',
        response.status,
        data?.detail?.code
      );
    }
    return data;
  },

  listFiles: async (conversationId = null) => {
    const params = conversationId ? `?conversation_id=${conversationId}` : '';
    return request(`/files${params}`);
  },

  getFile: async (fileId) => request(`/files/${fileId}`),

  previewFile: async (fileId) => request(`/files/${fileId}/preview`),

  searchFile: async (fileId, query) =>
    request(`/files/${fileId}/search?query=${encodeURIComponent(query)}`),

  deleteFile: async (fileId) =>
    request(`/files/${fileId}`, { method: 'DELETE' }),

  downloadFile: async (fileId) => {
    const token = localStorage.getItem('nova_token');
    const headers = {};
    if (token) headers['Authorization'] = `Bearer ${token}`;
    return fetch(`${API_BASE}/files/${fileId}/download`, { headers });
  },

  // Document Knowledge / RAG API
  queryDocuments: async (query, fileIds = null) =>
    request('/documents/query', {
      method: 'POST',
      body: JSON.stringify({ query, file_ids: fileIds }),
    }),

  listDocuments: async () => request('/documents'),

  deleteDocument: async (documentId) =>
    request(`/documents/${documentId}`, { method: 'DELETE' }),

  // Phase 16: Skills API
  listSkills: async (category = null, includeDisabled = false) => {
    const params = new URLSearchParams();
    if (category) params.set('category', category);
    if (includeDisabled) params.set('include_disabled', 'true');
    const qs = params.toString();
    return request(`/skills${qs ? '?' + qs : ''}`);
  },

  getSkill: async (skillId) => request(`/skills/${skillId}`),

  createSkill: async (skillData) =>
    request('/skills', {
      method: 'POST',
      body: JSON.stringify(skillData),
    }),

  updateSkill: async (skillId, updates) =>
    request(`/skills/${skillId}`, {
      method: 'PUT',
      body: JSON.stringify(updates),
    }),

  deleteSkill: async (skillId) =>
    request(`/skills/${skillId}`, { method: 'DELETE' }),

  enableSkill: async (skillId) =>
    request(`/skills/${skillId}/enable`, { method: 'POST' }),

  disableSkill: async (skillId) =>
    request(`/skills/${skillId}/disable`, { method: 'POST' }),

  executeSkill: async (skillId, input = {}, conversationId = null) =>
    request(`/skills/${skillId}/execute`, {
      method: 'POST',
      body: JSON.stringify({ input, conversation_id: conversationId }),
    }),

  discoverSkills: async (requestText) =>
    request('/skills/discover', {
      method: 'POST',
      body: JSON.stringify({ request: requestText }),
    }),

  validateSkill: async (skillData) =>
    request('/skills/validate', {
      method: 'POST',
      body: JSON.stringify(skillData),
    }),

  initializeSystemSkills: async () =>
    request('/skills/initialize-system', { method: 'POST' }),

  // Chat Streaming via Server-Sent Events (SSE) supporting Planning & Tool Events
  streamChat: async ({
    conversationId,
    message,
    onChunk,
    onToolEvent,
    onAgentEvent,
    onDone,
    onError,
    signal,
  }) => {
    try {
      const headers = {
        'Content-Type': 'application/json',
        'Accept': 'text/event-stream',
      };
      const token = localStorage.getItem('nova_token');
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }

      const response = await fetch(`${API_BASE}/chat/stream`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          conversation_id: conversationId,
          message,
        }),
        signal,
      });

      if (!response.ok) {
        if (response.status === 401) {
          handleAuthError();
        }
        const errorData = await response.json().catch(() => null);
        throw new ApiError(
          parseErrorMessage(errorData, `Chat request failed (${response.status})`),
          response.status,
          parseErrorCode(errorData)
        );
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed || !trimmed.startsWith('data:')) continue;

          const jsonStr = trimmed.replace(/^data:\s*/, '');
          try {
            const parsed = JSON.parse(jsonStr);

            if (parsed.type === 'chunk') {
              onChunk?.(parsed.content);
            } else if (
              parsed.type === 'tool_call_start' ||
              parsed.type === 'tool_execution_start' ||
              parsed.type === 'tool_execution_complete' ||
              parsed.type === 'tool_execution_error'
            ) {
              onToolEvent?.(parsed);
              onAgentEvent?.(parsed);
            } else if (
              parsed.type === 'agent_start' ||
              parsed.type === 'planning_start' ||
              parsed.type === 'planning_complete' ||
              parsed.type === 'agent_step_start' ||
              parsed.type === 'action_selected' ||
              parsed.type === 'observation_received' ||
              parsed.type === 'plan_updated' ||
              parsed.type === 'retry_start' ||
              parsed.type === 'agent_completed' ||
              parsed.type === 'agent_failed' ||
              parsed.type === 'agent_cancelled' ||
              parsed.type === 'document_sources' ||
              parsed.type === 'orchestration_started' ||
              parsed.type === 'orchestration_completed' ||
              parsed.type === 'orchestration_cancelled' ||
              parsed.type === 'orchestration_failed' ||
              parsed.type === 'task_started' ||
              parsed.type === 'task_completed' ||
              parsed.type === 'task_failed' ||
              parsed.type === 'task_cancelled' ||
              parsed.type === 'task_retrying' ||
              parsed.type === 'task_timeout' ||
              parsed.type === 'subtask_started' ||
              parsed.type === 'subtask_completed' ||
              parsed.type === 'subtask_failed' ||
              parsed.type === 'aggregation_started' ||
              parsed.type === 'conflicts_detected' ||
              parsed.type === 'planning_started' ||
              parsed.type === 'execution_started' ||
              parsed.type === 'verification_started' ||
              parsed.type === 'verification_completed' ||
              parsed.type === 'multi_agent_step' ||
              parsed.type === 'multi_agent_verification'
            ) {
              onAgentEvent?.(parsed);
            } else if (parsed.type === 'done') {
              onDone?.(parsed);
            } else if (parsed.type === 'error') {
              const err = parsed.error || {};
              onError?.(new ApiError(err.message || 'Stream error', 500, err.code));
            }
          } catch (err) {
            console.warn('Failed to parse SSE line:', line, err);
          }
        }
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        console.log('Stream aborted by user');
        return;
      }
      onError?.(err instanceof ApiError ? err : new ApiError(err.message || 'Connection failed', 0, 'NETWORK_ERROR'));
    }
  },

  // Phase 20: Scheduler & Automation API
  listScheduledTasks: async (status = null, limit = 50, offset = 0) => {
    const params = new URLSearchParams();
    if (status) params.set('status', status);
    params.set('limit', limit);
    params.set('offset', offset);
    return request(`/scheduled-tasks?${params.toString()}`);
  },

  getScheduledTask: async (taskId) => request(`/scheduled-tasks/${taskId}`),

  createScheduledTask: async (taskData) =>
    request('/scheduled-tasks', {
      method: 'POST',
      body: JSON.stringify(taskData),
    }),

  updateScheduledTask: async (taskId, updates) =>
    request(`/scheduled-tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    }),

  deleteScheduledTask: async (taskId) =>
    request(`/scheduled-tasks/${taskId}`, { method: 'DELETE' }),

  pauseScheduledTask: async (taskId) =>
    request(`/scheduled-tasks/${taskId}/pause`, { method: 'POST' }),

  resumeScheduledTask: async (taskId) =>
    request(`/scheduled-tasks/${taskId}/resume`, { method: 'POST' }),

  cancelScheduledTask: async (taskId) =>
    request(`/scheduled-tasks/${taskId}/cancel`, { method: 'POST' }),

  runScheduledTaskNow: async (taskId) =>
    request(`/scheduled-tasks/${taskId}/run-now`, { method: 'POST' }),

  getTaskExecutions: async (taskId, limit = 20, offset = 0) =>
    request(`/scheduled-tasks/${taskId}/executions?limit=${limit}&offset=${offset}`),

  parseSchedule: async (text, timezone = 'UTC') =>
    request('/scheduled-tasks/parse', {
      method: 'POST',
      body: JSON.stringify({ text, timezone }),
    }),

  getSchedulerHealth: async () => request('/scheduled-tasks/health'),
};
