---
id: ui-countdown-waitlist
name: Launch Countdown Timer, Waitlist & Announcement Bar
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [target_iso_date, expired_message, waitlist_endpoint, announcement_id, announcement_text, cta_label]
tags: [countdown, timer, waitlist, announcement-bar, launch, conversion, accessibility, responsive]
priority: 71
---

# Launch Countdown Timer, Waitlist & Announcement Bar

A production-grade, zero-dependency launch and conversion pack built with semantic HTML5, CSS3, and Vanilla ES6 JavaScript. It bundles a drift-safe ISO-8601 `D : H : M : S` countdown timer with `tabular-nums` alignment and clean expiry handling, an inline validated waitlist capture form with honeypot anti-spam and async `fetch()` support, and a `localStorage`-persisted dismissible top announcement bar.

## Countdown, Waitlist & Announcement Styles (`frontend/assets/css/countdown-waitlist.css`)

```css
/* ==========================================================================
   Launch Countdown Timer, Waitlist & Announcement Bar
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic error/success colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --cw-error: #fca5a5;
  --cw-error-border: #f87171;
  --cw-error-bg: rgba(239, 68, 68, 0.12);
  --cw-success: #6ee7b7;
  --cw-success-border: #34d399;
  --cw-success-bg: rgba(16, 185, 129, 0.12);
  --cw-ease: cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="light"] {
  --cw-error: #b91c1c;
  --cw-error-border: #dc2626;
  --cw-error-bg: rgba(220, 38, 38, 0.08);
  --cw-success: #047857;
  --cw-success-border: #059669;
  --cw-success-bg: rgba(5, 150, 105, 0.08);
}

/* ==========================================================================
   1. Dismissible Top Announcement Bar
   ========================================================================== */

.cw-bar {
  position: relative;
  width: 100%;
  background:
    linear-gradient(
      90deg,
      color-mix(in srgb, var(--primary) 18%, var(--surface)),
      color-mix(in srgb, var(--accent) 16%, var(--surface))
    );
  border-bottom: 1px solid var(--border);
  color: var(--text);
  box-sizing: border-box;
}

.cw-bar[hidden] {
  display: none;
}

.cw-bar-inner {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
  padding: 0.625rem 1.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  box-sizing: border-box;
}

.cw-bar-content {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 0.5rem 0.75rem;
  text-align: center;
  font-size: 0.875rem;
  line-height: 1.45;
  flex: 1 1 auto;
  min-width: 0;
}

.cw-bar-pill {
  display: inline-flex;
  align-items: center;
  padding: 0.125rem 0.5625rem;
  border-radius: 9999px;
  background-color: var(--primary);
  color: #ffffff;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  flex-shrink: 0;
}

.cw-bar-text {
  color: var(--text);
  font-weight: 500;
}

.cw-bar-link {
  color: var(--accent);
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 2px;
  white-space: nowrap;
}

.cw-bar-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.cw-bar-dismiss {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2rem;
  height: 2rem;
  padding: 0;
  border-radius: 0.4375rem;
  border: 1px solid transparent;
  background-color: transparent;
  color: var(--text-muted);
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 160ms ease, color 160ms ease, border-color 160ms ease;
}

.cw-bar-dismiss:hover {
  background-color: var(--surface-hover);
  border-color: var(--border);
  color: var(--text);
}

.cw-bar-dismiss:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

/* ==========================================================================
   2. Launch Countdown & Waitlist Section
   ========================================================================== */

.cw-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 7vw, 6.5rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.cw-container {
  width: 100%;
  max-width: 56rem;
  margin-inline: auto;
}

.cw-card {
  position: relative;
  padding: clamp(2rem, 5vw, 3.5rem);
  border-radius: 1.5rem;
  background:
    radial-gradient(
      ellipse 70% 55% at 50% 0%,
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

.cw-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.3125rem 0.875rem;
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

.cw-eyebrow-dot {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 9999px;
  background-color: var(--accent);
  box-shadow: 0 0 10px var(--accent);
}

.cw-title {
  margin: 0 0 0.875rem;
  font-size: clamp(1.875rem, 4vw, 3rem);
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: -0.025em;
  color: var(--text);
}

.cw-subtitle {
  margin: 0 auto 2.25rem;
  max-width: 38rem;
  font-size: clamp(0.9375rem, 1.4vw, 1.0625rem);
  line-height: 1.65;
  color: var(--text-muted);
}

/* D : H : M : S Countdown Grid */
.cw-timer {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: clamp(0.625rem, 2vw, 1.125rem);
  max-width: 34rem;
  margin: 0 auto 2.25rem;
}

.cw-timer[hidden] {
  display: none;
}

.cw-unit {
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

.cw-digits {
  font-size: clamp(1.75rem, 4vw, 2.75rem);
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums;
  background: linear-gradient(135deg, var(--text) 35%, var(--accent));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.cw-unit-label {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-subtle);
}

/* Expired Launch State */
.cw-expired {
  max-width: 34rem;
  margin: 0 auto 2.25rem;
  padding: 1.25rem 1.5rem;
  border-radius: 1rem;
  background-color: var(--cw-success-bg);
  border: 1px solid var(--cw-success-border);
  color: var(--cw-success);
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.5;
}

.cw-expired[hidden] {
  display: none;
}

/* Inline Validated Waitlist Form */
.cw-form-wrap {
  max-width: 32rem;
  margin-inline: auto;
}

.cw-form {
  display: flex;
  align-items: stretch;
  gap: 0.625rem;
}

.cw-input-wrap {
  flex: 1 1 auto;
  min-width: 0;
}

.cw-input {
  width: 100%;
  min-height: 3rem;
  padding: 0.75rem 1rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 0.9375rem;
  box-sizing: border-box;
  transition: border-color 180ms ease, box-shadow 180ms ease, background-color 180ms ease;
}

.cw-input::placeholder {
  color: var(--text-subtle);
}

.cw-input:hover {
  background-color: var(--surface-hover);
}

.cw-input:focus-visible {
  outline: none;
  border-color: var(--border-focus);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--border-focus) 26%, transparent);
}

.cw-input[aria-invalid="true"] {
  border-color: var(--cw-error-border);
  background-color: var(--cw-error-bg);
}

.cw-submit {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 3rem;
  padding: 0.75rem 1.5rem;
  border-radius: 0.625rem;
  border: 1px solid var(--primary);
  background-color: var(--primary);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
  transition: background-color 180ms ease, border-color 180ms ease, transform 160ms ease, box-shadow 180ms ease;
}

.cw-submit:hover:not(:disabled) {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.cw-submit:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.cw-submit:disabled {
  opacity: 0.72;
  cursor: not-allowed;
}

.cw-spinner {
  width: 1rem;
  height: 1rem;
  border-radius: 9999px;
  border: 2px solid rgba(255, 255, 255, 0.35);
  border-top-color: #ffffff;
  display: none;
  animation: cw-spin 700ms linear infinite;
}

.cw-submit.is-loading .cw-spinner {
  display: inline-block;
}

@keyframes cw-spin {
  to {
    transform: rotate(360deg);
  }
}

.cw-feedback {
  margin: 0.75rem 0 0;
  min-height: 1.35em;
  font-size: 0.875rem;
  font-weight: 500;
  line-height: 1.45;
  text-align: left;
  color: var(--cw-success);
}

.cw-feedback.is-error {
  color: var(--cw-error);
}

.cw-note {
  margin: 0.5rem 0 0;
  font-size: 0.8125rem;
  color: var(--text-subtle);
}

/* Honeypot Anti-Spam Trap */
.cw-honeypot {
  position: absolute;
  left: -9999px;
  width: 1px;
  height: 1px;
  overflow: hidden;
  opacity: 0;
  pointer-events: none;
}

.cw-sr-only {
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
  .cw-bar-inner {
    padding-inline: 1rem;
  }

  .cw-card {
    padding: 2rem 1.5rem;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .cw-section {
    padding-inline: 1rem;
  }

  .cw-card {
    padding: 1.5rem 1.125rem;
    border-radius: 1.125rem;
  }

  .cw-timer {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .cw-form {
    flex-direction: column;
  }

  .cw-submit {
    width: 100%;
  }

  .cw-feedback {
    text-align: center;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .cw-bar-dismiss,
  .cw-input,
  .cw-submit {
    transition: none;
  }

  .cw-submit:hover:not(:disabled) {
    transform: none;
  }

  .cw-spinner {
    animation: none;
  }
}
```

## Countdown, Waitlist & Announcement Controller (`frontend/assets/js/countdown-waitlist.js`)

```javascript
/**
 * Launch Countdown Timer, Inline Waitlist & Dismissible Announcement Controller.
 * Features:
 *   1. Version-keyed localStorage dismissal for announcement bars
 *   2. Drift-safe ISO-8601 countdown (D : H : M : S) with expiry state & event
 *   3. Client-side validated waitlist form with honeypot anti-spam & async fetch()
 */
(() => {
  'use strict';

  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  function padTwo(num) {
    return String(Math.max(0, Math.floor(num))).padStart(2, '0');
  }

  function readStorage(key) {
    try {
      return window.localStorage.getItem(key);
    } catch {
      return null;
    }
  }

  function writeStorage(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch {
      // Ignore storage errors in private browsing modes
    }
  }

  function initAnnouncementBar(bar) {
    if (bar.dataset.cwInitialized === 'true') return;
    bar.dataset.cwInitialized = 'true';

    const id = (bar.dataset.cwAnnouncementId || 'default-v1').trim();
    const storageKey = `cw-announcement-dismissed-${id}`;
    const dismissBtn = bar.querySelector('[data-cw-dismiss]');

    if (readStorage(storageKey) === 'true') {
      bar.hidden = true;
      return;
    }

    bar.hidden = false;

    if (dismissBtn) {
      dismissBtn.addEventListener('click', () => {
        bar.hidden = true;
        writeStorage(storageKey, 'true');
        bar.dispatchEvent(
          new CustomEvent('cw:announcement-dismiss', {
            bubbles: true,
            detail: { id }
          })
        );
      });
    }
  }

  function initCountdownInstance(root) {
    if (root.dataset.cwInitialized === 'true') return;
    root.dataset.cwInitialized = 'true';

    const targetIso = (root.dataset.cwTarget || '').trim();
    const targetMs = Date.parse(targetIso);

    const timerEl = root.querySelector('[data-cw-timer]');
    const expiredEl = root.querySelector('[data-cw-expired]');
    const daysEl = root.querySelector('[data-cw-days]');
    const hoursEl = root.querySelector('[data-cw-hours]');
    const minutesEl = root.querySelector('[data-cw-minutes]');
    const secondsEl = root.querySelector('[data-cw-seconds]');
    const liveEl = root.querySelector('[data-cw-live]');

    let timerHandle = null;

    function handleExpired(announce = true) {
      if (timerHandle) {
        window.clearInterval(timerHandle);
        timerHandle = null;
      }

      if (timerEl) timerEl.hidden = true;
      if (expiredEl) expiredEl.hidden = false;

      if (announce && liveEl && expiredEl) {
        liveEl.textContent = expiredEl.textContent.trim();
      }

      root.dispatchEvent(
        new CustomEvent('cw:expired', {
          bubbles: true,
          detail: { targetIso }
        })
      );
    }

    function updateCountdown() {
      if (!Number.isFinite(targetMs)) {
        handleExpired(false);
        return;
      }

      const diffMs = targetMs - Date.now();
      if (diffMs <= 0) {
        if (daysEl) daysEl.textContent = '00';
        if (hoursEl) hoursEl.textContent = '00';
        if (minutesEl) minutesEl.textContent = '00';
        if (secondsEl) secondsEl.textContent = '00';
        handleExpired(true);
        return;
      }

      const totalSeconds = Math.floor(diffMs / 1000);
      const days = Math.floor(totalSeconds / 86400);
      const hours = Math.floor((totalSeconds % 86400) / 3600);
      const minutes = Math.floor((totalSeconds % 3600) / 60);
      const seconds = totalSeconds % 60;

      if (daysEl) daysEl.textContent = padTwo(days);
      if (hoursEl) hoursEl.textContent = padTwo(hours);
      if (minutesEl) minutesEl.textContent = padTwo(minutes);
      if (secondsEl) secondsEl.textContent = padTwo(seconds);
    }

    if (timerEl) {
      updateCountdown();
      if (Number.isFinite(targetMs) && targetMs > Date.now()) {
        timerHandle = window.setInterval(updateCountdown, 1000);
      }
    }

    // Inline Waitlist Form
    const form = root.querySelector('[data-cw-form]');
    const emailInput = root.querySelector('[data-cw-email]');
    const honeypotInput = root.querySelector('[data-cw-honeypot]');
    const submitBtn = root.querySelector('[data-cw-submit]');
    const submitLabelEl = root.querySelector('[data-cw-submit-label]');
    const feedbackEl = root.querySelector('[data-cw-feedback]');

    if (!form || !emailInput) return;

    const endpoint = (form.dataset.cwEndpoint || '').trim();
    const successMsg =
      form.dataset.cwSuccessMessage ||
      'You are on the waitlist! We will notify you as soon as doors open.';
    const defaultLabel = submitLabelEl ? submitLabelEl.textContent : 'Join Waitlist';

    function setFeedback(message, isError = false) {
      if (!feedbackEl) return;
      feedbackEl.textContent = message;
      feedbackEl.classList.toggle('is-error', isError);
    }

    function setLoading(isLoading) {
      if (!submitBtn) return;
      submitBtn.disabled = isLoading;
      submitBtn.classList.toggle('is-loading', isLoading);
      submitBtn.setAttribute('aria-busy', String(isLoading));
      if (submitLabelEl) {
        submitLabelEl.textContent = isLoading ? 'Joining...' : defaultLabel;
      }
    }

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

      // Silent honeypot rejection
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

      const submitEvent = new CustomEvent('cw:submit', {
        bubbles: true,
        cancelable: true,
        detail: { email, form }
      });

      if (!form.dispatchEvent(submitEvent)) {
        return;
      }

      setLoading(true);

      try {
        if (endpoint) {
          const response = await window.fetch(endpoint, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              Accept: 'application/json'
            },
            body: JSON.stringify({ email })
          });

          if (!response.ok) {
            throw new Error(`Waitlist request failed (${response.status})`);
          }
        }

        form.reset();
        setFeedback(successMsg, false);
        form.dispatchEvent(
          new CustomEvent('cw:success', {
            bubbles: true,
            detail: { email }
          })
        );
      } catch (err) {
        setFeedback(
          'Unable to join the waitlist right now. Please try again shortly.',
          true
        );
        form.dispatchEvent(
          new CustomEvent('cw:error', {
            bubbles: true,
            detail: { error: err }
          })
        );
      } finally {
        setLoading(false);
      }
    });
  }

  function initCountdownWaitlist() {
    document.querySelectorAll('[data-cw-bar]').forEach(initAnnouncementBar);
    document.querySelectorAll('[data-cw-root]').forEach(initCountdownInstance);
  }

  window.initCountdownWaitlist = initCountdownWaitlist;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initCountdownWaitlist);
  } else {
    initCountdownWaitlist();
  }
})();
```

## Dismissible Announcement Bar Partial (`frontend/partials/announcement-bar.html`)

```html
<!--
  Place above <header>. Bump data-cw-announcement-id (e.g., "launch-v2")
  whenever you publish a new announcement so previously dismissed bars reappear.
-->
<div
  class="cw-bar"
  data-cw-bar
  data-cw-announcement-id="launch-v1"
  role="region"
  aria-label="Site announcement"
  hidden
>
  <div class="cw-bar-inner">
    <div class="cw-bar-content">
      <span class="cw-bar-pill">New</span>
      <span class="cw-bar-text">Early-access waitlist is now open with 30% founding-member pricing.</span>
      <a href="#launch-waitlist" class="cw-bar-link">Reserve a spot &rarr;</a>
    </div>

    <button
      type="button"
      class="cw-bar-dismiss"
      data-cw-dismiss
      aria-label="Dismiss announcement"
    >
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <line x1="18" y1="6" x2="6" y2="18"></line>
        <line x1="6" y1="6" x2="18" y2="18"></line>
      </svg>
    </button>
  </div>
</div>
```

## Launch Countdown & Waitlist Partial (`frontend/partials/countdown-waitlist.html`)

```html
<!--
  Configurable attributes:
  - data-cw-target: ISO-8601 UTC target timestamp (e.g., "2027-03-01T16:00:00Z")
  - data-cw-endpoint: Formspree / Web3Forms / backend JSON endpoint (leave "" for static demo)
-->
<section
  id="launch-waitlist"
  class="cw-section"
  aria-labelledby="cw-heading"
>
  <div class="cw-container">
    <div
      class="cw-card"
      data-cw-root
      data-cw-target="2027-03-01T16:00:00Z"
    >
      <div class="cw-eyebrow">
        <span class="cw-eyebrow-dot" aria-hidden="true"></span>
        <span>Launching Soon</span>
      </div>

      <h2 id="cw-heading" class="cw-title">
        The Next Generation Platform Arrives Soon
      </h2>

      <p class="cw-subtitle">
        Join the early-access waitlist to lock in founding-member benefits and get notified the moment we go live.
      </p>

      <!-- Live D : H : M : S Countdown Timer -->
      <div
        class="cw-timer"
        role="timer"
        aria-label="Time remaining until launch"
        data-cw-timer
      >
        <div class="cw-unit">
          <span class="cw-digits" data-cw-days>00</span>
          <span class="cw-unit-label">Days</span>
        </div>
        <div class="cw-unit">
          <span class="cw-digits" data-cw-hours>00</span>
          <span class="cw-unit-label">Hours</span>
        </div>
        <div class="cw-unit">
          <span class="cw-digits" data-cw-minutes>00</span>
          <span class="cw-unit-label">Minutes</span>
        </div>
        <div class="cw-unit">
          <span class="cw-digits" data-cw-seconds>00</span>
          <span class="cw-unit-label">Seconds</span>
        </div>
      </div>

      <!-- Revealed automatically when countdown reaches zero -->
      <div class="cw-expired" data-cw-expired hidden>
        We are live! Sign up below for instant access.
      </div>

      <!-- Inline Validated Waitlist Capture -->
      <div class="cw-form-wrap">
        <form
          class="cw-form"
          data-cw-form
          data-cw-endpoint=""
          data-cw-success-message="You are on the list! Check your inbox for your early-access confirmation."
          novalidate
        >
          <div class="cw-honeypot" aria-hidden="true">
            <label for="cw-hp-field">Leave this field blank</label>
            <input
              id="cw-hp-field"
              type="text"
              name="website_url"
              tabindex="-1"
              autocomplete="off"
              data-cw-honeypot
            />
          </div>

          <div class="cw-input-wrap">
            <label for="cw-email-input" class="cw-sr-only">Email address</label>
            <input
              id="cw-email-input"
              type="email"
              name="email"
              class="cw-input"
              placeholder="Enter your email address"
              autocomplete="email"
              required
              aria-invalid="false"
              aria-describedby="cw-form-feedback"
              data-cw-email
            />
          </div>

          <button type="submit" class="cw-submit" data-cw-submit>
            <span class="cw-spinner" aria-hidden="true"></span>
            <span data-cw-submit-label>Join Waitlist</span>
          </button>
        </form>

        <p
          id="cw-form-feedback"
          class="cw-feedback"
          role="status"
          aria-live="polite"
          data-cw-feedback
        ></p>
        <p class="cw-note">No spam, ever. Unsubscribe with a single click.</p>
      </div>

      <span class="cw-sr-only" role="status" aria-live="polite" data-cw-live></span>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`target_iso_date` Slot:** Set `data-cw-target` on `[data-cw-root]` to any valid ISO-8601 UTC timestamp (e.g., `"2027-06-15T14:00:00Z"`).
- **`expired_message` Slot:** Edit the copy inside `[data-cw-expired]` (and optionally swap in a direct launch link button); it replaces the timer automatically once the target date passes and fires the `cw:expired` event.
- **`waitlist_endpoint` Slot:** Set `data-cw-endpoint` on `<form data-cw-form>` to your static form endpoint (Formspree, Web3Forms, Loops) or backend API URL, or leave `""` for client-only demo mode.
- **`announcement_id` & `announcement_text` Slots:** Place `announcement-bar.html` above `<header>`, update `.cw-bar-text` and `.cw-bar-link`, and increment `data-cw-announcement-id` whenever you rotate promotions so dismissed users see the new message.
- **`cta_label` Slot:** Update `<span data-cw-submit-label>` (default `Join Waitlist`); the controller automatically restores this label after the `Joining...` loading state finishes.
- **Dynamic Injection Hook:** Call `window.initCountdownWaitlist()` if either partial is injected asynchronously into the DOM.
