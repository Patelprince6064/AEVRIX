import { api, API_BASE } from './api';

const ARTIFACTS_PATH = '/artifacts';       // used with api.request() which prepends /api
const ARTIFACTS_URL = `${API_BASE}/artifacts`;    // used with raw fetch()

export const artifactApi = {
  async listArtifacts({ limit = 50, offset = 0 } = {}) {
    const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    return api.request(`${ARTIFACTS_PATH}/?${params}`);
  },

  async getArtifact(artifactId) {
    return api.request(`${ARTIFACTS_PATH}/${artifactId}`);
  },

  async generateArtifact(data) {
    return api.request(`${ARTIFACTS_PATH}/generate`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  async generateArtifactStream(data, callbacks = {}) {
    const token = localStorage.getItem('nova_token');
    const response = await fetch(`${ARTIFACTS_URL}/generate-stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ error: 'Stream failed' }));
      throw new Error(err.detail || err.error || 'Generation failed');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const event = JSON.parse(line.slice(6));
            const handler = callbacks[event.type] || callbacks.onEvent;
            if (handler) handler(event);
          } catch { /* skip malformed */ }
        }
      }
    }
  },

  async deleteArtifact(artifactId) {
    return api.request(`${ARTIFACTS_PATH}/${artifactId}`, { method: 'DELETE' });
  },

  async validateArtifact(artifactId) {
    return api.request(`${ARTIFACTS_PATH}/${artifactId}/validate`, { method: 'POST' });
  },

  getDownloadUrl(artifactId) {
    const token = localStorage.getItem('nova_token');
    return `${ARTIFACTS_URL}/${artifactId}/download${token ? `?token=${token}` : ''}`;
  },

  async downloadArtifact(artifactId, filename) {
    const token = localStorage.getItem('nova_token');
    const url = `${ARTIFACTS_URL}/${artifactId}/download${token ? `?token=${token}` : ''}`;
    const response = await fetch(url);
    if (!response.ok) {
      if (response.status === 401) throw new Error('Not authenticated');
      if (response.status === 404) throw new Error('Artifact not found');
      if (response.status === 409) throw new Error('Artifact is not ready');
      throw new Error('Download failed');
    }
    const blob = await response.blob();
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = blobUrl;
    a.download = filename || `artifact_${artifactId}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(blobUrl);
  },

  async getTemplates() {
    return api.request(`${ARTIFACTS_PATH}/templates`);
  },
};
