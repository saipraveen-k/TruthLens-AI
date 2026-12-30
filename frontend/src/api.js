import { useSession } from './store';

const BASE = import.meta.env.REACT_APP_API_URL || '/api';

async function call(path, { method = 'GET', json, body } = {}) {
  const { token, signOut } = useSession.getState();
  const headers = {};
  if (json) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${BASE}${path}`, { method, headers, body: json ? JSON.stringify(json) : body });
  } catch {
    throw new Error("Can't reach the TruthLens server. Check your connection and try again.");
  }
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);
  if (response.ok && data) return data;
  if (response.status === 401 && token) signOut();
  // FastAPI lists what is wrong with each field when a form isn't valid
  const detail = Array.isArray(data?.detail) ? data.detail[0]?.msg?.replace(/^Value error, /, '') : data?.detail;
  if (response.status === 413) throw new Error('That file is too large. The limit is 10 MB.');
  throw new Error(detail || "The TruthLens server isn't answering. Try again in a moment.");
}

export const checkText = (text) => call('/analyze/text', { method: 'POST', json: { text } });
export const checkLink = (url) => call('/analyze/url', { method: 'POST', json: { url } });
export const checkPdf = (file) => {
  const body = new FormData();
  body.append('file', file);
  return call('/analyze/pdf', { method: 'POST', body });
};
export const getHistory = (offset = 0) => call(`/analyze/history?limit=50&offset=${offset}`);
export const getSaved = (id) => call(`/analyze/article/${encodeURIComponent(id)}`);
export const deleteSaved = (id) => call(`/analyze/article/${encodeURIComponent(id)}`, { method: 'DELETE' });
export const getSources = () => call('/sources/');
export const register = (account) => call('/auth/register', { method: 'POST', json: account });
export const logIn = (account) => call('/auth/login', { method: 'POST', json: account });
