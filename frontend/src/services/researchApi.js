import { api } from './api';

const RESEARCH_API = '/research';

export const researchApi = {
  createTask: async ({ query, startUrls, mode = 'crawl', maxPages = 5, maxDepth = 2, ingestIntoRag = false, allowedDomains = null }) => {
    const body = {
      query,
      start_urls: startUrls,
      mode,
      max_pages: maxPages,
      max_depth: maxDepth,
      ingest_into_rag: ingestIntoRag,
    };
    if (allowedDomains && allowedDomains.length > 0) {
      body.allowed_domains = allowedDomains;
    }
    const response = await api.request(`${RESEARCH_API}/tasks`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    return response;
  },

  listTasks: async (limit = 20, offset = 0) => {
    const response = await api.request(`${RESEARCH_API}/tasks?limit=${limit}&offset=${offset}`);
    return response;
  },

  getTask: async (taskId) => {
    const response = await api.request(`${RESEARCH_API}/tasks/${taskId}`);
    return response;
  },

  getTaskPages: async (taskId) => {
    const response = await api.request(`${RESEARCH_API}/tasks/${taskId}/pages`);
    return response;
  },

  ingestTask: async (taskId, pageUrls = null) => {
    const body = pageUrls ? { page_urls: pageUrls } : {};
    const response = await api.request(`${RESEARCH_API}/tasks/${taskId}/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    return response;
  },

  cancelTask: async (taskId) => {
    const response = await api.request(`${RESEARCH_API}/tasks/${taskId}/cancel`, {
      method: 'POST',
    });
    return response;
  },
};
