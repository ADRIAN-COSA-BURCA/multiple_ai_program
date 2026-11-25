---
id: ui-modal-drawer
name: Accessible Modal & Slide-Over Drawer
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [dialog_variant, dialog_size, close_on_backdrop, trigger_selector]
tags: [modal, drawer, dialog, slide-over, overlay, accessibility, focus-trap]
priority: 82
---

# Accessible Modal & Slide-Over Drawer

A production-grade, zero-dependency Modal and Slide-Over Drawer system built on the native HTML5 `<dialog>` element. Using `.showModal()`, the browser natively handles top-layer stacking, background `inert` state, and `Escape` key dismissal, while the controller adds smooth CSS open/close transitions, backdrop click dismissal, focus restoration, and responsive mobile behavior.

## Modal & Drawer Styles (`frontend/assets/css/modal-drawer.css`)

```css
/* ==========================================================================
   Accessible Modal & Slide-Over Drawer Styles
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.md-dialog {
  box-sizing: border-box;
  margin: auto;
  padding: 0;
  border: 1px solid var(--glass-border);
  border-radius: 1rem;
  background-color: var(--card-bg);
  color: var(--text);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  max-width: calc(100vw - 2rem);
  max-height: calc(100dvh - 2rem);
  width: 100%;
  overflow: hidden;
  overscroll-behavior: contain;
  opacity: 0;
  transform: translateY(12px) scale(0.98);
  transition:
    opacity 220ms cubic-bezier(0.22, 1, 0.36, 1),
    transform 240ms cubic-bezier(0.22, 1, 0.36, 1),
    overlay 240ms allow-discrete,
    display 240ms allow-discrete;
}

.md-dialog[open] {
  display: flex;
  flex-direction: column;
  opacity: 1;
  transform: translateY(0) scale(1);
}

@starting-style {
  .md-dialog[open] {
    opacity: 0;
    transform: translateY(12px) scale(0.98);
  }
}

.md-dialog::backdrop {
  background-color: rgba(2, 6, 23, 0.65);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  opacity: 0;
  transition:
    opacity 220ms ease,
    overlay 220ms allow-discrete,
    display 220ms allow-discrete;
}

.md-dialog[open]::backdrop {
  opacity: 1;
}

@starting-style {
  .md-dialog[open]::backdrop {
    opacity: 0;
  }
}

/* Size Variants (Modal) */
.md-dialog[data-md-size="sm"] {
  width: min(26rem, calc(100vw - 2rem));
}

.md-dialog[data-md-size="md"],
.md-dialog:not([data-md-size]) {
  width: min(36rem, calc(100vw - 2rem));
}

.md-dialog[data-md-size="lg"] {
  width: min(52rem, calc(100vw - 2rem));
}

/* Slide-Over Drawer Variants (Right / Left) */
.md-dialog[data-md-variant="drawer-right"],
.md-dialog[data-md-variant="drawer-left"] {
  height: 100dvh;
  max-height: 100dvh;
  max-width: 100vw;
  margin-block: 0;
  border-radius: 0;
  border-top: none;
  border-bottom: none;
}

.md-dialog[data-md-variant="drawer-right"] {
  margin-inline: auto 0;
  border-right: none;
  transform: translateX(100%);
}

.md-dialog[data-md-variant="drawer-left"] {
  margin-inline: 0 auto;
  border-left: none;
  transform: translateX(-100%);
}

.md-dialog[data-md-variant="drawer-right"][open],
.md-dialog[data-md-variant="drawer-left"][open] {
  transform: translateX(0);
}

@starting-style {
  .md-dialog[data-md-variant="drawer-right"][open] {
    opacity: 0;
    transform: translateX(100%);
  }

  .md-dialog[data-md-variant="drawer-left"][open] {
    opacity: 0;
    transform: translateX(-100%);
  }
}

/* Drawer Width Sizes */
.md-dialog[data-md-variant^="drawer-"][data-md-size="sm"] {
  width: min(22rem, 92vw);
}

.md-dialog[data-md-variant^="drawer-"][data-md-size="md"],
.md-dialog[data-md-variant^="drawer-"]:not([data-md-size]) {
  width: min(28rem, 92vw);
}

.md-dialog[data-md-variant^="drawer-"][data-md-size="lg"] {
  width: min(38rem, 94vw);
}

/* Internal Layout */
.md-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid var(--border);
  background-color: var(--surface);
  flex-shrink: 0;
}

.md-header-text {
  min-width: 0;
}

.md-title {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.md-subtitle {
  margin: 0.25rem 0 0;
  font-size: 0.875rem;
  line-height: 1.45;
  color: var(--text-muted);
}

.md-close-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  padding: 0;
  flex-shrink: 0;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: transparent;
  color: var(--text-muted);
  cursor: pointer;
  transition: background-color 160ms ease, color 160ms ease, border-color 160ms ease;
}

.md-close-btn:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.md-close-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.md-body {
  padding: 1.5rem;
  overflow-y: auto;
  flex: 1 1 auto;
  color: var(--text-muted);
  font-size: 0.9375rem;
  line-height: 1.6;
}

.md-body > :first-child {
  margin-top: 0;
}

.md-body > :last-child {
  margin-bottom: 0;
}

.md-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid var(--border);
  background-color: var(--surface);
  flex-shrink: 0;
}

/* Action Buttons */
.md-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.5rem;
  padding: 0.5rem 1.125rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.md-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.md-btn--secondary {
  background-color: transparent;
  color: var(--text);
}

.md-btn--secondary:hover {
  background-color: var(--surface-hover);
}

.md-btn--primary {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.md-btn--primary:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

/* Body Scroll Lock */
html.md-scroll-lock {
  overflow: hidden;
  scrollbar-gutter: stable;
}

/* Tablet Breakpoint (<= 768px) */
@media (max-width: 768px) {
  .md-header,
  .md-body,
  .md-footer {
    padding-inline: 1.25rem;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .md-dialog[data-md-variant="modal"],
  .md-dialog:not([data-md-variant]) {
    width: calc(100vw - 1.5rem);
    max-height: calc(100dvh - 1.5rem);
    border-radius: 0.875rem;
  }

  .md-dialog[data-md-variant^="drawer-"] {
    width: 100vw;
    border-inline: none;
  }

  .md-footer {
    flex-direction: column-reverse;
    align-items: stretch;
  }

  .md-btn {
    width: 100%;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .md-dialog,
  .md-dialog::backdrop,
  .md-close-btn,
  .md-btn {
    transition: none;
  }
}
```

## Accessible Modal & Drawer Controller (`frontend/assets/js/modal-drawer.js`)

```javascript
/**
 * Accessible Modal & Slide-Over Drawer Controller.
 * Built on native HTML5 <dialog> with focus restoration, backdrop dismissal,
 * scroll locking, and custom lifecycle events.
 */
(() => {
  'use strict';

  const activeTriggers = new WeakMap();

  function updateScrollLock() {
    const anyOpen = document.querySelector('dialog.md-dialog[open]') !== null;
    document.documentElement.classList.toggle('md-scroll-lock', anyOpen);
  }

  function openDialog(dialog, triggerEl = null) {
    if (!dialog || typeof dialog.showModal !== 'function' || dialog.open) return;

    const returnTarget = triggerEl || document.activeElement;
    if (returnTarget instanceof HTMLElement) {
      activeTriggers.set(dialog, returnTarget);
      if (triggerEl) {
        triggerEl.setAttribute('aria-expanded', 'true');
      }
    }

    dialog.showModal();
    updateScrollLock();

    const autofocusEl = dialog.querySelector('[autofocus], [data-md-autofocus]');
    if (autofocusEl instanceof HTMLElement) {
      autofocusEl.focus({ preventScroll: true });
    }

    dialog.dispatchEvent(new CustomEvent('md:open', { bubbles: true }));
  }

  function closeDialog(dialog, returnValue = '') {
    if (!dialog || !dialog.open) return;
    dialog.close(returnValue);
  }

  function handleDialogClose(dialog) {
    updateScrollLock();

    const triggerEl = activeTriggers.get(dialog);
    if (triggerEl instanceof HTMLElement) {
      if (triggerEl.hasAttribute('aria-expanded')) {
        triggerEl.setAttribute('aria-expanded', 'false');
      }
      if (document.contains(triggerEl)) {
        triggerEl.focus({ preventScroll: true });
      }
      activeTriggers.delete(dialog);
    }

    dialog.dispatchEvent(
      new CustomEvent('md:close', {
        bubbles: true,
        detail: { returnValue: dialog.returnValue }
      })
    );
  }

  function bindDialog(dialog) {
    if (dialog.dataset.mdInitialized === 'true') return;
    dialog.dataset.mdInitialized = 'true';

    dialog.addEventListener('close', () => handleDialogClose(dialog));

    dialog.addEventListener('click', (event) => {
      if (dialog.dataset.mdBackdropClose === 'false') return;
      if (event.target === dialog) {
        closeDialog(dialog, 'backdrop');
      }
    });

    dialog.querySelectorAll('[data-md-close]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const val = btn.getAttribute('data-md-close') || 'dismiss';
        closeDialog(dialog, val);
      });
    });
  }

  function bindTriggers() {
    document.querySelectorAll('[data-md-open]').forEach((trigger) => {
      if (trigger.dataset.mdTriggerBound === 'true') return;
      trigger.dataset.mdTriggerBound = 'true';

      const targetId = trigger.getAttribute('data-md-open');
      if (!targetId) return;

      trigger.setAttribute('aria-controls', targetId);
      trigger.setAttribute('aria-expanded', 'false');

      trigger.addEventListener('click', () => {
        const dialog = document.getElementById(targetId);
        if (dialog instanceof HTMLDialogElement) {
          openDialog(dialog, trigger);
        }
      });
    });
  }

  function initModalDrawer() {
    document.querySelectorAll('dialog.md-dialog').forEach(bindDialog);
    bindTriggers();
  }

  window.ModalDrawer = {
    init: initModalDrawer,
    open(id, triggerEl = null) {
      const dialog = document.getElementById(id);
      if (dialog instanceof HTMLDialogElement) {
        bindDialog(dialog);
        openDialog(dialog, triggerEl);
      }
    },
    close(id, returnValue = '') {
      const dialog = document.getElementById(id);
      if (dialog instanceof HTMLDialogElement) {
        closeDialog(dialog, returnValue);
      }
    }
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initModalDrawer);
  } else {
    initModalDrawer();
  }
})();
```

## Modal & Drawer Markup Partial (`frontend/partials/modal-drawer.html`)

```html
<!-- Trigger Example (Modal & Slide-Over Drawer) -->
<button type="button" class="md-btn md-btn--primary" data-md-open="app-modal-default">
  Open Modal
</button>

<button type="button" class="md-btn md-btn--secondary" data-md-open="app-drawer-default">
  Open Slide-Over Drawer
</button>

<!-- Centered Modal Variant -->
<dialog
  id="app-modal-default"
  class="md-dialog"
  data-md-variant="modal"
  data-md-size="md"
  data-md-backdrop-close="true"
  aria-labelledby="app-modal-title"
  aria-describedby="app-modal-desc"
>
  <header class="md-header">
    <div class="md-header-text">
      <h2 id="app-modal-title" class="md-title">Confirm Action</h2>
      <p id="app-modal-desc" class="md-subtitle">
        Review the details below before proceeding with this change.
      </p>
    </div>
    <button
      type="button"
      class="md-close-btn"
      data-md-close="close-btn"
      aria-label="Close modal"
    >
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <line x1="18" y1="6" x2="6" y2="18"></line>
        <line x1="6" y1="6" x2="18" y2="18"></line>
      </svg>
    </button>
  </header>

  <div class="md-body">
    <p>
      This modal uses the native HTML5 dialog top-layer, inherits your Master CSS
      dark and light theme tokens, and restores keyboard focus automatically when closed.
    </p>
  </div>

  <footer class="md-footer">
    <button type="button" class="md-btn md-btn--secondary" data-md-close="cancel">
      Cancel
    </button>
    <button type="button" class="md-btn md-btn--primary" data-md-close="confirm" data-md-autofocus>
      Confirm
    </button>
  </footer>
</dialog>

<!-- Slide-Over Drawer Variant -->
<dialog
  id="app-drawer-default"
  class="md-dialog"
  data-md-variant="drawer-right"
  data-md-size="md"
  data-md-backdrop-close="true"
  aria-labelledby="app-drawer-title"
  aria-describedby="app-drawer-desc"
>
  <header class="md-header">
    <div class="md-header-text">
      <h2 id="app-drawer-title" class="md-title">Details &amp; Settings</h2>
      <p id="app-drawer-desc" class="md-subtitle">
        Configure item properties without leaving the current page.
      </p>
    </div>
    <button
      type="button"
      class="md-close-btn"
      data-md-close="close-btn"
      aria-label="Close drawer"
    >
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <line x1="18" y1="6" x2="6" y2="18"></line>
        <line x1="6" y1="6" x2="18" y2="18"></line>
      </svg>
    </button>
  </header>

  <div class="md-body">
    <p>
      Slide-over drawers are ideal for filter panels, detail inspectors, shopping carts,
      and contextual forms. On screens under 480px, the drawer expands cleanly to full width.
    </p>
  </div>

  <footer class="md-footer">
    <button type="button" class="md-btn md-btn--secondary" data-md-close="cancel">
      Close
    </button>
    <button type="button" class="md-btn md-btn--primary" data-md-close="save">
      Save Changes
    </button>
  </footer>
</dialog>
```

## Integration & Adaptation Checklist

* **`dialog_variant` Slot:** Set `data-md-variant` on any `<dialog class="md-dialog">` to `"modal"`, `"drawer-right"`, or `"drawer-left"` to switch layout and entrance animation without changing JavaScript.
* **`dialog_size` Slot:** Set `data-md-size` to `"sm"`, `"md"`, or `"lg"` to control max-width for both centered modals and slide-over drawers.
* **`close_on_backdrop` Slot:** Set `data-md-backdrop-close="false"` on critical confirmation dialogs where users must explicitly click an action button or press `Escape`.
* **`trigger_selector` Slot:** Add `data-md-open="your-dialog-id"` to any `<button>` to wire it automatically, or call `window.ModalDrawer.open('your-dialog-id')` programmatically.
* **Lifecycle Hooks:** Listen for `md:open` and `md:close` events on the `<dialog>` element (reading `event.detail.returnValue` on close) to trigger form resets or API calls.
* **Dynamic Injection Hook:** If dialogs or trigger buttons are injected into the DOM asynchronously, call `window.ModalDrawer.init()` immediately after insertion.
