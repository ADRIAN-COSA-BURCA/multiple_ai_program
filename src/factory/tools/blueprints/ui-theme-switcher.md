---
id: ui-theme-switcher
name: Dark / Light Theme Switcher (Zero-FOWT)
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [default_theme, storage_key, light_bg_color, brand_primary_color]
tags: [theme, dark-mode, light-mode, switcher, toggle, accessibility, zero-fowt]
priority: 85
---

# Dark / Light Theme Switcher (Zero-FOWT)

A production-grade, zero-dependency 3-state (`dark` / `light` / `system`) theme switcher engineered for static and full-stack web applications. It prevents flash-of-wrong-theme (FOWT) via a synchronous pre-paint head script, synchronizes with `localStorage` and OS `prefers-color-scheme` changes in real time, and overrides your Master CSS `:root` tokens cleanly under `[data-theme="light"]` with WCAG 2.1 AA contrast ratios.

## Theme Token Overrides & Switcher Styles (`frontend/assets/css/theme-switcher.css`)

```css
/* ==========================================================================
   Theme Switcher & Master Light-Mode Token Overrides
   Aligns 100% with Master Dark CSS :root tokens.
   All light-mode text/accent pairs meet or exceed WCAG 2.1 AA (>= 4.5:1).
   ========================================================================== */

:root {
  color-scheme: dark;
}

[data-theme="dark"] {
  color-scheme: dark;
}

[data-theme="light"] {
  color-scheme: light;
  --bg: #f8fafc;
  --card-bg: rgba(255, 255, 255, 0.84);
  --surface: #ffffff;
  --surface-hover: #f1f5f9;
  --glass-border: rgba(15, 23, 42, 0.12);
  --border: rgba(15, 23, 42, 0.14);
  --border-focus: #6d28d9;
  --primary: #6d28d9;
  --primary-hover: #5b21b6;
  --accent: #0e7490;
  --text: #0f172a;
  --text-muted: #334155;
  --text-subtle: #475569;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06), 0 1px 3px rgba(15, 23, 42, 0.1);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08), 0 2px 4px rgba(15, 23, 42, 0.06);
  --shadow-lg: 0 12px 28px rgba(15, 23, 42, 0.12), 0 4px 10px rgba(15, 23, 42, 0.06);
}

/* Prevent transition flash during initial pre-paint hydration */
html.theme-preload,
html.theme-preload *,
html.theme-preload *::before,
html.theme-preload *::after {
  transition: none !important;
}

/* Segmented Theme Switcher Container */
.ts-switcher {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.25rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  max-width: 100%;
  box-sizing: border-box;
}

.ts-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  min-height: 2.25rem;
  padding: 0.375rem 0.75rem;
  border: 1px solid transparent;
  border-radius: 9999px;
  background-color: transparent;
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 500;
  line-height: 1;
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color 180ms ease,
    color 180ms ease,
    border-color 180ms ease,
    box-shadow 180ms ease,
    transform 120ms ease;
}

.ts-btn:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.ts-btn:active {
  transform: scale(0.97);
}

.ts-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.ts-btn[aria-pressed="true"] {
  background-color: var(--primary);
  color: #ffffff;
  border-color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.ts-btn[aria-pressed="true"]:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  color: #ffffff;
}

.ts-icon {
  width: 1rem;
  height: 1rem;
  flex-shrink: 0;
  display: block;
}

.ts-label {
  display: inline-block;
}

.ts-sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

/* Tablet Breakpoint (<= 768px) */
@media (max-width: 768px) {
  .ts-btn {
    padding: 0.375rem 0.625rem;
    font-size: 0.8125rem;
  }
}

/* Mobile Breakpoint (<= 480px): Icon-only compact pill to prevent horizontal overflow */
@media (max-width: 480px) {
  .ts-switcher {
    gap: 0.125rem;
    padding: 0.1875rem;
  }

  .ts-btn {
    min-width: 2.25rem;
    min-height: 2.25rem;
    padding: 0.375rem;
  }

  .ts-label {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .ts-btn {
    transition: none;
  }

  .ts-btn:active {
    transform: none;
  }
}
```

## Zero-FOWT Pre-Paint Inline Script (`frontend/assets/js/theme-init.js`)

```javascript
/**
 * Zero-FOWT Pre-Paint Theme Initializer.
 * Inline or load synchronously in <head> BEFORE stylesheets to prevent flash-of-wrong-theme.
 */
(function () {
  'use strict';

  var STORAGE_KEY = 'app-theme-preference';
  var DEFAULT_THEME = 'system'; // 'dark' | 'light' | 'system'
  var VALID_MODES = { dark: true, light: true, system: true };

  var docEl = document.documentElement;
  docEl.classList.add('theme-preload');

  var savedMode = DEFAULT_THEME;
  try {
    var stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored && VALID_MODES[stored]) {
      savedMode = stored;
    }
  } catch (e) {
    savedMode = DEFAULT_THEME;
  }

  var prefersLight =
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-color-scheme: light)').matches;

  var resolvedTheme =
    savedMode === 'system' ? (prefersLight ? 'light' : 'dark') : savedMode;

  docEl.setAttribute('data-theme', resolvedTheme);
  docEl.setAttribute('data-theme-mode', savedMode);
  docEl.style.colorScheme = resolvedTheme;
})();
```

## Theme Controller Module (`frontend/assets/js/theme-switcher.js`)

```javascript
/**
 * Accessible 3-State Theme Switcher Controller (Dark / Light / System).
 * Syncs across UI instances, browser tabs, localStorage, and OS color-scheme changes.
 */
(() => {
  'use strict';

  const CONFIG = {
    storageKey: 'app-theme-preference',
    defaultTheme: 'system', // 'dark' | 'light' | 'system'
    validModes: ['light', 'dark', 'system']
  };

  const docEl = document.documentElement;
  const mediaQuery =
    typeof window.matchMedia === 'function'
      ? window.matchMedia('(prefers-color-scheme: light)')
      : null;

  function getStoredMode() {
    try {
      const value = window.localStorage.getItem(CONFIG.storageKey);
      if (value && CONFIG.validModes.includes(value)) {
        return value;
      }
    } catch {
      // Fallback cleanly if storage is blocked (e.g., private browsing)
    }
    return CONFIG.defaultTheme;
  }

  function saveMode(mode) {
    try {
      window.localStorage.setItem(CONFIG.storageKey, mode);
    } catch {
      // Ignore storage quota or security errors
    }
  }

  function resolveTheme(mode) {
    if (mode === 'system') {
      return mediaQuery && mediaQuery.matches ? 'light' : 'dark';
    }
    return mode === 'light' ? 'light' : 'dark';
  }

  function updateControls(mode, resolved) {
    const switchers = document.querySelectorAll('[data-theme-switcher]');
    switchers.forEach((switcher) => {
      const buttons = switcher.querySelectorAll('[data-theme-value]');
      buttons.forEach((btn) => {
        const isActive = btn.getAttribute('data-theme-value') === mode;
        btn.setAttribute('aria-pressed', String(isActive));
        btn.setAttribute('tabindex', isActive ? '0' : '-1');
      });

      const liveRegion = switcher.querySelector('[data-theme-status]');
      if (liveRegion) {
        liveRegion.textContent =
          mode === 'system'
            ? `Theme set to System (${resolved} mode active)`
            : `Theme set to ${resolved} mode`;
      }
    });
  }

  function applyTheme(mode, { persist = true, announce = true } = {}) {
    const safeMode = CONFIG.validModes.includes(mode) ? mode : CONFIG.defaultTheme;
    const resolved = resolveTheme(safeMode);

    docEl.setAttribute('data-theme', resolved);
    docEl.setAttribute('data-theme-mode', safeMode);
    docEl.style.colorScheme = resolved;

    if (persist) {
      saveMode(safeMode);
    }

    if (announce) {
      updateControls(safeMode, resolved);
    }

    window.dispatchEvent(
      new CustomEvent('themechange', {
        detail: { mode: safeMode, resolved }
      })
    );
  }

  function bindSwitcher(switcher) {
    if (switcher.dataset.tsInitialized === 'true') return;
    switcher.dataset.tsInitialized = 'true';

    const buttons = Array.from(switcher.querySelectorAll('[data-theme-value]'));
    if (!buttons.length) return;

    buttons.forEach((btn, index) => {
      btn.addEventListener('click', () => {
        const nextMode = btn.getAttribute('data-theme-value');
        if (nextMode) {
          applyTheme(nextMode, { persist: true, announce: true });
        }
      });

      btn.addEventListener('keydown', (event) => {
        let targetIndex = -1;

        if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
          targetIndex = (index + 1) % buttons.length;
        } else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
          targetIndex = (index - 1 + buttons.length) % buttons.length;
        } else if (event.key === 'Home') {
          targetIndex = 0;
        } else if (event.key === 'End') {
          targetIndex = buttons.length - 1;
        }

        if (targetIndex !== -1) {
          event.preventDefault();
          const targetBtn = buttons[targetIndex];
          targetBtn.focus();
          const nextMode = targetBtn.getAttribute('data-theme-value');
          if (nextMode) {
            applyTheme(nextMode, { persist: true, announce: true });
          }
        }
      });
    });
  }

  function initThemeSwitcher() {
    const currentMode = getStoredMode();
    const resolved = resolveTheme(currentMode);

    document.querySelectorAll('[data-theme-switcher]').forEach(bindSwitcher);
    updateControls(currentMode, resolved);

    // Re-enable CSS transitions after first paint
    window.requestAnimationFrame(() => {
      docEl.classList.remove('theme-preload');
    });
  }

  // Listen for OS theme changes when in 'system' mode
  if (mediaQuery) {
    const handleOsChange = () => {
      if (getStoredMode() === 'system') {
        applyTheme('system', { persist: false, announce: true });
      }
    };
    if (typeof mediaQuery.addEventListener === 'function') {
      mediaQuery.addEventListener('change', handleOsChange);
    } else if (typeof mediaQuery.addListener === 'function') {
      mediaQuery.addListener(handleOsChange);
    }
  }

  // Sync theme across open browser tabs
  window.addEventListener('storage', (event) => {
    if (event.key === CONFIG.storageKey) {
      applyTheme(getStoredMode(), { persist: false, announce: true });
    }
  });

  window.initThemeSwitcher = initThemeSwitcher;
  window.setAppTheme = (mode) => applyTheme(mode, { persist: true, announce: true });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initThemeSwitcher);
  } else {
    initThemeSwitcher();
  }
})();
```

## Accessible Switcher Markup Partial (`frontend/partials/theme-switcher.html`)

```html
<div
  class="ts-switcher"
  role="group"
  aria-label="Color theme selector"
  data-theme-switcher
>
  <button
    type="button"
    class="ts-btn"
    data-theme-value="light"
    aria-pressed="false"
    aria-label="Switch to light theme"
    tabindex="-1"
  >
    <svg class="ts-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="4"></circle>
      <path d="M12 2v2"></path>
      <path d="M12 20v2"></path>
      <path d="m4.93 4.93 1.41 1.41"></path>
      <path d="m17.66 17.66 1.41 1.41"></path>
      <path d="M2 12h2"></path>
      <path d="M20 12h2"></path>
      <path d="m6.34 17.66-1.41 1.41"></path>
      <path d="m19.07 4.93-1.41 1.41"></path>
    </svg>
    <span class="ts-label">Light</span>
  </button>

  <button
    type="button"
    class="ts-btn"
    data-theme-value="dark"
    aria-pressed="false"
    aria-label="Switch to dark theme"
    tabindex="-1"
  >
    <svg class="ts-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"></path>
    </svg>
    <span class="ts-label">Dark</span>
  </button>

  <button
    type="button"
    class="ts-btn"
    data-theme-value="system"
    aria-pressed="true"
    aria-label="Use system theme preference"
    tabindex="0"
  >
    <svg class="ts-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <rect width="20" height="14" x="2" y="3" rx="2"></rect>
      <line x1="8" x2="16" y1="21" y2="21"></line>
      <line x1="12" x2="12" y1="17" y2="21"></line>
    </svg>
    <span class="ts-label">System</span>
  </button>

  <span class="ts-sr-only" role="status" aria-live="polite" data-theme-status></span>
</div>
```

## Integration & Adaptation Checklist

- **Head Placement (Zero-FOWT):** Load `frontend/assets/js/theme-init.js` synchronously inside `<head>` before your stylesheets, link `frontend/assets/css/theme-switcher.css` after your Master CSS, and defer `frontend/assets/js/theme-switcher.js` at the end of `<body>`.
- **`default_theme` Slot:** Change `DEFAULT_THEME` in `theme-init.js` and `CONFIG.defaultTheme` in `theme-switcher.js` to `'dark'`, `'light'`, or `'system'` (keep both files identical).
- **`storage_key` Slot:** Update `STORAGE_KEY` in `theme-init.js` and `CONFIG.storageKey` in `theme-switcher.js` to a project-scoped key (for example, `'myapp-theme-v1'`) so multiple apps on the same domain do not collide.
- **`light_bg_color` Slot:** Adjust `--bg` under `[data-theme="light"]` in `theme-switcher.css` (default `#f8fafc`) and verify `--text`, `--text-muted`, and `--text-subtle` maintain at least a 4.5:1 contrast ratio.
- **`brand_primary_color` Slot:** Update `--primary`, `--primary-hover`, and `--border-focus` under `[data-theme="light"]` in `theme-switcher.css` to a darker shade of your brand color so white text on active buttons meets WCAG 2.1 AA contrast.
- **Dynamic Injection Hook:** If your static site loads headers or navbars asynchronously via `fetch()`, call `window.initThemeSwitcher()` immediately after inserting `frontend/partials/theme-switcher.html` into the DOM.
