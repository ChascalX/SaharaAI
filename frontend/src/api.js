/**
 * Centralized API client for SaharaAI FastAPI backend.
 */

async function request(url, options = {}) {
  const res = await fetch(url, options);
  const contentType = res.headers.get('content-type') || '';
  const data = contentType.includes('application/json')
    ? await res.json()
    : await res.text();

  if (!res.ok) {
    const message =
      (typeof data === 'object' && data?.detail) ||
      (typeof data === 'string' && data) ||
      `Request failed with status ${res.status}`;
    throw new Error(message);
  }
  return data;
}

export const api = {
  getHealth: () => request('/api/health'),
  getDashboard: () => request('/api/dashboard'),
  getSamples: () => request('/api/samples'),
  predictImage: (formData) =>
    request('/api/predict', {
      method: 'POST',
      body: formData,
    }),
  generateAdvisory: (payload) =>
    request('/api/advisory', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getHistory: ({ search = '', predicted_class = 'all', category = 'all' } = {}) => {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (predicted_class && predicted_class !== 'all') params.set('predicted_class', predicted_class);
    if (category && category !== 'all') params.set('category', category);
    return request(`/api/history?${params.toString()}`);
  },
  getHistoryDetail: (id) => request(`/api/history/${encodeURIComponent(id)}`),
  deleteHistory: (id) =>
    request(`/api/history/${encodeURIComponent(id)}`, { method: 'DELETE' }),
};
