/**
 * Farm Intel - API helpers and auth
 */
(function () {
  const API = window.FarmIntel?.API_BASE || '';

  function get(url, opts) {
    return fetch(API + url, { credentials: 'include', ...opts });
  }

  function post(url, data, opts) {
    return fetch(API + url, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...(opts?.headers || {}) },
      body: JSON.stringify(data),
      ...opts,
    });
  }

  function put(url, data, opts) {
    return fetch(API + url, {
      method: 'PUT',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...(opts?.headers || {}) },
      body: JSON.stringify(data),
      ...opts,
    });
  }

  function del(url, opts) {
    return fetch(API + url, { method: 'DELETE', credentials: 'include', ...opts });
  }

  function json(r) {
    if (!r.ok) throw new Error(r.statusText || 'Request failed');
    return r.json();
  }

  window.FarmIntel = window.FarmIntel || {};
  window.FarmIntel.api = { get, post, put, delete: del, json };
  window.FarmIntel.requireAuth = function (cb) {
    get('/api/me').then(r => {
      if (!r.ok) {
        window.location.href = '/login';
        return;
      }
      r.json().then(cb);
    });
  };
})();
