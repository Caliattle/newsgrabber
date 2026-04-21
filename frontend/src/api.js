const BASE = '/api';

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const err = new Error(body.detail || `Request failed: ${res.status}`);
    err.status = res.status;
    throw err;
  }
  if (res.status === 204) return null;
  return res.json();
}

export function login(username, password, rememberMe) {
  return request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password, remember_me: rememberMe }),
  });
}

export function logout() {
  return request('/auth/logout', { method: 'POST' });
}

export function getMe() {
  return request('/auth/me');
}

export function getTopics() {
  return request('/topics');
}

export function saveUserTopics(topicIds) {
  return request('/user/topics', {
    method: 'POST',
    body: JSON.stringify({ topic_ids: topicIds }),
  });
}

export function getUserTopics() {
  return request('/user/topics');
}

export function getDigest({ topic_id, limit, offset } = {}) {
  const query = new URLSearchParams();
  if (topic_id != null) query.set('topic_id', topic_id);
  if (limit != null) query.set('limit', limit);
  if (offset != null) query.set('offset', offset);
  const qs = query.toString();
  return request(`/digest${qs ? `?${qs}` : ''}`);
}

export function getArchive(params = {}) {
  const query = new URLSearchParams();
  if (params.topic_id) query.set('topic_id', params.topic_id);
  if (params.keyword) query.set('keyword', params.keyword);
  if (params.date_from) query.set('date_from', params.date_from);
  if (params.date_to) query.set('date_to', params.date_to);
  if (params.page) query.set('page', params.page);
  if (params.page_size) query.set('page_size', params.page_size);
  const qs = query.toString();
  return request(`/archive${qs ? `?${qs}` : ''}`);
}
