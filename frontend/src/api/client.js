export function buildAuthHeaders(authToken, extraHeaders = {}) {
  const headers = { ...extraHeaders };
  const token = (authToken || '').trim();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

export async function apiFetch(path, authToken, opts = {}, onUnauthorized) {
  const o = { method: 'GET', ...opts };
  o.headers = buildAuthHeaders(authToken, o.headers);
  const resp = await fetch(path, o);
  const dataStatus = resp.headers.get('X-CMO-Data-Status') || null;
  const traceHeader = resp.headers.get('X-Trace-Id') || null;
  let body = null;
  try {
    body = await resp.json();
  } catch {
    body = null;
  }
  if (resp.status === 401 && typeof onUnauthorized === 'function') {
    onUnauthorized((body && body.detail) || 'Valid Bearer token required for /api/v1/* endpoints.');
  }
  return { ok: resp.ok, status: resp.status, dataStatus, traceHeader, data: body };
}
