---
id: ui-auth-portal
name: Auth Portal (Sign In, Register, Password Reset, Session Guard)
category: frontend_ui
tier: fullstack
stack: [html5, css3, vanilla-js]
dependencies: [js-api-client]
tokens_used: [--bg, --card-bg, --surface, --glass-border, --border, --border-focus, --primary, --primary-hover, --text, --text-muted, --shadow-md]
adaptable_slots: [brand_name, post_login_url, admin_post_login_url, min_password_length, show_register_tab]
tags: [auth, login, register, password-reset, session, guard, csrf, rbac, fullstack, dynamic]
priority: 87
---

# Auth Portal (Sign In, Register, Password Reset, Session Guard)

A complete, accessible authentication UI wired to the factory's deterministic FastAPI auth templates (`builtin` and `admin_only` modes). It depends on `js-api-client` (`window.FSApi`) for cookies + `X-CSRF-Token`.

## Server Contract

- `builtin`: `POST /auth/register {email, password>=12}`, `POST /auth/login {email, password}` -> `{user:{id,email,role}, csrf_token}`, `POST /auth/logout` (CSRF), `GET /auth/me` -> `{id,email,role,...}`, `POST /auth/password-reset/request {email}`, `POST /auth/password-reset/confirm {token,new_password}`.
- `admin_only`: `POST /auth/login {password}` -> `{message, csrf_token}`, `GET /auth/me` -> `{role:"admin"}`. Omit the email field and the Register/Reset tabs (the portal auto-detects forms present in the page).

## Usage Hooks

- Forms: `<form data-auth-form="login|register|reset-request|reset-confirm" data-redirect="index.html">` with named inputs (`email`, `password`, `confirm_password`, `token`, `new_password`).
- Tabs: `[data-auth-tab="login"]` buttons toggle `[data-auth-panel="login"]` sections.
- Logout: any `[data-auth-logout]` element.
- Guard: `<body data-auth-guard="user">` or `data-auth-guard="admin"` redirects to `login.html` when the session is missing or the role is insufficient.
- Role-gated UI: elements with `[data-auth-role="admin"]` are hidden unless the signed-in user has that role; `[data-auth-user-email]` receives the email text.

## Auth Portal Styles (`frontend/assets/css/auth-portal.css`)

```css title="frontend/assets/css/auth-portal.css"
.ap-wrap { min-height: 100vh; display: grid; place-items: center; padding: 2rem 1rem; box-sizing: border-box; }
.ap-card {
  width: 100%; max-width: 28rem; box-sizing: border-box; padding: 2rem 1.75rem;
  background: var(--card-bg, #11182b); color: var(--text, #f1f5f9);
  border: 1px solid var(--glass-border, rgba(255,255,255,.12)); border-radius: 1rem;
  box-shadow: var(--shadow-md, 0 12px 32px rgba(0,0,0,.35));
}
.ap-title { margin: 0 0 .25rem; font-size: 1.6rem; }
.ap-sub { margin: 0 0 1.25rem; color: var(--text-muted, #94a3b8); }
.ap-tabs { display: flex; gap: .5rem; margin-bottom: 1.25rem; flex-wrap: wrap; }
.ap-tab {
  flex: 1 1 auto; padding: .55rem .9rem; border-radius: .6rem; cursor: pointer;
  border: 1px solid var(--border, #263248); background: transparent; color: var(--text-muted, #94a3b8); font: inherit;
}
.ap-tab[aria-selected="true"] { background: var(--primary, #3b82f6); border-color: var(--primary, #3b82f6); color: var(--primary-fg, #fff); }
.ap-panel[hidden] { display: none; }
.ap-field { display: grid; gap: .35rem; margin-bottom: 1rem; }
.ap-field label { font-size: .9rem; color: var(--text-muted, #94a3b8); }
.ap-field input {
  width: 100%; box-sizing: border-box; padding: .7rem .85rem; border-radius: .6rem; font: inherit;
  border: 1px solid var(--border, #263248); background: var(--surface, #0b1220); color: var(--text, #f1f5f9);
}
.ap-field input:focus { outline: 2px solid var(--border-focus, #60a5fa); outline-offset: 1px; }
.ap-hint { font-size: .8rem; color: var(--text-muted, #94a3b8); }
.ap-error { min-height: 1.2rem; margin: 0 0 .75rem; color: #f87171; font-size: .9rem; }
.ap-btn {
  width: 100%; padding: .8rem 1rem; border: 0; border-radius: .6rem; cursor: pointer; font: inherit; font-weight: 600;
  background: var(--primary, #3b82f6); color: var(--primary-fg, #fff);
}
.ap-btn:hover { background: var(--primary-hover, #2563eb); }
.ap-btn[disabled] { opacity: .6; cursor: progress; }
.ap-back { display: inline-block; margin-top: 1rem; color: var(--text-muted, #94a3b8); }
```

## Auth Portal Script (`frontend/assets/js/auth-portal.js`)

```javascript title="frontend/assets/js/auth-portal.js"
/* Auth portal behaviour. Classic script; requires window.FSApi (js-api-client). */
(function (global, doc) {
  'use strict';
  var api = global.FSApi;
  var MIN_PASSWORD = parseInt(global.FS_MIN_PASSWORD || '12', 10);
  var USER_KEY = 'fs_user';

  function toast(kind, message) {
    var t = global.FSToast || global.toast;
    if (t && typeof t[kind] === 'function') t[kind](message);
  }

  function setError(form, message) {
    var box = form.querySelector('[data-auth-error]');
    if (box) box.textContent = message || '';
  }

  function formData(form) {
    var out = {};
    Array.prototype.forEach.call(form.elements, function (el) {
      if (el.name) out[el.name] = el.value;
    });
    return out;
  }

  function saveUser(user) {
    try {
      if (user) global.sessionStorage.setItem(USER_KEY, JSON.stringify(user));
      else global.sessionStorage.removeItem(USER_KEY);
    } catch (e) { /* ignore */ }
  }

  function currentUser() {
    try { return JSON.parse(global.sessionStorage.getItem(USER_KEY) || 'null'); } catch (e) { return null; }
  }

  function validate(kind, data) {
    if (kind === 'login' || kind === 'register') {
      if ('email' in data && !/^\S+@\S+\.\S+$/.test(data.email || '')) return 'Enter a valid email address.';
      if (!data.password) return 'Password is required.';
    }
    if (kind === 'register') {
      if ((data.password || '').length < MIN_PASSWORD) return 'Password must be at least ' + MIN_PASSWORD + ' characters.';
      if ('confirm_password' in data && data.password !== data.confirm_password) return 'Passwords do not match.';
    }
    if (kind === 'reset-confirm') {
      if (!data.token) return 'Reset token is required.';
      if ((data.new_password || '').length < MIN_PASSWORD) return 'New password must be at least ' + MIN_PASSWORD + ' characters.';
    }
    if (kind === 'reset-request' && !/^\S+@\S+\.\S+$/.test(data.email || '')) return 'Enter a valid email address.';
    return '';
  }

  function submit(form) {
    var kind = form.getAttribute('data-auth-form');
    var data = formData(form);
    var problem = validate(kind, data);
    setError(form, problem);
    if (problem) return;
    var button = form.querySelector('button[type="submit"]');
    if (button) button.disabled = true;
    var request;
    if (kind === 'login') {
      request = api.post('/auth/login', 'email' in data ? { email: data.email, password: data.password } : { password: data.password }, { silent: true })
        .then(function (res) {
          if (res && res.csrf_token) api.setCsrf(res.csrf_token);
          saveUser(res && res.user ? res.user : { role: 'admin' });
          var role = res && res.user ? res.user.role : 'admin';
          var target = role === 'admin' && form.getAttribute('data-admin-redirect')
            ? form.getAttribute('data-admin-redirect')
            : (form.getAttribute('data-redirect') || 'index.html');
          global.location.href = target;
        });
    } else if (kind === 'register') {
      request = api.post('/auth/register', { email: data.email, password: data.password }, { silent: true })
        .then(function () {
          toast('success', 'Account created. You can sign in now.');
          form.reset();
          var tab = doc.querySelector('[data-auth-tab="login"]');
          if (tab) tab.click();
        });
    } else if (kind === 'reset-request') {
      request = api.post('/auth/password-reset/request', { email: data.email }, { silent: true })
        .then(function () { toast('success', 'If that email exists, a reset link has been sent.'); form.reset(); });
    } else if (kind === 'reset-confirm') {
      request = api.post('/auth/password-reset/confirm', { token: data.token, new_password: data.new_password }, { silent: true })
        .then(function () { toast('success', 'Password updated. Please sign in.'); form.reset(); });
    } else {
      return;
    }
    request.catch(function (err) { setError(form, err && err.message ? err.message : 'Request failed.'); })
      .then(function () { if (button) button.disabled = false; });
  }

  function activateTab(name) {
    doc.querySelectorAll('[data-auth-tab]').forEach(function (tab) {
      tab.setAttribute('aria-selected', tab.getAttribute('data-auth-tab') === name ? 'true' : 'false');
    });
    doc.querySelectorAll('[data-auth-panel]').forEach(function (panel) {
      panel.hidden = panel.getAttribute('data-auth-panel') !== name;
    });
  }

  function applyRoleUi(user) {
    doc.querySelectorAll('[data-auth-role]').forEach(function (el) {
      var needed = el.getAttribute('data-auth-role');
      el.hidden = !(user && user.role === needed);
    });
    doc.querySelectorAll('[data-auth-user-email]').forEach(function (el) {
      el.textContent = user && user.email ? user.email : '';
    });
  }

  function guard() {
    var need = doc.body && doc.body.getAttribute('data-auth-guard');
    if (!need) return;
    api.get('/auth/me', null, { silent: true, silent401: true }).then(function (me) {
      var user = me && me.role ? me : null;
      if (!user || (need === 'admin' && user.role !== 'admin')) {
        global.location.href = api.loginUrl;
        return;
      }
      saveUser(user);
      applyRoleUi(user);
    }).catch(function () { global.location.href = api.loginUrl; });
  }

  function logout() {
    api.post('/auth/logout', {}, { silent: true }).catch(function () { return null; }).then(function () {
      api.setCsrf(null);
      saveUser(null);
      global.location.href = api.loginUrl;
    });
  }

  doc.addEventListener('DOMContentLoaded', function () {
    doc.querySelectorAll('[data-auth-form]').forEach(function (form) {
      form.setAttribute('novalidate', 'novalidate');
      form.addEventListener('submit', function (event) { event.preventDefault(); submit(form); });
    });
    doc.querySelectorAll('[data-auth-tab]').forEach(function (tab) {
      tab.addEventListener('click', function () { activateTab(tab.getAttribute('data-auth-tab')); });
    });
    doc.querySelectorAll('[data-auth-logout]').forEach(function (el) {
      el.addEventListener('click', function (event) { event.preventDefault(); logout(); });
    });
    applyRoleUi(currentUser());
    guard();
  });

  global.FSAuth = { currentUser: currentUser, logout: logout, activateTab: activateTab };
})(window, document);
```

## Login Page (`frontend/login.html`)

```html title="frontend/login.html"
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sign in</title>
  <link rel="stylesheet" href="assets/css/auth-portal.css">
  <script src="assets/js/api-client.js" defer></script>
  <script src="assets/js/auth-portal.js" defer></script>
</head>
<body>
  <main class="ap-wrap">
    <section class="ap-card" aria-labelledby="ap-title">
      <h1 class="ap-title" id="ap-title">Welcome back</h1>
      <p class="ap-sub">Sign in to continue.</p>
      <div class="ap-tabs" role="tablist">
        <button class="ap-tab" type="button" role="tab" data-auth-tab="login" aria-selected="true">Sign in</button>
        <button class="ap-tab" type="button" role="tab" data-auth-tab="register" aria-selected="false">Register</button>
        <button class="ap-tab" type="button" role="tab" data-auth-tab="reset" aria-selected="false">Reset</button>
      </div>
      <div class="ap-panel" data-auth-panel="login">
        <form data-auth-form="login" data-redirect="index.html" data-admin-redirect="admin/index.html">
          <div class="ap-field"><label for="login-email">Email</label><input id="login-email" name="email" type="email" autocomplete="username" required></div>
          <div class="ap-field"><label for="login-password">Password</label><input id="login-password" name="password" type="password" autocomplete="current-password" required></div>
          <p class="ap-error" data-auth-error role="alert"></p>
          <button class="ap-btn" type="submit">Sign in</button>
        </form>
      </div>
      <div class="ap-panel" data-auth-panel="register" hidden>
        <form data-auth-form="register">
          <div class="ap-field"><label for="reg-email">Email</label><input id="reg-email" name="email" type="email" autocomplete="email" required></div>
          <div class="ap-field"><label for="reg-password">Password</label><input id="reg-password" name="password" type="password" autocomplete="new-password" minlength="12" required><span class="ap-hint">At least 12 characters.</span></div>
          <div class="ap-field"><label for="reg-confirm">Confirm password</label><input id="reg-confirm" name="confirm_password" type="password" autocomplete="new-password" required></div>
          <p class="ap-error" data-auth-error role="alert"></p>
          <button class="ap-btn" type="submit">Create account</button>
        </form>
      </div>
      <div class="ap-panel" data-auth-panel="reset" hidden>
        <form data-auth-form="reset-request">
          <div class="ap-field"><label for="reset-email">Email</label><input id="reset-email" name="email" type="email" autocomplete="email" required></div>
          <p class="ap-error" data-auth-error role="alert"></p>
          <button class="ap-btn" type="submit">Send reset link</button>
        </form>
      </div>
      <a class="ap-back" href="index.html">&larr; Back to Home</a>
    </section>
  </main>
</body>
</html>
```
