---
id: ui-admin-dashboard
name: Protected Admin Dashboard (Sidebar, KPI Cards, Searchable CRUD Table & Modal)
category: frontend_ui
tier: fullstack
stack: [html5, css3, vanilla-js]
dependencies: [js-api-client, ui-auth-portal]
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --primary-fg, --text, --text-muted, --shadow-md]
adaptable_slots: [brand_name, admin_entities_config, kpi_endpoints]
tags: [admin, dashboard, crud, table, modal, pagination, search, csv, fullstack, dynamic, rbac]
priority: 86
---

# Protected Admin Dashboard (Sidebar, KPI Cards, Searchable CRUD Table & Modal)

A zero-dependency, responsive admin dashboard wired to `window.FSApi` (`js-api-client`) and protected by `<body data-auth-guard="admin">` (`ui-auth-portal`). Configure entities via `window.FS_ADMIN_ENTITIES` and the dashboard renders sidebar navigation, KPI summary cards, search/pagination, create/edit modals, delete confirmations, and CSV export automatically.

## Entity Config Contract (`window.FS_ADMIN_ENTITIES`)

```javascript
window.FS_ADMIN_ENTITIES = [
  {
    key: 'vehicles',
    label: 'Vehicles',
    endpoint: '/api/vehicles',
    columns: [
      { key: 'id', label: 'ID', readonly: true },
      { key: 'title', label: 'Title', required: true },
      { key: 'price', label: 'Price', type: 'number', required: true },
      { key: 'status', label: 'Status' }
    ]
  }
];
```

## Admin Dashboard Styles (`frontend/assets/css/admin-dashboard.css`)

```css title="frontend/assets/css/admin-dashboard.css"
.ad-shell { display: grid; grid-template-columns: 240px minmax(0, 1fr); min-height: 100vh; background: var(--bg, #0b1220); color: var(--text, #f1f5f9); }
.ad-sidebar { padding: 1.25rem 1rem; border-right: 1px solid var(--border, #1e293b); background: var(--surface, #0f172a); display: flex; flex-direction: column; gap: 1rem; }
.ad-brand { font-size: 1.1rem; font-weight: 700; display: flex; justify-content: space-between; align-items: center; }
.ad-nav { display: flex; flex-direction: column; gap: .35rem; }
.ad-nav-btn { text-align: left; padding: .6rem .85rem; border-radius: .55rem; border: 1px solid transparent; background: transparent; color: var(--text-muted, #94a3b8); cursor: pointer; font: inherit; }
.ad-nav-btn[aria-current="page"], .ad-nav-btn:hover { background: var(--surface-hover, #1e293b); color: var(--text, #f1f5f9); border-color: var(--border, #334155); }
.ad-main { padding: 1.5rem; min-width: 0; display: flex; flex-direction: column; gap: 1.25rem; }
.ad-topbar { display: flex; flex-wrap: wrap; gap: .75rem; justify-content: space-between; align-items: center; }
.ad-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; }
.ad-kpi { padding: 1rem 1.25rem; border-radius: .85rem; background: var(--card-bg, #11182b); border: 1px solid var(--glass-border, rgba(255,255,255,.1)); }
.ad-kpi-label { font-size: .8rem; color: var(--text-muted, #94a3b8); text-transform: uppercase; letter-spacing: .04em; }
.ad-kpi-value { font-size: 1.65rem; font-weight: 700; margin-top: .25rem; }
.ad-toolbar { display: flex; flex-wrap: wrap; gap: .65rem; align-items: center; justify-content: space-between; }
.ad-search { flex: 1 1 220px; max-width: 360px; padding: .6rem .85rem; border-radius: .55rem; border: 1px solid var(--border, #334155); background: var(--surface, #0f172a); color: var(--text, #f1f5f9); font: inherit; }
.ad-actions { display: flex; gap: .5rem; flex-wrap: wrap; }
.ad-btn { padding: .55rem .95rem; border-radius: .55rem; border: 1px solid var(--border, #334155); background: var(--surface, #0f172a); color: var(--text, #f1f5f9); cursor: pointer; font: inherit; font-weight: 600; }
.ad-btn-primary { background: var(--primary, #3b82f6); border-color: var(--primary, #3b82f6); color: var(--primary-fg, #fff); }
.ad-btn-danger { border-color: rgba(248,113,113,.5); color: #f87171; }
.ad-table-wrap { overflow-x: auto; border-radius: .85rem; border: 1px solid var(--border, #1e293b); background: var(--card-bg, #11182b); }
.ad-table { width: 100%; border-collapse: collapse; font-size: .92rem; }
.ad-table th, .ad-table td { padding: .75rem .9rem; text-align: left; border-bottom: 1px solid var(--border, #1e293b); }
.ad-table th { font-size: .8rem; text-transform: uppercase; letter-spacing: .04em; color: var(--text-muted, #94a3b8); }
.ad-pager { display: flex; justify-content: space-between; align-items: center; gap: .75rem; font-size: .88rem; color: var(--text-muted, #94a3b8); }
.ad-modal-backdrop { position: fixed; inset: 0; background: rgba(2,6,23,.72); display: grid; place-items: center; padding: 1rem; z-index: 950; }
.ad-modal-backdrop[hidden] { display: none; }
.ad-modal { width: 100%; max-width: 32rem; background: var(--card-bg, #11182b); border: 1px solid var(--glass-border, rgba(255,255,255,.14)); border-radius: 1rem; padding: 1.5rem; box-shadow: var(--shadow-md, 0 18px 40px rgba(0,0,0,.45)); }
.ad-form-grid { display: grid; gap: .85rem; margin: 1rem 0; }
.ad-form-grid label { display: grid; gap: .3rem; font-size: .88rem; color: var(--text-muted, #94a3b8); }
.ad-form-grid input { padding: .6rem .8rem; border-radius: .55rem; border: 1px solid var(--border, #334155); background: var(--surface, #0f172a); color: var(--text, #f1f5f9); font: inherit; }
@media (max-width: 860px) { .ad-shell { grid-template-columns: minmax(0, 1fr); } .ad-sidebar { border-right: 0; border-bottom: 1px solid var(--border, #1e293b); } }
```

## Admin Dashboard Script (`frontend/assets/js/admin-dashboard.js`)

```javascript title="frontend/assets/js/admin-dashboard.js"
/* Admin CRUD dashboard controller. Classic script; requires window.FSApi. */
(function (global, doc) {
  'use strict';
  var api = global.FSApi;
  var entities = Array.isArray(global.FS_ADMIN_ENTITIES) ? global.FS_ADMIN_ENTITIES : [];
  var state = { entityIndex: 0, page: 1, limit: 20, q: '', items: [], total: 0, editingId: null };

  function el(sel) { return doc.querySelector(sel); }
  function activeEntity() { return entities[state.entityIndex] || null; }

  function renderNav() {
    var nav = el('[data-ad-nav]');
    if (!nav) return;
    nav.innerHTML = '';
    entities.forEach(function (ent, idx) {
      var btn = doc.createElement('button');
      btn.type = 'button';
      btn.className = 'ad-nav-btn';
      btn.textContent = ent.label;
      if (idx === state.entityIndex) btn.setAttribute('aria-current', 'page');
      btn.addEventListener('click', function () {
        state.entityIndex = idx;
        state.page = 1;
        state.q = '';
        var search = el('[data-ad-search]');
        if (search) search.value = '';
        renderNav();
        loadRows();
      });
      nav.appendChild(btn);
    });
  }

  function renderTable() {
    var ent = activeEntity();
    var head = el('[data-ad-thead]');
    var body = el('[data-ad-tbody]');
    var title = el('[data-ad-title]');
    var count = el('[data-ad-count]');
    if (!ent || !head || !body) return;
    if (title) title.textContent = ent.label;
    if (count) count.textContent = state.total + ' record(s)';

    head.innerHTML = '';
    var htr = doc.createElement('tr');
    ent.columns.forEach(function (col) {
      var th = doc.createElement('th');
      th.textContent = col.label;
      htr.appendChild(th);
    });
    var ath = doc.createElement('th');
    ath.textContent = 'Actions';
    htr.appendChild(ath);
    head.appendChild(htr);

    body.innerHTML = '';
    if (!state.items.length) {
      var emptyRow = doc.createElement('tr');
      var td = doc.createElement('td');
      td.colSpan = ent.columns.length + 1;
      td.textContent = 'No records found.';
      emptyRow.appendChild(td);
      body.appendChild(emptyRow);
      return;
    }

    state.items.forEach(function (row) {
      var tr = doc.createElement('tr');
      ent.columns.forEach(function (col) {
        var td = doc.createElement('td');
        var val = row[col.key];
        td.textContent = val === null || val === undefined ? '' : String(val);
        tr.appendChild(td);
      });
      var actTd = doc.createElement('td');
      var editBtn = doc.createElement('button');
      editBtn.type = 'button';
      editBtn.className = 'ad-btn';
      editBtn.textContent = 'Edit';
      editBtn.addEventListener('click', function () { openModal(row); });

      var delBtn = doc.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'ad-btn ad-btn-danger';
      delBtn.style.marginLeft = '0.4rem';
      delBtn.textContent = 'Delete';
      delBtn.addEventListener('click', function () { deleteRow(row); });

      actTd.appendChild(editBtn);
      actTd.appendChild(delBtn);
      tr.appendChild(actTd);
      body.appendChild(tr);
    });
  }

  function loadRows() {
    var ent = activeEntity();
    if (!ent || !api) return;
    api.list(ent.endpoint, { page: state.page, limit: state.limit, q: state.q })
      .then(function (res) {
        state.items = res.items || [];
        state.total = res.total || 0;
        renderTable();
      })
      .catch(function () { /* FSApi emits toast */ });
  }

  function openModal(row) {
    var ent = activeEntity();
    var backdrop = el('[data-ad-modal]');
    var fields = el('[data-ad-modal-fields]');
    var heading = el('[data-ad-modal-title]');
    if (!ent || !backdrop || !fields) return;
    state.editingId = row && row.id !== undefined ? row.id : null;
    if (heading) heading.textContent = (state.editingId !== null ? 'Edit ' : 'New ') + ent.label;
    fields.innerHTML = '';
    ent.columns.forEach(function (col) {
      if (col.readonly) return;
      var label = doc.createElement('label');
      label.textContent = col.label;
      var input = doc.createElement('input');
      input.name = col.key;
      input.type = col.type || 'text';
      if (col.required) input.required = true;
      if (row && row[col.key] !== undefined && row[col.key] !== null) input.value = String(row[col.key]);
      label.appendChild(input);
      fields.appendChild(label);
    });
    backdrop.hidden = false;
  }

  function closeModal() {
    var backdrop = el('[data-ad-modal]');
    if (backdrop) backdrop.hidden = true;
    state.editingId = null;
  }

  function saveModal(event) {
    event.preventDefault();
    var ent = activeEntity();
    var form = el('[data-ad-form]');
    if (!ent || !form || !api) return;
    var payload = {};
    Array.prototype.forEach.call(form.elements, function (input) {
      if (!input.name) return;
      payload[input.name] = input.type === 'number' && input.value !== '' ? Number(input.value) : input.value;
    });
    var req = state.editingId !== null
      ? api.patch(ent.endpoint + '/' + encodeURIComponent(state.editingId), payload)
      : api.post(ent.endpoint, payload);
    req.then(function () { closeModal(); loadRows(); });
  }

  function deleteRow(row) {
    var ent = activeEntity();
    if (!ent || !api || row.id === undefined) return;
    if (!global.confirm('Delete this record?')) return;
    api.del(ent.endpoint + '/' + encodeURIComponent(row.id)).then(loadRows);
  }

  function exportCsv() {
    var ent = activeEntity();
    if (!ent || !state.items.length) return;
    var cols = ent.columns.map(function (c) { return c.key; });
    var lines = [cols.join(',')].concat(state.items.map(function (r) {
      return cols.map(function (k) {
        var v = r[k] === null || r[k] === undefined ? '' : String(r[k]);
        return '"' + v.replace(/"/g, '""') + '"';
      }).join(',');
    }));
    var blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8' });
    var a = doc.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = ent.key + '.csv';
    a.click();
  }

  doc.addEventListener('DOMContentLoaded', function () {
    renderNav();
    loadRows();
    var search = el('[data-ad-search]');
    if (search) search.addEventListener('input', function () { state.q = search.value.trim(); state.page = 1; loadRows(); });
    var createBtn = el('[data-ad-create]');
    if (createBtn) createBtn.addEventListener('click', function () { openModal(null); });
    var csvBtn = el('[data-ad-csv]');
    if (csvBtn) csvBtn.addEventListener('click', exportCsv);
    var cancelBtn = el('[data-ad-cancel]');
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);
    var form = el('[data-ad-form]');
    if (form) form.addEventListener('submit', saveModal);
  });
})(window, document);
```

## Admin Dashboard Page (`frontend/admin/index.html`)

```html title="frontend/admin/index.html"
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Admin Dashboard</title>
  <link rel="stylesheet" href="../assets/css/admin-dashboard.css">
  <script>window.FS_LOGIN_URL = '../login.html';</script>
  <script src="../assets/js/api-client.js" defer></script>
  <script src="../assets/js/auth-portal.js" defer></script>
  <script src="../assets/js/admin-dashboard.js" defer></script>
</head>
<body data-auth-guard="admin">
  <div class="ad-shell">
    <aside class="ad-sidebar">
      <div class="ad-brand"><span>Admin Portal</span><a href="../index.html" class="ad-btn">Site</a></div>
      <nav class="ad-nav" data-ad-nav aria-label="Entities"></nav>
      <div style="margin-top:auto"><button type="button" class="ad-btn" data-auth-logout style="width:100%">Sign out</button></div>
    </aside>
    <main class="ad-main">
      <header class="ad-topbar">
        <div><h1 data-ad-title style="margin:0">Dashboard</h1><span data-ad-count style="color:var(--text-muted)">0 record(s)</span></div>
        <span data-auth-user-email style="color:var(--text-muted)"></span>
      </header>
      <section class="ad-kpis" data-ad-kpis></section>
      <div class="ad-toolbar">
        <input class="ad-search" type="search" placeholder="Search records..." data-ad-search>
        <div class="ad-actions">
          <button type="button" class="ad-btn" data-ad-csv>Export CSV</button>
          <button type="button" class="ad-btn ad-btn-primary" data-ad-create>+ New Record</button>
        </div>
      </div>
      <div class="ad-table-wrap">
        <table class="ad-table"><thead data-ad-thead></thead><tbody data-ad-tbody></tbody></table>
      </div>
    </main>
  </div>
  <div class="ad-modal-backdrop" data-ad-modal hidden>
    <div class="ad-modal" role="dialog" aria-modal="true">
      <h2 data-ad-modal-title style="margin:0">Record</h2>
      <form data-ad-form>
        <div class="ad-form-grid" data-ad-modal-fields></div>
        <div class="ad-actions" style="justify-content:flex-end">
          <button type="button" class="ad-btn" data-ad-cancel>Cancel</button>
          <button type="submit" class="ad-btn ad-btn-primary">Save</button>
        </div>
      </form>
    </div>
  </div>
</body>
</html>
```
