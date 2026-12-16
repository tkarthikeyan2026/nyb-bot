const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    throw new Error(data?.detail || 'The service is temporarily unavailable.');
  }
  return data;
}

export function getHealth() {
  return request('/api/health');
}

export function getKnowledgeStatus() {
  return request('/api/knowledge/status');
}

export function sendChat(question, history) {
  return request('/api/chat', {
    method: 'POST',
    body: JSON.stringify({ question, history }),
  });
}

export function refreshKnowledge() {
  return request('/api/knowledge/refresh', { method: 'POST' });
}
