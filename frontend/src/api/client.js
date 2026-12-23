import axios from 'axios';

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api';

export const api = axios.create({
  baseURL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
});

export function extractErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (error?.response?.data?.detail) {
    const detail = error.response.data.detail;
    return typeof detail === 'string' ? detail : JSON.stringify(detail);
  }
  if (error?.message === 'Network Error') {
    return 'Unable to reach the BriefReady server. Please verify the backend is running.';
  }
  return error?.message || fallback;
}

// Health
export const getHealth = () => api.get('/health').then((r) => r.data);

// Projects
export const listProjects = () => api.get('/projects').then((r) => r.data);
export const startProject = (initialIdea, signal) =>
  api.post('/projects', { initial_idea: initialIdea }, { signal }).then((r) => r.data);

/**
 * Stream real-time SSE stages while initializing a discovery project.
 * Emits authentic stage events only as the backend actually finishes each step.
 */
export async function startProjectStream(initialIdea, { onEvent, signal } = {}) {
  const response = await fetch(`${baseURL}/projects/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({ initial_idea: initialIdea }),
    signal,
  });

  if (!response.ok) {
    let detail = 'Unable to start discovery right now. Please try again.';
    try {
      const errJson = await response.json();
      if (errJson?.detail) detail = typeof errJson.detail === 'string' ? errJson.detail : JSON.stringify(errJson.detail);
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }

  if (!response.body) {
    // Graceful fallback if streaming body is unsupported
    return startProject(initialIdea, signal);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let finalPayload = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const chunks = buffer.split('\n\n');
    buffer = chunks.pop() || '';

    for (const rawBlock of chunks) {
      const lines = rawBlock.split('\n');
      let eventName = 'message';
      let dataStr = '';
      for (const line of lines) {
        if (line.startsWith('event:')) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith('data:')) {
          dataStr += line.slice(5).trim();
        }
      }
      if (!dataStr) continue;
      let parsed = null;
      try {
        parsed = JSON.parse(dataStr);
      } catch {
        continue;
      }
      if (eventName === 'error') {
        throw new Error(parsed?.message || 'Discovery initialization failed.');
      }
      if (eventName === 'complete' && parsed?.data) {
        finalPayload = parsed.data;
      }
      if (onEvent) {
        onEvent({ event: eventName, ...parsed });
      }
    }
  }

  if (!finalPayload) {
    throw new Error('The discovery session ended before returning a result. Please try again.');
  }
  return finalPayload;
}
export const getProject = (projectId) => api.get(`/projects/${projectId}`).then((r) => r.data);
export const deleteProject = (projectId) => api.delete(`/projects/${projectId}`);

// Conversation
export const getConversation = (projectId) =>
  api.get(`/projects/${projectId}/conversation`).then((r) => r.data);
export const sendAnswer = (projectId, payload) =>
  api.post(`/projects/${projectId}/answer`, payload).then((r) => r.data);
export const requestExplanation = (projectId, payload) =>
  api.post(`/projects/${projectId}/explain`, payload).then((r) => r.data);
export const requestNextQuestion = (projectId) =>
  api.post(`/projects/${projectId}/next-question`).then((r) => r.data);
export const reviseAnswer = (projectId, messageId, payload) =>
  api.post(`/projects/${projectId}/messages/${messageId}/revise`, payload).then((r) => r.data);

// Requirements
export const getRequirements = (projectId) =>
  api.get(`/projects/${projectId}/requirements`).then((r) => r.data);
export const createRequirement = (projectId, payload) =>
  api.post(`/projects/${projectId}/requirements`, payload).then((r) => r.data);
export const updateRequirement = (reqId, payload) =>
  api.patch(`/requirements/${reqId}`, payload).then((r) => r.data);
export const deleteRequirement = (reqId) => api.delete(`/requirements/${reqId}`);

// Brief
export const getBrief = (projectId) => api.get(`/projects/${projectId}/brief`).then((r) => r.data);
export const updateBrief = (projectId, contentJson, editedFields = []) =>
  api
    .put(`/projects/${projectId}/brief`, {
      content_json: contentJson,
      edited_fields: editedFields,
    })
    .then((r) => r.data);
export const finalizeBrief = (projectId, finalNotes = '') =>
  api
    .post(`/projects/${projectId}/brief/finalize`, {
      acknowledge_open_items: true,
      final_notes: finalNotes,
    })
    .then((r) => r.data);

// Technology Stack Recommendations
export const getTechStack = (projectId) =>
  api.get(`/projects/${projectId}/tech-stack`).then((r) => r.data);
export const regenerateTechStack = (projectId) =>
  api.post(`/projects/${projectId}/tech-stack/generate`).then((r) => r.data);
export const updateTechRecommendation = (projectId, recId, payload) =>
  api.patch(`/projects/${projectId}/tech-stack/${recId}`, payload).then((r) => r.data);

// Right-side Assistant Bot (clarify doubts, refine prompt, update tech stack)
export const askAssistant = (projectId, message, contextMode = 'general') =>
  api
    .post(`/projects/${projectId}/assistant`, { message, context_mode: contextMode })
    .then((r) => r.data);

export async function downloadBriefPdf(projectId, fallbackTitle = 'briefready-brief') {
  const response = await api.get(`/projects/${projectId}/brief/export/pdf`, {
    responseType: 'blob',
  });
  const blob = new Blob([response.data], { type: 'application/pdf' });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  const disposition = response.headers['content-disposition'] || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  link.href = url;
  link.download = match ? match[1] : `${fallbackTitle.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}
