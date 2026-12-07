const API_BASE = '';

export function getStoredToken() {
  return localStorage.getItem('pulsehr_token') || '';
}

export function setStoredAuth(token, user) {
  if (token) {
    localStorage.setItem('pulsehr_token', token);
    localStorage.setItem('pulsehr_user', JSON.stringify(user));
  } else {
    localStorage.removeItem('pulsehr_token');
    localStorage.removeItem('pulsehr_user');
  }
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem('pulsehr_user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data?.detail;
    const msg =
      typeof detail === 'string'
        ? detail
        : detail?.message || JSON.stringify(detail) || `Request failed (${res.status})`;
    const err = new Error(msg);
    err.status = res.status;
    err.payload = detail;
    throw err;
  }
  return data;
}

export function formatINR(value) {
  return '₹' + Math.round(Number(value || 0)).toLocaleString('en-IN');
}

export async function downloadAuthenticatedFile(path, filename) {
  const token = getStoredToken();
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    throw new Error(`Download failed (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
