---
id: page-status-fallback
name: Status & Fallback Page (404, Maintenance & Coming Soon)
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [brand_name, contact_email, status_mode, target_iso_date, notify_endpoint, home_href, features_href, docs_href, contact_href]
tags: [404-page, maintenance-page, coming-soon, fallback, countdown-timer, waitlist-form, error-page, accessibility, responsive, static-page]
priority: 71
---

# Status & Fallback Page (404, Maintenance & Coming Soon)

A production-grade, zero-dependency dual-mode utility `<main>` page designed to sit cleanly between `ui-static-header-footer` landmarks. Controlled by a single `data-status-mode` attribute (`"404"`, `"maintenance"`, or `"coming-soon"`), it delivers either a branded **404 Not Found** recovery experience with quick-navigation cards and a safe `history.back()` fallback, or a **Maintenance / Coming Soon** screen with a live `tabular-nums` countdown timer, system status pill, and an inline validated email notification form.

## Status & Fallback Page Styles (`frontend/assets/css/page-status-fallback.css`)

```css
/* ==========================================================================
   Status & Fallback Page (.psf-*)
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic status colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --psf-max-width: 64rem;
  --psf-ease: cubic-bezier(0.22, 1, 0.36, 1);

  --psf-warn-text: #fde68a;
  --psf-warn-bg: rgba(245, 158, 11, 0.14);
  --psf-warn-border: rgba(245, 158, 11, 0.42);
  --psf-warn-dot: #f59e0b;

  --psf-ok-text: #6ee7b7;
  --psf-ok-bg: rgba(16, 185, 129, 0.14);
  --psf-ok-border: rgba(16, 185, 129, 0.42);

  --psf-err-text: #fca5a5;
  --psf-err-bg: rgba(239, 68, 68, 0.12);
  --psf-err-border: #f87171;
}

[data-theme="light"] {
  --psf-warn-text: #92400e;
  --psf-warn-bg: rgba(217, 119, 6, 0.1);
  --psf-warn-border: rgba(217, 119, 6, 0.36);
  --psf-warn-dot: #d97706;

  --psf-ok-text: #047857;
  --psf-ok-bg: rgba(5, 150, 105, 0.1);
  --psf-ok-border: rgba(5, 150, 105, 0.35);

  --psf-err-text: #b91c1c;
  --psf-err-bg: rgba(220, 38, 38, 0.08);
  --psf-err-border: #dc2626;
}

.psf-main {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: calc(100dvh - 10rem);
  padding-block: clamp(3.5rem, 7vw, 6.5rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.psf-container {
  width: 100%;
  max-width: var(--psf-max-width);
  margin-inline: auto;
}

/* Mode Visibility Switching */
.psf-view[hidden] {
  display: none;
}

/* Shared Glassmorphism Shell Card */
.psf-card {
  position: relative;
  padding: clamp(2rem, 5vw, 3.5rem);
  border-radius: 1.5rem;
  background:
    radial-gradient(
      ellipse 75% 55% at 50% 0%,
      color-mix(in srgb, var(--primary) 18%, transparent),
      transparent 70%
    ),
    var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  text-align: center;
}

/* Status Pill Badge */
.psf-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.375rem 0.9375rem;
  margin-bottom: 1.25rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--accent);
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.psf-badge--status {
  background-color: var(--psf-warn-bg);
  border-color: var(--psf-warn-border);
  color: var(--psf-warn-text);
  text-transform: none;
  letter-spacing: 0.01em;
}

.psf-status-dot {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 9999px;
  background-color: var(--psf-warn-dot);
  box-shadow: 0 0 10px var(--psf-warn-dot);
  flex-shrink: 0;
}

/* ==========================================================================
   Mode 1: 404 Not Found
   ========================================================================== */

.psf-code {
  margin: 0 0 0.5rem;
  font-size: clamp(4.5rem, 13vw, 8rem);
  font-weight: 900;
  line-height: 0.95;
  letter-spacing: -0.04em;
  font-variant-numeric: tabular-nums;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  user-select: none;
}

.psf-title {
  margin: 0 0 0.875rem;
  font-size: clamp(1.75rem, 3.6vw, 2.625rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.025em;
  color: var(--text);
}

.psf-subtitle {
  margin: 0 auto 2rem;
  max-width: 38rem;
  font-size: clamp(0.96875rem, 1.4vw, 1.0625rem);
  line-height: 1.65;
  color: var(--text-muted);
}

/* Primary Action Row */
.psf-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  margin-bottom: 2.5rem;
}

.psf-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.875rem;
  padding: 0.625rem 1.375rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  font-family: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color 180ms ease,
    border-color 180ms ease,
    color 180ms ease,
    transform 160ms ease,
    box-shadow 180ms ease;
}

.psf-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.psf-btn--primary {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.psf-btn--primary:hover:not(:disabled) {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.psf-btn--secondary {
  background-color: var(--surface);
  color: var(--text);
}

.psf-btn--secondary:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

.psf-btn:disabled {
  opacity: 0.72;
  cursor: not-allowed;
}

/* Quick-Navigation Recovery Cards */
.psf-recovery-heading {
  margin: 0 0 1rem;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-subtle);
}

.psf-recovery-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1rem;
  list-style: none;
  margin: 0;
  padding: 0;
  text-align: left;
}

.psf-recovery-link {
  display: flex;
  flex-direction: column;
  gap: 0.4375rem;
  height: 100%;
  padding: 1.125rem;
  border-radius: 1rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  text-decoration: none;
  box-sizing: border-box;
  transition: transform 180ms var(--psf-ease), border-color 180ms ease, background-color 180ms ease, box-shadow 180ms ease;
}

.psf-recovery-link:hover {
  transform: translateY(-2px);
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-md);
}

.psf-recovery-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.psf-recovery-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.125rem;
  height: 2.125rem;
  border-radius: 0.5rem;
  background-color: var(--card-bg);
  border: 1px solid var(--border);
  color: var(--accent);
}

.psf-recovery-title {
  font-size: 0.9375rem;
  font-weight: 700;
  color: var(--text);
  line-height: 1.3;
}

.psf-recovery-desc {
  font-size: 0.8125rem;
  line-height: 1.45;
  color: var(--text-muted);
}

/* ==========================================================================
   Mode 2: Maintenance / Coming Soon (Countdown + Notify-Me Form)
   ========================================================================== */

.psf-timer {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: clamp(0.625rem, 2vw, 1rem);
  max-width: 34rem;
  margin: 0 auto 2.25rem;
}

.psf-timer[hidden] {
  display: none;
}

.psf-unit {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  padding: clamp(1rem, 2.5vw, 1.375rem) 0.75rem;
  border-radius: 1rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}

.psf-digits {
  font-size: clamp(1.75rem, 4vw, 2.625rem);
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums;
  background: linear-gradient(135deg, var(--text) 35%, var(--accent));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.psf-unit-label {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-subtle);
}

.psf-expired {
  max-width: 34rem;
  margin: 0 auto 2.25rem;
  padding: 1.125rem 1.375rem;
  border-radius: 1rem;
  background-color: var(--psf-ok-bg);
  border: 1px solid var(--psf-ok-border);
  color: var(--psf-ok-text);
  font-size: 1rem;
  font-weight: 700;
  line-height: 1.5;
}

.psf-expired[hidden] {
  display: none;
}

/* Inline Email Notify-Me Form */
.psf-form-wrap {
  max-width: 32rem;
  margin-inline: auto;
}

.psf-form {
  display: flex;
  align-items: stretch;
  gap: 0.625rem;
}

.psf-input-wrap {
  flex: 1 1 auto;
  min-width: 0;
}

.psf-input {
  width: 100%;
  min-height: 2.875rem;
  padding: 0.6875rem 1rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 0.9375rem;
  box-sizing: border-box;
  transition: border-color 180ms ease, box-shadow 180ms ease, background-color 180ms ease;
}

.psf-input::placeholder {
  color: var(--text-subtle);
}

.psf-input:hover {
  background-color: var(--surface-hover);
}

.psf-input:focus-visible {
  outline: none;
  border-color: var(--border-focus);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--border-focus) 26%, transparent);
}

.psf-input[aria-invalid="true"] {
  border-color: var(--psf-err-border);
  background-color: var(--psf-err-bg);
}

.psf-feedback {
  margin: 0.75rem 0 0;
  min-height: 1.35em;
  font-size: 0.875rem;
  font-weight: 500;
  line-height: 1.45;
  text-align: left;
  color: var(--psf-ok-text);
}

.psf-feedback.is-error {
  color: var(--psf-err-text);
}

.psf-support-note {
  margin: 1.75rem 0 0;
  padding-top: 1.25rem;
  border-top: 1px solid var(--border);
  font-size: 0.875rem;
  color: var(--text-subtle);
}

.psf-support-note a {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.psf-support-note a:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

/* Honeypot Anti-Spam Trap */
.psf-honeypot {
  position: absolute;
  left: -9999px;
  width: 1px;
  height: 1px;
  overflow: hidden;
  opacity: 0;
  pointer-events: none;
}

.psf-sr-only {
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

/* Tablet Breakpoint (<= 900px) */
@media (max-width: 900px) {
  .psf-recovery-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .psf-main {
    padding-inline: 1rem;
  }

  .psf-card {
    padding: 1.5rem 1.125rem;
    border-radius: 1.125rem;
  }

  .psf-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .psf-btn {
    width: 100%;
  }

  .psf-recovery-grid,
  .psf-timer {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .psf-form {
    flex-direction: column;
  }

  .psf-feedback {
    text-align: center;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .psf-btn,
  .psf-recovery-link,
  .psf-input {
    transition: none;
  }

  .psf-btn--primary:hover:not(:disabled),
  .psf-recovery-link:hover {
    transform: none;
  }
}
```

## Status & Fallback Controller (`frontend/assets/js/page-status-fallback.js`)

```js
/**
 * Status & Fallback Page Controller (window.PageStatusFallback).
 * Switches between "404" and "maintenance" / "coming-soon" modes,
 * handles safe history.back() navigation with "/" fallback, drives a
 * drift-safe D:H:M:S countdown timer, and validates the notify-me form.
 */
(() => {
  'use strict';

  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  const timers = new WeakMap();

  function padTwo(value) {
    return String(Math.max(0, Math.floor(value))).padStart(2, '0');
  }

  function clearInstanceTimer(root) {
    const existing = timers.get(root);
    if (existing) {
      window.clearInterval(existing);
      timers.delete(root);
    }
  }

  function startCountdown(root) {
    clearInstanceTimer(root);

    const timerEl = root.querySelector('[data-psf-timer]');
    if (!timerEl) return;

    const targetIso = (timerEl.dataset.targetIso || '').trim();
    const targetMs = Date.parse(targetIso);
    const expiredEl = root.querySelector('[data-psf-expired]');
    const daysEl = timerEl.querySelector('[data-psf-days]');
    const hoursEl = timerEl.querySelector('[data-psf-hours]');
    const minutesEl = timerEl.querySelector('[data-psf-minutes]');
    const secondsEl = timerEl.querySelector('[data-psf-seconds]');
    const liveEl = root.querySelector('[data-psf-live]');

    const renderExpired = (announce) => {
      clearInstanceTimer(root);
      timerEl.hidden = true;
      if (expiredEl) expiredEl.hidden = false;
      if (announce && liveEl && expiredEl) {
        liveEl.textContent = expiredEl.textContent.trim();
      }
    };

    const tick = () => {
      if (!Number.isFinite(targetMs)) {
        renderExpired(false);
        return;
      }

      const remainingMs = targetMs - Date.now();
      if (remainingMs <= 0) {
        if (daysEl) daysEl.textContent = '00';
        if (hoursEl) hoursEl.textContent = '00';
        if (minutesEl) minutesEl.textContent = '00';
        if (secondsEl) secondsEl.textContent = '00';
        renderExpired(true);
        return;
      }

      const totalSec = Math.floor(remainingMs / 1000);
      const days = Math.floor(totalSec / 86400);
      const hours = Math.floor((totalSec % 86400) / 3600);
      const minutes = Math.floor((totalSec % 3600) / 60);
      const seconds = totalSec % 60;

      if (daysEl) daysEl.textContent = padTwo(days);
      if (hoursEl) hoursEl.textContent = padTwo(hours);
      if (minutesEl) minutesEl.textContent = padTwo(minutes);
      if (secondsEl) secondsEl.textContent = padTwo(seconds);
    };

    timerEl.hidden = false;
    if (expiredEl) expiredEl.hidden = true;
    tick();

    if (Number.isFinite(targetMs) && targetMs > Date.now()) {
      const intervalId = window.setInterval(tick, 1000);
      timers.set(root, intervalId);
    }
  }

  function applyMode(root, requestedMode) {
    const raw = (requestedMode || root.dataset.statusMode || '404')
      .trim()
      .toLowerCase();
    const isMaintenance = raw === 'maintenance' || raw === 'coming-soon';
    const normalizedMode = isMaintenance ? raw : '404';

    root.dataset.statusMode = normalizedMode;

    const view404 = root.querySelector('[data-psf-view="404"]');
    const viewMaintenance = root.querySelector('[data-psf-view="maintenance"]');
    const statusBadgeText = root.querySelector('[data-psf-status-label]');

    if (view404) view404.hidden = isMaintenance;
    if (viewMaintenance) viewMaintenance.hidden = !isMaintenance;

    if (isMaintenance) {
      if (statusBadgeText && normalizedMode === 'coming-soon') {
        statusBadgeText.textContent = 'Launching Soon \u2022 Early Access Open';
      }
      startCountdown(root);
    } else {
      clearInstanceTimer(root);
    }
  }

  function initFallbackInstance(root) {
    if (!root || root.dataset.psfInitialized === 'true') return;
    root.dataset.psfInitialized = 'true';

    // 1. Safe Go-Back Button (history.back() with "/" fallback)
    const backBtn = root.querySelector('[data-psf-back]');
    if (backBtn) {
      const fallbackUrl = (backBtn.dataset.psfFallbackHref || '/').trim() || '/';
      backBtn.addEventListener('click', () => {
        if (window.history.length > 1 && document.referrer) {
          window.history.back();
        } else {
          window.location.assign(fallbackUrl);
        }
      });
    }

    // 2. Inline Notify-Me Waitlist Form
    const form = root.querySelector('[data-psf-form]');
    const emailInput = root.querySelector('[data-psf-email]');
    const honeypotInput = root.querySelector('[data-psf-honeypot]');
    const submitBtn = root.querySelector('[data-psf-submit]');
    const feedbackEl = root.querySelector('[data-psf-feedback]');

    if (form && emailInput) {
      const endpoint = (form.dataset.psfEndpoint || '').trim();
      const successMsg =
        form.dataset.psfSuccessMessage ||
        'Thanks! We will email you the moment we are back online.';

      const setFeedback = (msg, isError) => {
        if (!feedbackEl) return;
        feedbackEl.textContent = msg;
        feedbackEl.classList.toggle('is-error', Boolean(isError));
      };

      emailInput.addEventListener('input', () => {
        if (emailInput.getAttribute('aria-invalid') === 'true') {
          const valid = EMAIL_REGEX.test(emailInput.value.trim());
          emailInput.setAttribute('aria-invalid', String(!valid));
          if (valid) setFeedback('', false);
        }
      });

      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        setFeedback('', false);

        if (honeypotInput && honeypotInput.value.trim() !== '') {
          form.reset();
          setFeedback(successMsg, false);
          return;
        }

        const email = emailInput.value.trim();
        if (!EMAIL_REGEX.test(email)) {
          emailInput.setAttribute('aria-invalid', 'true');
          setFeedback('Please enter a valid email address.', true);
          emailInput.focus();
          return;
        }

        emailInput.setAttribute('aria-invalid', 'false');
        if (submitBtn) submitBtn.disabled = true;

        try {
          if (endpoint && !endpoint.includes('{{')) {
            const response = await window.fetch(endpoint, {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
                Accept: 'application/json'
              },
              body: JSON.stringify({ email })
            });
            if (!response.ok) {
              throw new Error(`Notify request failed (${response.status})`);
            }
          }

          form.reset();
          setFeedback(successMsg, false);
          root.dispatchEvent(
            new CustomEvent('psf:notify', {
              bubbles: true,
              detail: { email }
            })
          );
        } catch {
          setFeedback(
            'Unable to save your email right now. Please try again shortly.',
            true
          );
        } finally {
          if (submitBtn) submitBtn.disabled = false;
        }
      });
    }

    // 3. Apply Initial Mode
    applyMode(root, root.dataset.statusMode || '404');
  }

  function init() {
    document.querySelectorAll('[data-psf-root]').forEach(initFallbackInstance);
  }

  function setMode(mode) {
    document.querySelectorAll('[data-psf-root]').forEach((root) => {
      applyMode(root, mode);
    });
  }

  window.PageStatusFallback = { init, setMode };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
```

## Status & Fallback Page Markup (`frontend/pages/status-fallback.html`)

```html
<!--
  Designed to sit cleanly between ui-static-header-footer header and footer.
  Set data-status-mode to "404" (default), "maintenance", or "coming-soon".
-->
<main
  id="main-content"
  class="psf-main"
  data-psf-root
  data-status-mode="404"
>
  <div class="psf-container">
    <!-- ==================================================================
         VIEW 1: 404 Not Found
         ================================================================== -->
    <section
      class="psf-view"
      data-psf-view="404"
      aria-labelledby="psf-404-title"
    >
      <div class="psf-card">
        <span class="psf-badge">Error 404</span>
        <p class="psf-code" aria-hidden="true">404</p>
        <h1 id="psf-404-title" class="psf-title">Page Not Found</h1>
        <p class="psf-subtitle">
          The page you are looking for may have been moved, renamed, or temporarily removed from {{BRAND_NAME}}. Use the quick links below to get back on track.
        </p>

        <div class="psf-actions">
          <a href="{{HOME_HREF}}" class="psf-btn psf-btn--primary">Back to Home</a>
          <button
            type="button"
            class="psf-btn psf-btn--secondary"
            data-psf-back
            data-psf-fallback-href="{{HOME_HREF}}"
          >
            Go Back
          </button>
        </div>

        <h2 class="psf-recovery-heading">Quick Recovery Links</h2>
        <ul class="psf-recovery-grid" aria-label="Suggested pages">
          <li>
            <a href="{{HOME_HREF}}" class="psf-recovery-link">
              <span class="psf-recovery-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path>
                  <polyline points="9 22 9 12 15 12 15 22"></polyline>
                </svg>
              </span>
              <span class="psf-recovery-title">Home</span>
              <span class="psf-recovery-desc">Return to the main landing page.</span>
            </a>
          </li>

          <li>
            <a href="{{FEATURES_HREF}}" class="psf-recovery-link">
              <span class="psf-recovery-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>
                  <polyline points="2 17 12 22 22 17"></polyline>
                  <polyline points="2 12 12 17 22 12"></polyline>
                </svg>
              </span>
              <span class="psf-recovery-title">Features &amp; Services</span>
              <span class="psf-recovery-desc">Explore what {{BRAND_NAME}} offers.</span>
            </a>
          </li>

          <li>
            <a href="{{DOCS_HREF}}" class="psf-recovery-link">
              <span class="psf-recovery-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <circle cx="12" cy="12" r="10"></circle>
                  <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path>
                  <line x1="12" y1="17" x2="12.01" y2="17"></line>
                </svg>
              </span>
              <span class="psf-recovery-title">Docs &amp; FAQ</span>
              <span class="psf-recovery-desc">Find guides and common answers.</span>
            </a>
          </li>

          <li>
            <a href="{{CONTACT_HREF}}" class="psf-recovery-link">
              <span class="psf-recovery-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path>
                  <polyline points="22,6 12,13 2,6"></polyline>
                </svg>
              </span>
              <span class="psf-recovery-title">Contact Support</span>
              <span class="psf-recovery-desc">Report a broken link or ask for help.</span>
            </a>
          </li>
        </ul>
      </div>
    </section>

    <!-- ==================================================================
         VIEW 2: Maintenance / Coming Soon
         ================================================================== -->
    <section
      class="psf-view"
      data-psf-view="maintenance"
      aria-labelledby="psf-maint-title"
      hidden
    >
      <div class="psf-card">
        <div class="psf-badge psf-badge--status">
          <span class="psf-status-dot" aria-hidden="true"></span>
          <span data-psf-status-label>Scheduled Maintenance &bull; Systems Upgrading</span>
        </div>

        <h1 id="psf-maint-title" class="psf-title">We Will Be Back Shortly</h1>
        <p class="psf-subtitle">
          {{BRAND_NAME}} is currently undergoing a planned upgrade to improve speed and reliability. Leave your email below and we will notify you the moment we are back online.
        </p>

        <!-- Live D : H : M : S Countdown Timer -->
        <div
          class="psf-timer"
          role="timer"
          aria-label="Estimated time until service returns"
          data-psf-timer
          data-target-iso="2027-01-01T00:00:00Z"
        >
          <div class="psf-unit">
            <span class="psf-digits" data-psf-days>00</span>
            <span class="psf-unit-label">Days</span>
          </div>
          <div class="psf-unit">
            <span class="psf-digits" data-psf-hours>00</span>
            <span class="psf-unit-label">Hours</span>
          </div>
          <div class="psf-unit">
            <span class="psf-digits" data-psf-minutes>00</span>
            <span class="psf-unit-label">Minutes</span>
          </div>
          <div class="psf-unit">
            <span class="psf-digits" data-psf-seconds>00</span>
            <span class="psf-unit-label">Seconds</span>
          </div>
        </div>

        <div class="psf-expired" data-psf-expired hidden>
          Maintenance window complete! Refresh this page to access {{BRAND_NAME}}.
        </div>

        <!-- Inline Notify-Me / Waitlist Form -->
        <div class="psf-form-wrap">
          <form
            class="psf-form"
            data-psf-form
            data-psf-endpoint="{{NOTIFY_ENDPOINT}}"
            data-psf-success-message="You are on the notification list! We will email you as soon as service resumes."
            novalidate
          >
            <div class="psf-honeypot" aria-hidden="true">
              <label for="psf-hp-field">Leave this blank</label>
              <input
                id="psf-hp-field"
                type="text"
                name="company_ref"
                tabindex="-1"
                autocomplete="off"
                data-psf-honeypot
              />
            </div>

            <div class="psf-input-wrap">
              <label for="psf-email-input" class="psf-sr-only">Email address</label>
              <input
                id="psf-email-input"
                type="email"
                name="email"
                class="psf-input"
                placeholder="you@example.com"
                autocomplete="email"
                required
                aria-invalid="false"
                aria-describedby="psf-form-feedback"
                data-psf-email
              />
            </div>

            <button type="submit" class="psf-btn psf-btn--primary" data-psf-submit>
              Notify Me
            </button>
          </form>

          <p
            id="psf-form-feedback"
            class="psf-feedback"
            role="status"
            aria-live="polite"
            data-psf-feedback
          ></p>
        </div>

        <p class="psf-support-note">
          Need urgent assistance? Email us directly at
          <a href="mailto:{{CONTACT_EMAIL}}">{{CONTACT_EMAIL}}</a>.
        </p>
      </div>
    </section>

    <span class="psf-sr-only" role="status" aria-live="polite" data-psf-live></span>
  </div>
</main>
```

## Integration Notes

* **Shell Placement:** Mount `<main id="main-content" class="psf-main">` between `ui-static-header-footer` header and footer partials, or deploy standalone with Master CSS tokens for minimal maintenance pages.
* **Dual-Mode Switching:** Set `data-status-mode="404"` for `404.html`, or set `data-status-mode="maintenance"` / `"coming-soon"` for maintenance and pre-launch pages. Modes can also be toggled at runtime via `window.PageStatusFallback.setMode('maintenance')`.
* **Countdown & Waitlist:** Update `data-target-iso` on `[data-psf-timer]` to an ISO-8601 UTC timestamp and point `data-psf-endpoint` to your notification API (or leave empty/placeholder for client-only demo confirmation).
* **Placeholders & Dynamic Init:** Replace `{{BRAND_NAME}}`, `{{CONTACT_EMAIL}}`, `{{HOME_HREF}}`, `{{FEATURES_HREF}}`, `{{DOCS_HREF}}`, `{{CONTACT_HREF}}`, and `{{NOTIFY_ENDPOINT}}`. Call `window.PageStatusFallback.init()` if injected asynchronously.
