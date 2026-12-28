const API_BASE = import.meta.env.VITE_API_BASE || '/api';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    let message = `Request failed (HTTP ${response.status})`;
    try {
      const data = await response.json();
      if (data?.error) message = data.error;
    } catch {
      // Ignore non-JSON error body
    }
    throw new Error(message);
  }

  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return response.json();
  }
  return response.text();
}

export const api = {
  health: () => request('/health'),
  getConfig: () => request('/config'),
  runPipeline: (payload) =>
    request('/pipeline/run', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listRuns: () => request('/runs'),
  getRun: (runId) => request(`/runs/${runId}`),
  deleteRun: (runId) => request(`/runs/${runId}`, { method: 'DELETE' }),
  analyzeRequirements: (payload) =>
    request('/agents/1-requirements', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  retrieveLiterature: (payload) =>
    request('/agents/2-literature', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  extractProperties: (payload) =>
    request('/agents/3-extraction', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  validateEvidence: (payload) =>
    request('/agents/4-validation', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  rankMaterials: (payload) =>
    request('/agents/5-ranking', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  verifyClaims: (payload) =>
    request('/agents/6-verification', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  generateRecommendation: (payload) =>
    request('/agents/7-recommendation', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getDatabases: (material = 'SiC', property = 'Thermal conductivity') =>
    request(
      `/databases?material=${encodeURIComponent(material)}&property=${encodeURIComponent(property)}`
    ),
  exportUrl: (runId, format) => `${API_BASE}/runs/${runId}/export/${format}`,
};
