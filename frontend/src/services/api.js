/**
 * API Service for NOVA Agent backend with Tool Calling SSE support.
 */

const API_BASE = '/api';

export class ApiError extends Error {
  constructor(message, status, code, details) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code || 'API_ERROR';
    this.details = details;
  }
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const defaultHeaders = {
    'Content-Type': 'application/json',
  };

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
    throw new ApiError(
      errorInfo.message || `Request failed with status ${response.status}`,
      response.status,
      errorInfo.code,
      errorInfo.details
    );
  }

  return data;
}

export const api = {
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
      const response = await fetch(`${API_BASE}/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream',
        },
        body: JSON.stringify({
          conversation_id: conversationId,
          message,
        }),
        signal,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        const errorInfo = errorData?.error || {};
        throw new ApiError(
          errorInfo.message || `Chat request failed (${response.status})`,
          response.status,
          errorInfo.code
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
              parsed.type === 'agent_cancelled'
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
};
