---
id: ui-cookie-consent
name: GDPR & UK-PECR Cookie Consent Banner & Preferences Modal
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [storage_key, consent_version, privacy_policy_url, cookie_policy_url, banner_position]
tags: [cookie-consent, gdpr, pecr, privacy, banner, dialog, modal, accessibility, responsive]
priority: 70
---

# GDPR & UK-PECR Cookie Consent Banner & Preferences Modal

A production-grade, zero-dependency cookie consent banner and granular preferences modal built with semantic HTML5, CSS3, and Vanilla ES6 JavaScript. Designed for GDPR and UK-PECR compliance, it presents **Accept All** and **Reject All** with equal visual prominence alongside **Customize**, defaults non-essential categories (`analytics` and `marketing`) to opt-in off, persists versioned consent in `localStorage`, dispatches a `cc:change` event, gates `<script type="text/plain" data-cc-category="...">` tags until consented, and wires automatically to any `[data-cc-open]` trigger (such as the footer "Cookie Settings" button).

## Cookie Consent Styles (`frontend/assets/css/cookie-consent.css`)

```css
/* ==========================================================================
   GDPR & UK-PECR Cookie Consent Banner & Preferences Modal
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

:root {
  --cc-z-banner: 960;
  --cc-ease: cubic-bezier(0.22, 1, 0.36, 1);
}

.cc-banner {
  position: fixed;
  left: 1.25rem;
  right: 1.25rem;
  bottom: 1.25rem;
  z-index: var(--cc-z-banner);
  max-width: 68rem;
  margin-inline: auto;
  padding: 1.25rem 1.5rem;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  color: var(--text);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  box-sizing: border-box;
  opacity: 0;
  transform: translateY(16px);
  transition:
    opacity 240ms ease,
    transform 260ms var(--cc-ease);
}

.cc-banner[data-cc-position="bottom-left"] {
  right: auto;
  max-width: 28rem;
  margin-inline: 0;
}

.cc-banner[data-cc-position="bottom-right"] {
  left: auto;
  max-width: 28rem;
  margin-inline: 0;
}

.cc-banner.is-visible {
  opacity: 1;
  transform: translateY(0);
}

.cc-banner[hidden] {
  display: none;
}

.cc-banner-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1.25rem;
}

.cc-banner-copy {
  flex: 1 1 22rem;
  min-width: 0;
}

.cc-banner-title {
  margin: 0 0 0.375rem;
  font-size: 1rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.cc-banner-text {
  margin: 0;
  font-size: 0.875rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.cc-link {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.cc-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.125rem;
}

.cc-banner-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.625rem;
  flex-shrink: 0;
}

.cc-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.5rem;
  padding: 0.5rem 1.0625rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color 160ms ease,
    border-color 160ms ease,
    color 160ms ease,
    transform 140ms ease;
}

.cc-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.cc-btn--equal {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.cc-btn--equal:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
}

.cc-btn--ghost {
  background-color: var(--surface);
  border-color: var(--border);
  color: var(--text);
}

.cc-btn--ghost:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

.cc-dialog {
  box-sizing: border-box;
  margin: auto;
  padding: 0;
  width: min(36rem, calc(100vw - 2rem));
  max-width: calc(100vw - 2rem);
  max-height: calc(100dvh - 2rem);
  border-radius: 1rem;
  border: 1px solid var(--glass-border);
  background-color: var(--card-bg);
  color: var(--text);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  overflow: hidden;
  overscroll-behavior: contain;
  opacity: 0;
  transform: translateY(12px) scale(0.98);
  transition:
    opacity 200ms ease,
    transform 220ms var(--cc-ease),
    overlay 220ms allow-discrete,
    display 220ms allow-discrete;
}

.cc-dialog[open] {
  display: flex;
  flex-direction: column;
  opacity: 1;
  transform: translateY(0) scale(1);
}

@starting-style {
  .cc-dialog[open] {
    opacity: 0;
    transform: translateY(12px) scale(0.98);
  }
}

.cc-dialog::backdrop {
  background-color: rgba(2, 6, 23, 0.68);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
}

.cc-modal-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.25rem 1.5rem;
  background-color: var(--surface);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.cc-modal-title {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.cc-modal-subtitle {
  margin: 0.25rem 0 0;
  font-size: 0.875rem;
  line-height: 1.45;
  color: var(--text-muted);
}

.cc-close-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  padding: 0;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: transparent;
  color: var(--text-muted);
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 160ms ease, color 160ms ease;
}

.cc-close-btn:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.cc-close-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.cc-modal-body {
  padding: 1.25rem 1.5rem;
  overflow-y: auto;
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: 0.875rem;
}

.cc-category {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 1rem 1.125rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
}

.cc-category-info {
  min-width: 0;
  flex: 1 1 auto;
}

.cc-category-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 0.25rem;
}

.cc-category-label {
  font-size: 0.9375rem;
  font-weight: 700;
  color: var(--text);
  cursor: pointer;
}

.cc-always-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.125rem 0.5rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 16%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 42%, transparent);
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
}

.cc-category-desc {
  margin: 0;
  font-size: 0.8125rem;
  line-height: 1.5;
  color: var(--text-muted);
}

.cc-switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
  margin-top: 0.125rem;
}

.cc-switch-input {
  position: absolute;
  width: 2.75rem;
  height: 1.625rem;
  margin: 0;
  opacity: 0;
  cursor: pointer;
  z-index: 2;
}

.cc-switch-input:disabled {
  cursor: not-allowed;
}

.cc-switch-track {
  position: relative;
  display: inline-block;
  width: 2.75rem;
  height: 1.625rem;
  border-radius: 9999px;
  background-color: var(--surface-hover);
  border: 1px solid var(--border);
  box-sizing: border-box;
  transition: background-color 180ms ease, border-color 180ms ease;
}

.cc-switch-track::after {
  content: "";
  position: absolute;
  top: 0.1875rem;
  left: 0.1875rem;
  width: 1.125rem;
  height: 1.125rem;
  border-radius: 9999px;
  background-color: #ffffff;
  box-shadow: var(--shadow-sm);
  transition: transform 200ms var(--cc-ease);
}

.cc-switch-input:checked + .cc-switch-track {
  background-color: var(--primary);
  border-color: var(--primary);
}

.cc-switch-input:checked + .cc-switch-track::after {
  transform: translateX(1.125rem);
}

.cc-switch-input:disabled + .cc-switch-track {
  opacity: 0.65;
}

.cc-switch-input:focus-visible + .cc-switch-track {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.cc-modal-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  background-color: var(--surface);
  border-top: 1px solid var(--border);
  flex-shrink: 0;
}

.cc-modal-footer-group {
  display: flex;
  flex-wrap: wrap;
  gap: 0.625rem;
}

html.cc-scroll-lock {
  overflow: hidden;
  scrollbar-gutter: stable;
}

.cc-sr-only {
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

@media (max-width: 768px) {
  .cc-banner {
    left: 1rem;
    right: 1rem;
    bottom: 1rem;
    padding: 1.125rem 1.25rem;
  }

  .cc-banner[data-cc-position="bottom-left"],
  .cc-banner[data-cc-position="bottom-right"] {
    left: 1rem;
    right: 1rem;
    max-width: none;
  }

  .cc-modal-header,
  .cc-modal-body,
  .cc-modal-footer {
    padding-inline: 1.25rem;
  }
}

@media (max-width: 480px) {
  .cc-banner {
    left: 0.75rem;
    right: 0.75rem;
    bottom: 0.75rem;
    padding: 1rem;
  }

  .cc-banner-actions {
    width: 100%;
    flex-direction: column;
    align-items: stretch;
  }

  .cc-modal-footer {
    flex-direction: column-reverse;
    align-items: stretch;
  }

  .cc-modal-footer-group {
    flex-direction: column;
    align-items: stretch;
  }

  .cc-btn {
    width: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .cc-banner,
  .cc-btn,
  .cc-dialog,
  .cc-close-btn,
  .cc-switch-track,
  .cc-switch-track::after {
    transition: none;
  }

  .cc-btn--equal:hover {
    transform: none;
  }
}
```

## Cookie Consent Controller & Script Gating (`frontend/assets/js/cookie-consent.js`)

```javascript
/**
 * GDPR & UK-PECR Cookie Consent Controller.
 * Persists versioned preferences in localStorage, dispatches `cc:change` events,
 * activates deferred `<script type="text/plain" data-cc-category="...">` tags
 * upon consent, and binds `[data-cc-open]` triggers for instant withdrawal/updates.
 */
(() => {
  'use strict';

  const DEFAULT_CONFIG = {
    storageKey: 'app-cookie-consent',
    version: '1.0'
  };

  let activeRoot = null;
  let lastTriggerEl = null;

  function getConfig(root) {
    return {
      storageKey:
        (root && root.dataset.ccStorageKey) || DEFAULT_CONFIG.storageKey,
      version: (root && root.dataset.ccVersion) || DEFAULT_CONFIG.version
    };
  }

  function readConsent(config) {
    try {
      const raw = window.localStorage.getItem(config.storageKey);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (
        !parsed ||
        typeof parsed !== 'object' ||
        parsed.version !== config.version
      ) {
        return null;
      }
      return {
        version: config.version,
        timestamp: parsed.timestamp || new Date().toISOString(),
        essential: true,
        analytics: Boolean(parsed.analytics),
        marketing: Boolean(parsed.marketing)
      };
    } catch {
      return null;
    }
  }

  function writeConsent(config, preferences) {
    const record = {
      version: config.version,
      timestamp: new Date().toISOString(),
      essential: true,
      analytics: Boolean(preferences.analytics),
      marketing: Boolean(preferences.marketing)
    };

    try {
      window.localStorage.setItem(config.storageKey, JSON.stringify(record));
    } catch {
      // Ignore storage restrictions in private browsing modes
    }

    return record;
  }

  function activateConsentedScripts(consent) {
    const deferredScripts = document.querySelectorAll(
      'script[type="text/plain"][data-cc-category]'
    );

    deferredScripts.forEach((placeholder) => {
      if (placeholder.dataset.ccLoaded === 'true') return;

      const category = (placeholder.dataset.ccCategory || '').toLowerCase();
      const isAllowed =
        category === 'essential' ||
        (category === 'analytics' && consent.analytics) ||
        (category === 'marketing' && consent.marketing);

      if (!isAllowed) return;

      const executable = document.createElement('script');
      Array.from(placeholder.attributes).forEach((attr) => {
        if (attr.name === 'type' || attr.name === 'data-cc-loaded') return;
        executable.setAttribute(attr.name, attr.value);
      });
      executable.type = 'text/javascript';
      if (placeholder.textContent) {
        executable.textContent = placeholder.textContent;
      }

      placeholder.dataset.ccLoaded = 'true';
      placeholder.parentNode.insertBefore(executable, placeholder.nextSibling);
    });
  }

  function dispatchConsentChange(consent, source) {
    window.dispatchEvent(
      new CustomEvent('cc:change', {
        detail: {
          ...consent,
          source
        }
      })
    );
  }

  function initCookieConsent() {
    const root = document.querySelector('[data-cc-root]');
    if (!root) return;

    activeRoot = root;
    const config = getConfig(root);

    const banner = root.querySelector('[data-cc-banner]');
    const dialog = root.querySelector('[data-cc-dialog]');
    const analyticsToggle = root.querySelector('[data-cc-toggle="analytics"]');
    const marketingToggle = root.querySelector('[data-cc-toggle="marketing"]');
    const statusRegion = root.querySelector('[data-cc-status]');

    function showBanner() {
      if (!banner) return;
      banner.hidden = false;
      window.requestAnimationFrame(() => banner.classList.add('is-visible'));
    }

    function hideBanner() {
      if (!banner) return;
      banner.classList.remove('is-visible');
      window.setTimeout(() => {
        if (!banner.classList.contains('is-visible')) {
          banner.hidden = true;
        }
      }, 240);
    }

    function syncToggles(consent) {
      if (analyticsToggle) {
        analyticsToggle.checked = Boolean(consent && consent.analytics);
      }
      if (marketingToggle) {
        marketingToggle.checked = Boolean(consent && consent.marketing);
      }
    }

    function openPreferences(triggerEl = null) {
      if (!dialog || typeof dialog.showModal !== 'function' || dialog.open) return;

      const existing = readConsent(config);
      syncToggles(existing || { analytics: false, marketing: false });

      lastTriggerEl = triggerEl || document.activeElement;
      dialog.showModal();
      document.documentElement.classList.add('cc-scroll-lock');
    }

    function closePreferences() {
      if (dialog && dialog.open) {
        dialog.close();
      }
    }

    function commitConsent(preferences, source, announcement) {
      const saved = writeConsent(config, preferences);
      syncToggles(saved);
      hideBanner();
      closePreferences();
      activateConsentedScripts(saved);
      dispatchConsentChange(saved, source);

      if (statusRegion && announcement) {
        statusRegion.textContent = announcement;
      }
    }

    if (root.dataset.ccInitialized !== 'true') {
      root.dataset.ccInitialized = 'true';

      root.querySelectorAll('[data-cc-accept-all]').forEach((btn) => {
        btn.addEventListener('click', () => {
          commitConsent(
            { analytics: true, marketing: true },
            'accept-all',
            'All cookies accepted.'
          );
        });
      });

      root.querySelectorAll('[data-cc-reject-all]').forEach((btn) => {
        btn.addEventListener('click', () => {
          commitConsent(
            { analytics: false, marketing: false },
            'reject-all',
            'Non-essential cookies rejected.'
          );
        });
      });

      root.querySelectorAll('[data-cc-save]').forEach((btn) => {
        btn.addEventListener('click', () => {
          commitConsent(
            {
              analytics: Boolean(analyticsToggle && analyticsToggle.checked),
              marketing: Boolean(marketingToggle && marketingToggle.checked)
            },
            'custom',
            'Cookie preferences saved.'
          );
        });
      });

      root.querySelectorAll('[data-cc-customize]').forEach((btn) => {
        btn.addEventListener('click', () => openPreferences(btn));
      });

      root.querySelectorAll('[data-cc-close]').forEach((btn) => {
        btn.addEventListener('click', closePreferences);
      });

      if (dialog) {
        dialog.addEventListener('click', (event) => {
          if (event.target === dialog) closePreferences();
        });

        dialog.addEventListener('close', () => {
          document.documentElement.classList.remove('cc-scroll-lock');
          if (
            lastTriggerEl instanceof HTMLElement &&
            document.contains(lastTriggerEl)
          ) {
            lastTriggerEl.focus({ preventScroll: true });
          }
        });
      }

      const storedConsent = readConsent(config);
      if (storedConsent) {
        syncToggles(storedConsent);
        activateConsentedScripts(storedConsent);
        dispatchConsentChange(storedConsent, 'stored');
      } else {
        showBanner();
      }
    }

    document.querySelectorAll('[data-cc-open]').forEach((trigger) => {
      if (trigger.dataset.ccOpenBound === 'true') return;
      trigger.dataset.ccOpenBound = 'true';
      trigger.addEventListener('click', () => openPreferences(trigger));
    });
  }

  window.CookieConsent = {
    init: initCookieConsent,
    getPreferences() {
      const config = getConfig(activeRoot);
      return readConsent(config);
    },
    hasConsent(category) {
      if (category === 'essential') return true;
      const prefs = this.getPreferences();
      return Boolean(prefs && prefs[category]);
    },
    open() {
      const dialog = activeRoot && activeRoot.querySelector('[data-cc-dialog]');
      if (dialog && typeof dialog.showModal === 'function' && !dialog.open) {
        dialog.showModal();
        document.documentElement.classList.add('cc-scroll-lock');
      }
    },
    reset() {
      const config = getConfig(activeRoot);
      try {
        window.localStorage.removeItem(config.storageKey);
      } catch {
        // Ignore storage restrictions
      }
      if (activeRoot) {
        activeRoot.dataset.ccInitialized = 'false';
        initCookieConsent();
      }
    }
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initCookieConsent);
  } else {
    initCookieConsent();
  }
})();
```

## Cookie Consent Banner & Preferences Modal Partial (`frontend/partials/cookie-consent.html`)

```html
<div
  class="cc-root"
  data-cc-root
  data-cc-storage-key="app-cookie-consent"
  data-cc-version="1.0"
>
  <section
    class="cc-banner"
    data-cc-banner
    data-cc-position="bottom-bar"
    role="region"
    aria-label="Cookie consent notice"
    hidden
  >
    <div class="cc-banner-inner">
      <div class="cc-banner-copy">
        <h2 class="cc-banner-title">We value your privacy</h2>
        <p class="cc-banner-text">
          We use essential cookies to keep this site working securely. With your consent,
          we may also use optional analytics and marketing cookies. Read our
          <a href="/privacy.html" class="cc-link">Privacy Policy</a> and
          <a href="/cookies.html" class="cc-link">Cookie Policy</a>.
        </p>
      </div>

      <div class="cc-banner-actions">
        <button type="button" class="cc-btn cc-btn--ghost" data-cc-customize>
          Customize
        </button>
        <button type="button" class="cc-btn cc-btn--equal" data-cc-reject-all>
          Reject All
        </button>
        <button type="button" class="cc-btn cc-btn--equal" data-cc-accept-all>
          Accept All
        </button>
      </div>
    </div>
  </section>

  <dialog
    class="cc-dialog"
    data-cc-dialog
    aria-labelledby="cc-modal-title"
    aria-describedby="cc-modal-subtitle"
  >
    <header class="cc-modal-header">
      <div>
        <h2 id="cc-modal-title" class="cc-modal-title">Cookie Preferences</h2>
        <p id="cc-modal-subtitle" class="cc-modal-subtitle">
          Choose which optional cookie categories you allow. You can change or withdraw your consent at any time.
        </p>
      </div>
      <button
        type="button"
        class="cc-close-btn"
        data-cc-close
        aria-label="Close cookie preferences"
      >
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <line x1="18" y1="6" x2="6" y2="18"></line>
          <line x1="6" y1="6" x2="18" y2="18"></line>
        </svg>
      </button>
    </header>

    <div class="cc-modal-body">
      <div class="cc-category">
        <div class="cc-category-info">
          <div class="cc-category-head">
            <label for="cc-cat-essential" class="cc-category-label">Essential Cookies</label>
            <span class="cc-always-badge">Always Active</span>
          </div>
          <p class="cc-category-desc">
            Required for core site security, theme preference storage, and saving your cookie consent choice.
          </p>
        </div>
        <span class="cc-switch">
          <input
            id="cc-cat-essential"
            type="checkbox"
            class="cc-switch-input"
            role="switch"
            checked
            disabled
            aria-label="Essential cookies always active"
          />
          <span class="cc-switch-track" aria-hidden="true"></span>
        </span>
      </div>

      <div class="cc-category">
        <div class="cc-category-info">
          <div class="cc-category-head">
            <label for="cc-cat-analytics" class="cc-category-label">Analytics Cookies</label>
          </div>
          <p class="cc-category-desc">
            Help us understand how visitors interact with pages so we can improve performance and content.
          </p>
        </div>
        <span class="cc-switch">
          <input
            id="cc-cat-analytics"
            type="checkbox"
            class="cc-switch-input"
            role="switch"
            data-cc-toggle="analytics"
          />
          <span class="cc-switch-track" aria-hidden="true"></span>
        </span>
      </div>

      <div class="cc-category">
        <div class="cc-category-info">
          <div class="cc-category-head">
            <label for="cc-cat-marketing" class="cc-category-label">Marketing Cookies</label>
          </div>
          <p class="cc-category-desc">
            Used to measure campaign effectiveness and display relevant announcements across external platforms.
          </p>
        </div>
        <span class="cc-switch">
          <input
            id="cc-cat-marketing"
            type="checkbox"
            class="cc-switch-input"
            role="switch"
            data-cc-toggle="marketing"
          />
          <span class="cc-switch-track" aria-hidden="true"></span>
        </span>
      </div>
    </div>

    <footer class="cc-modal-footer">
      <button type="button" class="cc-btn cc-btn--ghost" data-cc-reject-all>
        Reject All
      </button>
      <div class="cc-modal-footer-group">
        <button type="button" class="cc-btn cc-btn--ghost" data-cc-accept-all>
          Accept All
        </button>
        <button type="button" class="cc-btn cc-btn--equal" data-cc-save>
          Save Preferences
        </button>
      </div>
    </footer>
  </dialog>

  <span class="cc-sr-only" role="status" aria-live="polite" data-cc-status></span>
</div>
```

## Integration & Adaptation Checklist

* **`storage_key` & `consent_version` Slots:** Update `data-cc-storage-key` (e.g., `"myapp-cookie-consent"`) to scope storage per app, and bump `data-cc-version` (e.g., `"1.1"`) whenever you add new tracking vendors so returning visitors are cleanly re-prompted.
* **`privacy_policy_url` & `cookie_policy_url` Slots:** Point the `.cc-link` anchors in `cookie-consent.html` to your live Privacy Policy and Cookie Policy routes.
* **`banner_position` Slot:** Set `data-cc-position` on `[data-cc-banner]` to `"bottom-bar"` (centered full-width bar), `"bottom-left"`, or `"bottom-right"` (floating corner card).
* **Gating Third-Party Scripts:** Change any optional analytics or marketing `<script>` tag to `type="text/plain"` with `data-cc-category="analytics"` or `data-cc-category="marketing"` so `cookie-consent.js` only executes it after explicit consent.
* **Event Bus & Re-Open Hook:** Listen to `window.addEventListener('cc:change', (e) => ...)` to read `e.detail.analytics` and `e.detail.marketing`, and keep a `[data-cc-open]` button in your footer (already included in `ui-static-header-footer`) so users can modify or withdraw consent at any time. Call `window.CookieConsent.init()` if partials are injected asynchronously.
