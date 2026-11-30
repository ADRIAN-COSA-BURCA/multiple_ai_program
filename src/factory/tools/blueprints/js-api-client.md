---
id: js-api-client
name: Full-Stack REST API Client (CSRF, Sessions, Pagination, Problem Errors)
category: frontend_ui
tier: fullstack
stack: [html5, vanilla-js]
dependencies: none
tokens_used: []
adaptable_slots: [api_base_url, login_page_url, csrf_header_name]
tags: [api, fetch, csrf, session, pagination, rest, fullstack, dynamic, admin, auth]
priority: 88
---

# Full-Stack REST API Client (CSRF, Sessions, Pagination, Problem Errors)

A zero-dependency **classic script** (IIFE, no `type="module"`) exposing `window.FSApi`. It sends cookies with every request (`credentials: "include"`), injects the `X-CSRF-Token` header on every mutating call (fetching it from `GET /auth/csrf` when needed), normalizes RFC-7807 / FastAPI errors into a single `FSApiError`, emits a `fsapi:unauthorized` event on HTTP 401, and builds paginated list queries that match the Full-Stack Studio REST contract.

## REST Contract Assumed By This Client

- Collections live at `/api/<table>`; list responses are `{ "items": [...], "total": 0, "limit": 20, "offset": 0 }`.
- List query params: `limit` (1-100), `offset`, `q` (search), `sort` (e.g. `-created_at`), plus any `filters` as plain query keys.
- `POST` returns `201` + the created row; `PATCH /{id}` returns the updated row; `DELETE /{id}` returns `204`.
- Errors are JSON: `{ "detail": "..." }` or RFC-7807 `{ "type", "title", "status", "detail" }`.
- Auth lives under `/auth/*` (`/auth/login`, `/auth/logout`, `/auth/me`, `/auth/csrf`).

## API Client Script (`frontend/assets/js/api-client.js`)

```javascript title="frontend/assets/js/api-client.js"
/* Full-Stack REST API client. Classic script: exposes window.FSApi. */
(function (global) {
  'use strict';

  var CSRF_KEY = 'fs_csrf_token';
  var CSRF_HEADER = global.FS_CSRF_HEADER || 'X-CSRF-Token';
  var LOGIN_URL = global.FS_LOGIN_URL || 'login.html';
  var BASE = String(global.FS_API_BASE || '').replace(/\/+$/, '');
  var MUTATING = { POST: 1, PUT: 1, PATCH: 1, DELETE: 1 };
  var csrfToken = null;

  try { csrfToken = global.sessionStorage.getItem(CSRF_KEY); } catch (e) { csrfToken = null; }

  function FSApiError(status, message, problem) {
    var err = new Error(message || 'Request failed');
    err.name = 'FSApiError';
    err.status = status;
    err.problem = problem || null;
    return err;
  }

  function setCsrf(token) {
    csrfToken = token || null;
    try {
      if (csrfToken) global.sessionStorage.setItem(CSRF_KEY, csrfToken);
      else global.sessionStorage.removeItem(CSRF_KEY);
    } catch (e) { /* storage unavailable */ }
  }

  function notify(kind, message) {
    var toast = global.FSToast || global.toast;
    if (toast && typeof toast[kind] === 'function') toast[kind](message);
  }

  function messageFrom(data, status) {
    if (data && typeof data === 'object') {
      if (typeof data.detail === 'string') return data.detail;
      if (Array.isArray(data.detail) && data.detail.length) {
        return data.detail.map(function (d) { return (d && d.msg) || String(d); }).join('; ');
      }
      if (typeof data.title === 'string') return data.title;
      if (typeof data.message === 'string') return data.message;
    }
    return 'Request failed (HTTP ' + status + ')';
  }

  function ensureCsrf() {
    if (csrfToken) return Promise.resolve(csrfToken);
    return fetch(BASE + '/auth/csrf', { credentials: 'include', headers: { Accept: 'application/json' } })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) {
        if (data) setCsrf(data.csrf_token || data.csrf || null);
        return csrfToken;
      })
      .catch(function () { return csrfToken; });
  }

  function buildQuery(params) {
    var usp = new URLSearchParams();
    Object.keys(params || {}).forEach(function (key) {
      var value = params[key];
      if (value === undefined || value === null || value === '') return;
      usp.append(key, String(value));
    });
    var qs = usp.toString();
    return qs ? '?' + qs : '';
  }

  function request(method, path, body, options) {
    options = options || {};
    var verb = method.toUpperCase();
    var url = BASE + (path.charAt(0) === '/' ? path : '/' + path);
    var headers = { Accept: 'application/json' };
    var init = { method: verb, credentials: 'include', headers: headers };
    if (body !== undefined && body !== null) {
      headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
    var prepare = MUTATING[verb] && !options.skipCsrf ? ensureCsrf() : Promise.resolve(null);
    return prepare.then(function (token) {
      if (token) headers[CSRF_HEADER] = token;
      return fetch(url, init);
    }).then(function (res) {
      if (res.status === 204) return null;
      return res.text().then(function (text) {
        var data = null;
        if (text) {
          try { data = JSON.parse(text); } catch (e) { data = { detail: text.slice(0, 300) }; }
        }
        if (res.ok) return data;
        if (res.status === 401 && !options.silent401) {
          setCsrf(null);
          global.dispatchEvent(new CustomEvent('fsapi:unauthorized', { detail: { path: path } }));
        }
        var error = FSApiError(res.status, messageFrom(data, res.status), data);
        if (!options.silent) notify('error', error.message);
        throw error;
      });
    });
  }

  global.FSApi = {
    FSApiError: FSApiError,
    setCsrf: setCsrf,
    getCsrf: function () { return csrfToken; },
    loginUrl: LOGIN_URL,
    request: request,
    get: function (path, params, options) { return request('GET', path + buildQuery(params), null, options); },
    post: function (path, body, options) { return request('POST', path, body || {}, options); },
    put: function (path, body, options) { return request('PUT', path, body || {}, options); },
    patch: function (path, body, options) { return request('PATCH', path, body || {}, options); },
    del: function (path, options) { return request('DELETE', path, null, options); },
    list: function (path, opts) {
      opts = opts || {};
      var limit = Math.min(Math.max(parseInt(opts.limit, 10) || 20, 1), 100);
      var page = Math.max(parseInt(opts.page, 10) || 1, 1);
      var params = { limit: limit, offset: (page - 1) * limit, q: opts.q, sort: opts.sort };
      Object.keys(opts.filters || {}).forEach(function (k) { params[k] = opts.filters[k]; });
      return request('GET', path + buildQuery(params), null, opts.requestOptions).then(function (data) {
        if (Array.isArray(data)) return { items: data, total: data.length, limit: limit, offset: 0 };
        return {
          items: (data && data.items) || [],
          total: (data && typeof data.total === 'number') ? data.total : ((data && data.items) || []).length,
          limit: (data && data.limit) || limit,
          offset: (data && data.offset) || 0
        };
      });
    }
  };

  global.addEventListener('fsapi:unauthorized', function () {
    if (global.FS_REDIRECT_ON_401 === false) return;
    var here = global.location.pathname.split('/').pop();
    if (here && here !== LOGIN_URL) global.location.href = LOGIN_URL;
  });
})(window);
```
