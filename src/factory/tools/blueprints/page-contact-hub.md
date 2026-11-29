---
id: page-contact-hub
name: Contact Hub Page
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [brand_name, contact_email, contact_phone, office_address, business_hours, response_time, directions_url, faq_href]
tags: [contact-page, contact-hub, copy-to-clipboard, location-card, form-slot, privacy-first, accessibility, responsive, static-page]
priority: 78
---

# Contact Hub Page

A production-grade, zero-dependency Contact Hub `<main>` page engineered to sit cleanly between `ui-static-header-footer` landmarks. It uses a **centered, equal-width stacked card layout** (`max-width: 54rem` / ~864px centered inside the 1200px container, zero empty half-screen voids):
- **Hero Header:** Centered response-time status pill, page title, and concise subtitle.
- **Card 1 — Direct Contact & Key Info:** One unified card with a balanced 2×2 grid of contact details (Email, Phone, Address, Business Hours) with one-click clipboard copy and ARIA live feedback.
- **Card 2 — Main Inquiry / Booking Form (`[data-contact-form-slot]`):** Exact same centered width, styled to seamlessly host `ui-validated-contact-form` (with zero nested double-box padding) or the lightweight fallback form.
- **Card 3 — Visit Us / Location & Directions Card:** Exact same centered width, privacy-first location & transit details with a direct directions link, followed by an optional matching-width FAQ strip.

## Contact Hub Styles (`frontend/assets/css/page-contact-hub.css`)

```css
/* ==========================================================================
   Contact Hub Page (.pch-*)
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic status colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --pch-max-width: 75rem;
  --pch-stack-width: 54rem;
  --pch-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --pch-status-text: #6ee7b7;
  --pch-status-bg: rgba(16, 185, 129, 0.14);
  --pch-status-border: rgba(16, 185, 129, 0.42);
  --pch-status-dot: #10b981;
  --pch-error-text: #fca5a5;
  --pch-error-border: #f87171;
  --pch-error-bg: rgba(239, 68, 68, 0.12);
}

[data-theme="light"] {
  --pch-status-text: #047857;
  --pch-status-bg: rgba(5, 150, 105, 0.1);
  --pch-status-border: rgba(5, 150, 105, 0.35);
  --pch-status-dot: #059669;
  --pch-error-text: #b91c1c;
  --pch-error-border: #dc2626;
  --pch-error-bg: rgba(220, 38, 38, 0.08);
}

.pch-main {
  position: relative;
  width: 100%;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.pch-container {
  width: 100%;
  max-width: var(--pch-max-width);
  margin-inline: auto;
  padding-inline: 1.5rem;
  box-sizing: border-box;
}

/* Hero Section (Centered above the stacked cards) */
.pch-hero {
  padding-block: clamp(3rem, 5vw, 4.5rem) clamp(1.75rem, 3.5vw, 2.5rem);
}

.pch-hero-inner {
  max-width: var(--pch-stack-width);
  margin-inline: auto;
  text-align: center;
}

.pch-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.5625rem;
  padding: 0.375rem 0.9375rem;
  margin-bottom: 1.25rem;
  border-radius: 9999px;
  background-color: var(--pch-status-bg);
  border: 1px solid var(--pch-status-border);
  color: var(--pch-status-text);
  font-size: 0.8125rem;
  font-weight: 700;
  line-height: 1.3;
}

.pch-status-dot {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 9999px;
  background-color: var(--pch-status-dot);
  box-shadow: 0 0 10px var(--pch-status-dot);
  flex-shrink: 0;
}

.pch-title {
  margin: 0 0 0.875rem;
  font-size: clamp(2rem, 4vw, 3.125rem);
  font-weight: 800;
  line-height: 1.14;
  letter-spacing: -0.025em;
  color: var(--text);
}

.pch-subtitle {
  margin: 0;
  font-size: clamp(1rem, 1.5vw, 1.125rem);
  line-height: 1.65;
  color: var(--text-muted);
}

/* Main Centered Stacked Cards Layout (Equal-Width Cards, Zero Empty Voids) */
.pch-hub {
  padding-bottom: clamp(2.5rem, 5vw, 4rem);
}

.pch-grid,
.pch-stack {
  display: flex;
  flex-direction: column;
  gap: clamp(1.5rem, 3vw, 2rem);
  width: 100%;
  max-width: var(--pch-stack-width);
  margin-inline: auto;
  box-sizing: border-box;
}

/* Card 1: Direct Channels Container Card */
.pch-channels-col {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  width: 100%;
  box-sizing: border-box;
}

.pch-info-card {
  width: 100%;
  padding: clamp(1.5rem, 3vw, 2rem);
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  box-sizing: border-box;
}

.pch-card-heading {
  margin: 0 0 0.375rem;
  font-size: 1.25rem;
  font-weight: 800;
  color: var(--text);
}

.pch-card-sub {
  margin: 0 0 1.25rem;
  font-size: 0.9375rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.pch-channel-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  align-items: stretch;
}

.pch-channel-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.875rem;
  padding: 1rem 1.125rem;
  border-radius: 0.875rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-sizing: border-box;
  min-width: 0;
  height: 100%;
  transition: border-color 180ms ease, box-shadow 180ms ease, transform 180ms var(--pch-ease);
}

.pch-channel-card:hover {
  border-color: var(--border-focus);
  box-shadow: var(--shadow-md);
  transform: translateY(-2px);
}

.pch-channel-body {
  display: flex;
  align-items: flex-start;
  gap: 0.875rem;
  min-width: 0;
}

.pch-icon-box {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--accent);
  flex-shrink: 0;
}

.pch-channel-label {
  display: block;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-subtle);
  margin-bottom: 0.1875rem;
}

.pch-channel-value {
  display: block;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.45;
  color: var(--text);
  text-decoration: none;
  word-break: break-word;
}

a.pch-channel-value:hover {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

a.pch-channel-value:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.pch-copy-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  min-height: 2.25rem;
  padding: 0.375rem 0.8125rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.8125rem;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.pch-copy-btn:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  color: var(--text);
}

.pch-copy-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pch-copy-btn.is-copied {
  background-color: var(--pch-status-bg);
  border-color: var(--pch-status-border);
  color: var(--pch-status-text);
}

/* Privacy-First Static Location / Map Placeholder Card */
.pch-map-card {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.25rem;
  padding: 1.5rem;
  border-radius: 1.25rem;
  background:
    radial-gradient(circle at 80% 20%, color-mix(in srgb, var(--primary) 16%, transparent), transparent 60%),
    repeating-linear-gradient(
      0deg,
      transparent 0,
      transparent 2.25rem,
      color-mix(in srgb, var(--border) 42%, transparent) 2.25rem,
      color-mix(in srgb, var(--border) 42%, transparent) calc(2.25rem + 1px)
    ),
    repeating-linear-gradient(
      90deg,
      transparent 0,
      transparent 2.25rem,
      color-mix(in srgb, var(--border) 42%, transparent) 2.25rem,
      color-mix(in srgb, var(--border) 42%, transparent) calc(2.25rem + 1px)
    ),
    var(--surface);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
}

.pch-map-head {
  display: flex;
  align-items: flex-start;
  gap: 0.875rem;
}

.pch-map-pin {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--primary) 18%, var(--card-bg));
  border: 1px solid color-mix(in srgb, var(--primary) 48%, transparent);
  color: var(--primary);
  flex-shrink: 0;
}

.pch-map-title {
  margin: 0 0 0.25rem;
  font-size: 1.0625rem;
  font-weight: 700;
  color: var(--text);
}

.pch-map-note {
  margin: 0;
  font-size: 0.875rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.pch-map-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

.pch-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.5rem;
  padding: 0.5rem 1.125rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 160ms ease, border-color 160ms ease, transform 140ms ease, box-shadow 160ms ease;
}

.pch-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pch-btn--primary {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.pch-btn--primary:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.pch-btn--secondary {
  background-color: var(--card-bg);
  color: var(--text);
}

.pch-btn--secondary:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

/* Card 2: Form Slot & Seamless ui-validated-contact-form Hosting */
.pch-form-panel {
  width: 100%;
  padding: clamp(1.5rem, 3.5vw, 2.25rem);
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  box-sizing: border-box;
}

/* Flatten inner ui-validated-contact-form wrapper so it fills Card 2 cleanly without double boxes */
.pch-form-panel .cf-section,
.pch-form-panel .cf-container {
  max-width: 100%;
  width: 100%;
  margin: 0;
  padding: 0;
  background: transparent;
  border: none;
  box-shadow: none;
}

.pch-form-panel .cf-card {
  background: transparent;
  border: none;
  box-shadow: none;
  padding: 0;
}

.pch-form-heading {
  margin: 0 0 0.375rem;
  font-size: 1.375rem;
  font-weight: 800;
  color: var(--text);
}

.pch-form-sub {
  margin: 0 0 1.5rem;
  font-size: 0.9375rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.pch-fallback-form {
  display: flex;
  flex-direction: column;
  gap: 1.125rem;
}

.pch-field {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.pch-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text);
}

.pch-input,
.pch-textarea {
  width: 100%;
  padding: 0.75rem 0.9375rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 0.9375rem;
  line-height: 1.5;
  box-sizing: border-box;
  transition: border-color 180ms ease, box-shadow 180ms ease, background-color 180ms ease;
}

.pch-input {
  min-height: 2.875rem;
}

.pch-textarea {
  min-height: 7.5rem;
  resize: vertical;
}

.pch-input::placeholder,
.pch-textarea::placeholder {
  color: var(--text-subtle);
}

.pch-input:focus-visible,
.pch-textarea:focus-visible {
  outline: none;
  border-color: var(--border-focus);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--border-focus) 26%, transparent);
}

.pch-input[aria-invalid="true"],
.pch-textarea[aria-invalid="true"] {
  border-color: var(--pch-error-border);
  background-color: var(--pch-error-bg);
}

.pch-form-feedback {
  margin: 0;
  min-height: 1.25em;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--pch-status-text);
}

.pch-form-feedback.is-error {
  color: var(--pch-error-text);
}

/* Bottom FAQ Mini-Strip (Matches exact centered card width) */
.pch-faq-strip {
  padding-bottom: clamp(3.5rem, 6vw, 5.5rem);
}

.pch-faq-card {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1.25rem;
  width: 100%;
  max-width: var(--pch-stack-width);
  margin-inline: auto;
  padding: 1.5rem clamp(1.25rem, 3vw, 2rem);
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  box-sizing: border-box;
}

.pch-faq-title {
  margin: 0 0 0.25rem;
  font-size: 1.0625rem;
  font-weight: 700;
  color: var(--text);
}

.pch-faq-text {
  margin: 0;
  font-size: 0.9rem;
  color: var(--text-muted);
}

.pch-sr-only {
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

/* Tablet Breakpoint (<= 760px) */
@media (max-width: 760px) {
  .pch-channel-list {
    grid-template-columns: 1fr;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .pch-container {
    padding-inline: 1rem;
  }

  .pch-channel-card {
    flex-direction: column;
    align-items: flex-start;
  }

  .pch-copy-btn,
  .pch-btn {
    width: 100%;
  }

  .pch-map-actions {
    flex-direction: column;
    align-items: stretch;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .pch-channel-card,
  .pch-copy-btn,
  .pch-btn,
  .pch-input,
  .pch-textarea {
    transition: none;
  }

  .pch-channel-card:hover,
  .pch-btn--primary:hover {
    transform: none;
  }
}
```

## Contact Hub Controller (`frontend/assets/js/page-contact-hub.js`)

```js
/**
 * Contact Hub Page Controller (window.PageContactHub).
 * Handles one-click clipboard copy with ARIA live announcements and
 * lightweight client-side validation for the fallback form when
 * ui-validated-contact-form is not mounted in [data-contact-form-slot].
 */
(() => {
  'use strict';

  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  async function copyToClipboard(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(text);
      return true;
    }

    const helper = document.createElement('textarea');
    helper.value = text;
    helper.setAttribute('readonly', '');
    helper.style.position = 'fixed';
    helper.style.left = '-9999px';
    document.body.appendChild(helper);
    helper.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(helper);
    return ok;
  }

  function initHubInstance(root) {
    if (!root || root.dataset.pchInitialized === 'true') return;
    root.dataset.pchInitialized = 'true';

    const liveRegion = root.querySelector('[data-pch-live]');
    const copyBtns = Array.from(root.querySelectorAll('[data-pch-copy]'));

    // 1. One-click copy-to-clipboard buttons
    copyBtns.forEach((btn) => {
      const defaultLabel = btn.textContent.trim();
      let resetTimer = null;

      btn.addEventListener('click', async () => {
        const value = (btn.dataset.pchCopy || '').trim();
        const label = (btn.dataset.pchCopyLabel || 'Detail').trim();
        if (!value) return;

        try {
          const copied = await copyToClipboard(value);
          if (!copied) return;

          btn.classList.add('is-copied');
          btn.textContent = 'Copied!';
          if (liveRegion) {
            liveRegion.textContent = `${label} copied to clipboard.`;
          }

          window.clearTimeout(resetTimer);
          resetTimer = window.setTimeout(() => {
            btn.classList.remove('is-copied');
            btn.textContent = defaultLabel;
          }, 1800);
        } catch {
          if (liveRegion) {
            liveRegion.textContent = `Unable to copy ${label.toLowerCase()}.`;
          }
        }
      });
    });

    // 2. Lightweight fallback form validation (no-ops if replaced by ui-validated-contact-form)
    const fallbackForm = root.querySelector('[data-pch-fallback-form]');
    const feedbackEl = root.querySelector('[data-pch-fallback-feedback]');
    if (!fallbackForm) return;

    fallbackForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const nameInput = fallbackForm.querySelector('[name="name"]');
      const emailInput = fallbackForm.querySelector('[name="email"]');
      const messageInput = fallbackForm.querySelector('[name="message"]');

      const fields = [nameInput, emailInput, messageInput].filter(Boolean);
      fields.forEach((el) => el.setAttribute('aria-invalid', 'false'));

      let firstInvalid = null;
      if (nameInput && nameInput.value.trim().length < 2) {
        nameInput.setAttribute('aria-invalid', 'true');
        firstInvalid = firstInvalid || nameInput;
      }
      if (emailInput && !EMAIL_REGEX.test(emailInput.value.trim())) {
        emailInput.setAttribute('aria-invalid', 'true');
        firstInvalid = firstInvalid || emailInput;
      }
      if (messageInput && messageInput.value.trim().length < 10) {
        messageInput.setAttribute('aria-invalid', 'true');
        firstInvalid = firstInvalid || messageInput;
      }

      if (firstInvalid) {
        if (feedbackEl) {
          feedbackEl.classList.add('is-error');
          feedbackEl.textContent = 'Please complete all required fields with valid details.';
        }
        firstInvalid.focus();
        return;
      }

      fallbackForm.reset();
      if (feedbackEl) {
        feedbackEl.classList.remove('is-error');
        feedbackEl.textContent = 'Message received! Our team will reply shortly.';
      }
    });
  }

  function init() {
    document.querySelectorAll('[data-pch-root]').forEach(initHubInstance);
  }

  window.PageContactHub = { init };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
```

## Contact Hub Page Markup (`frontend/pages/contact.html`)

```html
<!-- Designed to sit cleanly between ui-static-header-footer header and footer -->
<main id="main-content" class="pch-main" data-pch-root>
  <!-- Hero Header -->
  <section class="pch-hero" aria-labelledby="pch-page-title">
    <div class="pch-container">
      <div class="pch-hero-inner">
        <div class="pch-status-pill">
          <span class="pch-status-dot" aria-hidden="true"></span>
          <span>{{RESPONSE_TIME}}</span>
        </div>
        <h1 id="pch-page-title" class="pch-title">Contact {{BRAND_NAME}}</h1>
        <p class="pch-subtitle">
          Have a question, project brief, or support request? Reach us directly through any channel below or send a message using the form.
        </p>
      </div>
    </div>
  </section>

  <!-- Centered Equal-Width Stacked Cards -->
  <section class="pch-hub" aria-label="Contact details, inquiry form, and location">
    <div class="pch-container">
      <div class="pch-grid pch-stack">
        <!-- Card 1: Direct Contact & Key Info (2x2 Grid Inside Unified Card) -->
        <div class="pch-info-card">
          <h2 class="pch-card-heading">Direct Contact</h2>
          <p class="pch-card-sub">
            Reach {{BRAND_NAME}} directly using any of the details below, or copy them in one click.
          </p>
          <ul class="pch-channel-list" aria-label="Direct contact methods">
            <li class="pch-channel-card">
              <div class="pch-channel-body">
                <span class="pch-icon-box" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"></path>
                    <polyline points="22,6 12,13 2,6"></polyline>
                  </svg>
                </span>
                <div>
                  <span class="pch-channel-label">Email</span>
                  <a href="mailto:{{CONTACT_EMAIL}}" class="pch-channel-value">{{CONTACT_EMAIL}}</a>
                </div>
              </div>
              <button
                type="button"
                class="pch-copy-btn"
                data-pch-copy="{{CONTACT_EMAIL}}"
                data-pch-copy-label="Email address"
                aria-label="Copy email address"
              >
                Copy
              </button>
            </li>

            <li class="pch-channel-card">
              <div class="pch-channel-body">
                <span class="pch-icon-box" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"></path>
                  </svg>
                </span>
                <div>
                  <span class="pch-channel-label">Phone</span>
                  <a href="tel:{{CONTACT_PHONE}}" class="pch-channel-value">{{CONTACT_PHONE}}</a>
                </div>
              </div>
              <button
                type="button"
                class="pch-copy-btn"
                data-pch-copy="{{CONTACT_PHONE}}"
                data-pch-copy-label="Phone number"
                aria-label="Copy phone number"
              >
                Copy
              </button>
            </li>

            <li class="pch-channel-card">
              <div class="pch-channel-body">
                <span class="pch-icon-box" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
                    <circle cx="12" cy="10" r="3"></circle>
                  </svg>
                </span>
                <div>
                  <span class="pch-channel-label">Office Address</span>
                  <span class="pch-channel-value">{{OFFICE_ADDRESS}}</span>
                </div>
              </div>
              <button
                type="button"
                class="pch-copy-btn"
                data-pch-copy="{{OFFICE_ADDRESS}}"
                data-pch-copy-label="Office address"
                aria-label="Copy office address"
              >
                Copy
              </button>
            </li>

            <li class="pch-channel-card">
              <div class="pch-channel-body">
                <span class="pch-icon-box" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <circle cx="12" cy="12" r="10"></circle>
                    <polyline points="12 6 12 12 16 14"></polyline>
                  </svg>
                </span>
                <div>
                  <span class="pch-channel-label">Business Hours</span>
                  <span class="pch-channel-value">{{BUSINESS_HOURS}}</span>
                </div>
              </div>
            </li>
          </ul>
        </div>

        <!-- Card 2: Main Inquiry / Booking Form (Exact Same Centered Width) -->
        <div class="pch-form-panel" data-contact-form-slot>
          <!--
            DROP-IN SLOT: Replace the lightweight fallback form below with
            frontend/partials/validated-contact-form.html (ui-validated-contact-form)
            for full honeypot anti-spam, character counter, and async endpoint POST.
          -->
          <h2 class="pch-form-heading">Send a Message</h2>
          <p class="pch-form-sub">
            Fill out the form below and a member of the {{BRAND_NAME}} team will respond promptly.
          </p>

          <form class="pch-fallback-form" data-pch-fallback-form novalidate>
            <div class="pch-field">
              <label for="pch-name" class="pch-label">Full Name</label>
              <input
                id="pch-name"
                name="name"
                type="text"
                class="pch-input"
                placeholder="Jane Doe"
                autocomplete="name"
                required
              />
            </div>

            <div class="pch-field">
              <label for="pch-email" class="pch-label">Email Address</label>
              <input
                id="pch-email"
                name="email"
                type="email"
                class="pch-input"
                placeholder="jane@example.com"
                autocomplete="email"
                required
              />
            </div>

            <div class="pch-field">
              <label for="pch-message" class="pch-label">Message</label>
              <textarea
                id="pch-message"
                name="message"
                class="pch-textarea"
                placeholder="Tell us how we can help..."
                required
              ></textarea>
            </div>

            <p class="pch-form-feedback" data-pch-fallback-feedback role="status" aria-live="polite"></p>

            <button type="submit" class="pch-btn pch-btn--primary">Send Message</button>
          </form>
        </div>

        <!-- Card 3: Visit Us / Privacy-First Location & Directions (Exact Same Centered Width) -->
        <div class="pch-map-card">
          <div class="pch-map-head">
            <span class="pch-map-pin" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
                <circle cx="12" cy="10" r="3"></circle>
              </svg>
            </span>
            <div>
              <h2 class="pch-map-title">Visit {{BRAND_NAME}}</h2>
              <p class="pch-map-note">
                {{OFFICE_ADDRESS}} &mdash; {{BUSINESS_HOURS}}. No third-party map trackers are loaded on this page.
              </p>
            </div>
          </div>
          <div class="pch-map-actions">
            <a
              href="{{DIRECTIONS_URL}}"
              class="pch-btn pch-btn--secondary"
              target="_blank"
              rel="noopener noreferrer"
            >
              Get Directions
            </a>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- Bottom FAQ Mini-Strip -->
  <section class="pch-faq-strip" aria-labelledby="pch-faq-heading">
    <div class="pch-container">
      <div class="pch-faq-card">
        <div>
          <h2 id="pch-faq-heading" class="pch-faq-title">Looking for quick answers?</h2>
          <p class="pch-faq-text">
            Browse our frequently asked questions for instant details on pricing, onboarding, and support.
          </p>
        </div>
        <a href="{{FAQ_HREF}}" class="pch-btn pch-btn--secondary">Browse FAQ</a>
      </div>
    </div>
  </section>

  <span class="pch-sr-only" role="status" aria-live="polite" data-pch-live></span>
</main>
```

## Integration Notes

- **Shell Placement:** Mount `<main id="main-content" class="pch-main">` directly between `ui-static-header-footer` header and footer partials so the skip-to-content link resolves cleanly.
- **Placeholders:** Replace `{{BRAND_NAME}}`, `{{RESPONSE_TIME}}` (e.g., `Typically replies within 24 hours`), `{{CONTACT_EMAIL}}`, `{{CONTACT_PHONE}}`, `{{OFFICE_ADDRESS}}`, `{{BUSINESS_HOURS}}`, `{{DIRECTIONS_URL}}`, and `{{FAQ_HREF}}` (e.g., `/#faq`).
- **Form Blueprint Upgrade:** To enable honeypot anti-spam, live character counting, and async JSON submission, replace the inner contents of `[data-contact-form-slot]` with `ui-validated-contact-form`; `page-contact-hub.js` automatically skips its fallback handler when `[data-pch-fallback-form]` is absent.
- **Dynamic Injection:** Call `window.PageContactHub.init()` if the page markup is injected asynchronously into the DOM.
