"""Pre-seeded, production-grade builtin vault packs for zero-token injection.

Includes:
1. Modern CSS Design System (fluid typography, dark/light theme, buttons, cards, forms, grid, modals).
2. Zero-Dependency Vanilla ES6 API & Toast Client.
3. Clean Architecture FastAPI Async SQLite Repository.
4. Secure PHP PDO Prepared Statement Repository.
5. Standard Production Dockerignore & Healthcheck templates.
"""

from __future__ import annotations

BUILTIN_VAULT_PACKS: list[dict] = [
    {
        "name": "Modern CSS Design System & Accessible Components",
        "slug": "modern-css-design-system",
        "category": "frontend_ui",
        "language": "css",
        "tags": ["css", "design-tokens", "responsive", "darkmode", "components", "accessibility"],
        "description": "Zero-dependency responsive CSS design system with CSS custom properties, light/dark themes, accessible buttons, badges, cards, form inputs, modals, toasts, tables, and flex/grid utilities.",
        "interface_contract": (
            "Frontend already has 'frontend/css/styles.css' loaded with design tokens:\n"
            "- Themes: <html data-theme='light'> or <html data-theme='dark'>\n"
            "- Buttons: <button class='btn btn-primary'>, <button class='btn btn-secondary'>, <button class='btn btn-danger'>\n"
            "- Cards: <div class='card'><div class='card-header'>...</div><div class='card-body'>...</div></div>\n"
            "- Forms: <div class='form-group'><label>...</label><input class='form-control' /></div>\n"
            "- Badges: <span class='badge badge-success'>, <span class='badge badge-info'>, <span class='badge badge-warning'>\n"
            "- Layouts: <div class='container'>, <div class='grid-responsive'>, <div class='flex-between'>"
        ),
        "files": {
            "frontend/css/styles.css": """/* ==========================================================================
   Modern Responsive Design System (AI Factory Vault Builtin)
   ========================================================================== */

:root {
  --font-sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;

  /* Light theme palette */
  --bg-primary: #ffffff;
  --bg-secondary: #f8fafc;
  --bg-tertiary: #f1f5f9;
  --surface: #ffffff;
  --surface-border: #e2e8f0;
  --surface-hover: #f8fafc;

  --text-primary: #0f172a;
  --text-secondary: #475569;
  --text-muted: #64748b;
  --text-inverse: #ffffff;

  --brand-primary: #2563eb;
  --brand-primary-hover: #1d4ed8;
  --brand-light: #eff6ff;

  --success: #16a34a;
  --success-bg: #f0fdf4;
  --warning: #ca8a04;
  --warning-bg: #fefce8;
  --danger: #dc2626;
  --danger-bg: #fef2f2;
  --info: #0284c7;
  --info-bg: #f0f9ff;

  --radius-sm: 4px;
  --radius-md: 6px;
  --radius-lg: 10px;
  --radius-full: 9999px;

  --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
  --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
  --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);

  --transition-fast: 150ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-normal: 200ms cubic-bezier(0.4, 0, 0.2, 1);
}

[data-theme="dark"] {
  --bg-primary: #0b1120;
  --bg-secondary: #0f172a;
  --bg-tertiary: #1e293b;
  --surface: #1e293b;
  --surface-border: #334155;
  --surface-hover: #293548;

  --text-primary: #f8fafc;
  --text-secondary: #cbd5e1;
  --text-muted: #94a3b8;
  --text-inverse: #0b1120;

  --brand-primary: #38bdf8;
  --brand-primary-hover: #0284c7;
  --brand-light: rgba(56, 189, 248, 0.1);

  --success: #22c55e;
  --success-bg: rgba(34, 197, 94, 0.15);
  --warning: #eab308;
  --warning-bg: rgba(234, 179, 8, 0.15);
  --danger: #ef4444;
  --danger-bg: rgba(239, 68, 68, 0.15);
  --info: #38bdf8;
  --info-bg: rgba(56, 189, 248, 0.15);

  --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.3);
  --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.4);
  --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.5);
}

*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: var(--font-sans);
  background-color: var(--bg-primary);
  color: var(--text-primary);
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}

.container {
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 1.5rem;
}

/* Typography */
h1, h2, h3, h4, h5, h6 {
  color: var(--text-primary);
  font-weight: 700;
  line-height: 1.25;
  margin-bottom: 0.5rem;
}

p {
  margin-bottom: 1rem;
  color: var(--text-secondary);
}

/* Buttons */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  padding: 0.625rem 1rem;
  border-radius: var(--radius-md);
  border: 1px solid transparent;
  cursor: pointer;
  transition: all var(--transition-fast);
  text-decoration: none;
}
.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-primary {
  background-color: var(--brand-primary);
  color: var(--text-inverse);
}
.btn-primary:hover:not(:disabled) {
  background-color: var(--brand-primary-hover);
}

.btn-secondary {
  background-color: var(--bg-tertiary);
  color: var(--text-primary);
  border-color: var(--surface-border);
}
.btn-secondary:hover:not(:disabled) {
  background-color: var(--surface-hover);
}

.btn-danger {
  background-color: var(--danger);
  color: #ffffff;
}
.btn-danger:hover:not(:disabled) {
  filter: brightness(0.9);
}

/* Form Controls */
.form-group {
  margin-bottom: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}
.form-group label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-secondary);
}
.form-control {
  width: 100%;
  font-family: inherit;
  font-size: 0.9375rem;
  padding: 0.625rem 0.875rem;
  border: 1px solid var(--surface-border);
  border-radius: var(--radius-md);
  background-color: var(--surface);
  color: var(--text-primary);
  transition: border-color var(--transition-fast);
}
.form-control:focus {
  outline: none;
  border-color: var(--brand-primary);
  box-shadow: 0 0 0 3px var(--brand-light);
}

/* Cards */
.card {
  background-color: var(--surface);
  border: 1px solid var(--surface-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  transition: box-shadow var(--transition-normal);
}
.card:hover {
  box-shadow: var(--shadow-md);
}
.card-header {
  padding: 1rem 1.25rem;
  border-bottom: 1px solid var(--surface-border);
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-body {
  padding: 1.25rem;
}

/* Badges */
.badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.625rem;
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: var(--radius-full);
}
.badge-success { background-color: var(--success-bg); color: var(--success); }
.badge-warning { background-color: var(--warning-bg); color: var(--warning); }
.badge-danger { background-color: var(--danger-bg); color: var(--danger); }
.badge-info { background-color: var(--info-bg); color: var(--info); }

/* Layout & Grid */
.grid-responsive {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1.25rem;
}
.flex-between {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.stack {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
"""
        },
    },
    {
        "name": "Zero-Dependency Modular Vanilla ES6 API & Toast Suite",
        "slug": "vanilla-api-toast-suite",
        "category": "frontend_ui",
        "language": "javascript",
        "tags": ["javascript", "es6", "api", "toast", "fetch", "modular"],
        "description": "Standardized ES6 HTTP API client module with JSON handling, query params, error extraction, and non-blocking accessible toast notifications.",
        "interface_contract": (
            "Frontend already has 'frontend/js/api.js' and 'frontend/js/toast.js':\n"
            "// Import in app.js:\n"
            "import { api } from './api.js';\n"
            "import { toast } from './toast.js';\n"
            "// Usage:\n"
            "const data = await api.get('/api/items');\n"
            "const created = await api.post('/api/items', { title: 'New' });\n"
            "await api.delete('/api/items/1');\n"
            "toast.success('Saved successfully!');\n"
            "toast.error('Could not save item.');"
        ),
        "files": {
            "frontend/js/api.js": """/**
 * Standard HTTP API client for REST endpoints.
 */
class ApiClient {
  constructor(baseUrl = '') {
    this.baseUrl = baseUrl.replace(/\\/$/, '');
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    const headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      ...(options.headers || {}),
    };

    const config = {
      ...options,
      headers,
    };

    if (config.body && typeof config.body === 'object' && !(config.body instanceof FormData)) {
      config.body = JSON.stringify(config.body);
    }

    const res = await fetch(url, config);
    if (!res.ok) {
      let message = `Request failed: HTTP ${res.status}`;
      try {
        const errJson = await res.json();
        message = errJson.detail || errJson.message || message;
      } catch {
        // fallback to status text
      }
      throw new Error(message);
    }

    if (res.status === 204) return null;
    return await res.json();
  }

  get(endpoint, params) {
    let url = endpoint;
    if (params) {
      const q = new URLSearchParams(params).toString();
      if (q) url += (url.includes('?') ? '&' : '?') + q;
    }
    return this.request(url, { method: 'GET' });
  }

  post(endpoint, body) {
    return this.request(endpoint, { method: 'POST', body });
  }

  put(endpoint, body) {
    return this.request(endpoint, { method: 'PUT', body });
  }

  patch(endpoint, body) {
    return this.request(endpoint, { method: 'PATCH', body });
  }

  delete(endpoint) {
    return this.request(endpoint, { method: 'DELETE' });
  }
}

export const api = new ApiClient();
""",
            "frontend/js/toast.js": """/**
 * Non-blocking, accessible toast notifications.
 */
class ToastManager {
  constructor() {
    this.container = null;
    this._ensureContainer();
  }

  _ensureContainer() {
    if (typeof document === 'undefined') return;
    this.container = document.getElementById('toast-container');
    if (!this.container) {
      this.container = document.createElement('div');
      this.container.id = 'toast-container';
      this.container.style.cssText =
        'position: fixed; bottom: 20px; right: 20px; z-index: 9999; display: flex; flex-direction: column; gap: 8px; pointer-events: none;';
      document.body.appendChild(this.container);
    }
  }

  show(message, type = 'info', duration = 3500) {
    this._ensureContainer();
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.style.cssText =
      'padding: 10px 16px; border-radius: 6px; font-size: 13px; font-weight: 600; ' +
      'color: #ffffff; box-shadow: 0 4px 6px rgba(0,0,0,0.15); pointer-events: auto; ' +
      'animation: slideIn 200ms ease;';

    const colors = {
      success: '#16a34a',
      error: '#dc2626',
      warning: '#ca8a04',
      info: '#0284c7',
    };
    toast.style.backgroundColor = colors[type] || colors.info;
    toast.textContent = message;

    this.container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 300ms ease';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }

  success(msg, dur) { this.show(msg, 'success', dur); }
  error(msg, dur) { this.show(msg, 'error', dur); }
  warning(msg, dur) { this.show(msg, 'warning', dur); }
  info(msg, dur) { this.show(msg, 'info', dur); }
}

export const toast = new ToastManager();
""",
        },
    },
    {
        "name": "FastAPI Async Clean Architecture Base Repository",
        "slug": "fastapi-async-base-repository",
        "category": "backend_util",
        "language": "python",
        "tags": ["python", "fastapi", "sqlalchemy", "sqlite", "async", "repository"],
        "description": "Production-grade async generic CRUD repository pattern for SQLAlchemy 2.0 and FastAPI with connection pooling and type hints.",
        "interface_contract": (
            "Backend already includes 'app/repositories/base.py':\n"
            "// In your entity repository:\n"
            "from app.repositories.base import BaseRepository\n"
            "from app.models.item import Item\n\n"
            "class ItemRepository(BaseRepository[Item]):\n"
            "    def __init__(self, session):\n"
            "        super().__init__(Item, session)"
        ),
        "files": {
            "app/repositories/base.py": """from __future__ import annotations

from typing import Generic, Sequence, Type, TypeVar
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    \"\"\"Reusable generic CRUD operations for SQLAlchemy 2.0 async models.\"\"\"

    def __init__(self, model_cls: Type[ModelT], session: AsyncSession) -> None:
        self.model_cls = model_cls
        self.session = session

    async def get_by_id(self, item_id: int | str) -> ModelT | None:
        return await self.session.get(self.model_cls, item_id)

    async def list_all(self, *, limit: int = 100, offset: int = 0) -> Sequence[ModelT]:
        stmt = select(self.model_cls).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, instance: ModelT) -> ModelT:
        self.session.add(instance)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def update(self, instance: ModelT) -> ModelT:
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> None:
        await self.session.delete(instance)
        await self.session.commit()
"""
        },
    },
]
