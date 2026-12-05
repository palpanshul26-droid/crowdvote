const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

export function resolveApiUrl(path) {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  return `${API_BASE}${path}`;
}

export async function checkBackendHealth() {
  const res = await fetch(resolveApiUrl('/api/health'));
  if (!res.ok) throw new Error('Backend unreachable');
  return res.json();
}

export async function analyzeUploadedFile(file) {
  const form = new FormData();
  form.append('file', file);

  const res = await fetch(resolveApiUrl('/api/analyze/upload'), {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to analyze uploaded video.');
  }
  return res.json();
}

export async function analyzeVideoUrl(url, uid) {
  const res = await fetch(resolveApiUrl('/api/analyze/url'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, uid }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to analyze video URL.');
  }
  return res.json();
}

export async function renderViralClip(payload) {
  const res = await fetch(resolveApiUrl('/api/clips/render'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Clip rendering failed.');
  }
  return res.json();
}
