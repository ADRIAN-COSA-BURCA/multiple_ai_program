---
id: ui-validated-contact-form
name: Validated Contact Form (Zero-Backend & Async Ready)
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [form_endpoint, submit_button_label, subject_options, max_message_length, success_message, honeypot_field_name]
tags: [form, contact-form, validation, accessibility, honeypot, anti-spam, responsive]
priority: 73
---

# Validated Contact Form (Zero-Backend & Async Ready)

A production-grade, zero-dependency contact form built with semantic HTML5, Master CSS custom properties, and Vanilla ES6 JavaScript. It provides blur-and-input client-side validation, WCAG 2.1 AA error linking (`aria-invalid`, `aria-describedby`, automatic focus on the first invalid field), a live message character counter, an invisible honeypot anti-spam trap, and a pluggable async submission pipeline (`data-cf-endpoint` or static event hook) with loading spinner and status banner feedback.

## Contact Form Styles (`frontend/assets/css/validated-contact-form.css`)

```css
/* ==========================================================================
   Validated Contact Form
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic error/success colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --cf-error: #fca5a5;
  --cf-error-border: #f87171;
  --cf-error-bg: rgba(239, 68, 68, 0.12);
  --cf-success: #6ee7b7;
  --cf-success-border: #34d399;
  --cf-success-bg: rgba(16, 185, 129, 0.12);
}

[data-theme="light"] {
  --cf-error: #b91c1c;
  --cf-error-border: #dc2626;
  --cf-error-bg: rgba(220, 38, 38, 0.08);
  --cf-success: #047857;
  --cf-success-border: #059669;
  --cf-success-bg: rgba(5, 150, 105, 0.08);
}

.cf-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.cf-container {
  width: 100%;
  max-width: 46rem;
  margin-inline: auto;
}

.cf-header {
  margin-bottom: 2rem;
}

.cf-title {
  margin: 0 0 0.625rem;
  font-size: clamp(1.75rem, 3.2vw, 2.5rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.cf-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.cf-card {
  padding: clamp(1.5rem, 3.5vw, 2.5rem);
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.cf-form {
  display: flex;
  flex-direction: column;
  gap: 1.375rem;
}

.cf-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.25rem;
}

.cf-field {
  display: flex;
  flex-direction: column;
  gap: 0.4375rem;
  min-width: 0;
}

.cf-label-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
}

.cf-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text);
}

.cf-required-mark {
  color: var(--cf-error);
  margin-left: 0.125rem;
}

.cf-char-count {
  font-size: 0.75rem;
  font-weight: 500;
  color: var(--text-subtle);
  white-space: nowrap;
}

.cf-char-count.is-limit {
  color: var(--cf-error);
  font-weight: 600;
}

.cf-input,
.cf-select,
.cf-textarea {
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

.cf-input,
.cf-select {
  min-height: 2.875rem;
}

.cf-textarea {
  min-height: 8.5rem;
  resize: vertical;
}

.cf-input::placeholder,
.cf-textarea::placeholder {
  color: var(--text-subtle);
}

.cf-input:hover,
.cf-select:hover,
.cf-textarea:hover {
  background-color: var(--surface-hover);
}

.cf-input:focus-visible,
.cf-select:focus-visible,
.cf-textarea:focus-visible {
  outline: none;
  border-color: var(--border-focus);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--border-focus) 26%, transparent);
}

.cf-input[aria-invalid="true"],
.cf-select[aria-invalid="true"],
.cf-textarea[aria-invalid="true"] {
  border-color: var(--cf-error-border);
  background-color: var(--cf-error-bg);
}

.cf-input[aria-invalid="true"]:focus-visible,
.cf-select[aria-invalid="true"]:focus-visible,
.cf-textarea[aria-invalid="true"]:focus-visible {
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--cf-error-border) 28%, transparent);
}

.cf-error {
  margin: 0;
  font-size: 0.8125rem;
  font-weight: 500;
  line-height: 1.4;
  color: var(--cf-error);
  min-height: 1.15em;
}

.cf-error:empty {
  display: none;
}

.cf-check-wrap {
  display: flex;
  align-items: flex-start;
  gap: 0.625rem;
}

.cf-checkbox {
  width: 1.125rem;
  height: 1.125rem;
  margin: 0.1875rem 0 0;
  accent-color: var(--primary);
  cursor: pointer;
  flex-shrink: 0;
}

.cf-checkbox:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.cf-check-label {
  font-size: 0.875rem;
  line-height: 1.5;
  color: var(--text-muted);
  cursor: pointer;
}

.cf-check-label a {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.cf-check-label a:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.125rem;
}

.cf-honeypot {
  position: absolute;
  left: -9999px;
  width: 1px;
  height: 1px;
  overflow: hidden;
  opacity: 0;
  pointer-events: none;
}

.cf-banner {
  padding: 0.875rem 1rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  font-size: 0.9rem;
  font-weight: 500;
  line-height: 1.5;
}

.cf-banner[hidden] {
  display: none;
}

.cf-banner--success {
  background-color: var(--cf-success-bg);
  border-color: var(--cf-success-border);
  color: var(--cf-success);
}

.cf-banner--error {
  background-color: var(--cf-error-bg);
  border-color: var(--cf-error-border);
  color: var(--cf-error);
}

.cf-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding-top: 0.25rem;
}

.cf-hint {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--text-subtle);
}

.cf-submit {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.625rem;
  min-width: 10.5rem;
  min-height: 2.875rem;
  padding: 0.75rem 1.5rem;
  border-radius: 0.625rem;
  border: 1px solid var(--primary);
  background-color: var(--primary);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
  transition:
    background-color 180ms ease,
    border-color 180ms ease,
    transform 160ms ease,
    box-shadow 180ms ease;
}

.cf-submit:hover:not(:disabled) {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.cf-submit:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.cf-submit:disabled {
  opacity: 0.72;
  cursor: not-allowed;
}

.cf-spinner {
  width: 1rem;
  height: 1rem;
  border-radius: 9999px;
  border: 2px solid rgba(255, 255, 255, 0.35);
  border-top-color: #ffffff;
  display: none;
  animation: cf-spin 700ms linear infinite;
}

.cf-submit.is-loading .cf-spinner {
  display: inline-block;
}

@keyframes cf-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 768px) {
  .cf-row {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 480px) {
  .cf-section {
    padding-inline: 1rem;
  }

  .cf-card {
    padding: 1.25rem;
  }

  .cf-actions {
    flex-direction: column-reverse;
    align-items: stretch;
  }

  .cf-submit {
    width: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .cf-input,
  .cf-select,
  .cf-textarea,
  .cf-submit {
    transition: none;
  }

  .cf-submit:hover:not(:disabled) {
    transform: none;
  }

  .cf-spinner {
    animation: none;
  }
}
```

## Contact Form Validation & Submission Controller (`frontend/assets/js/validated-contact-form.js`)

```javascript
/**
 * Accessible Contact Form Validation & Async Submission Controller.
 * Validates on blur and live-corrects on input, manages ARIA invalid states,
 * checks honeypot trap, updates character counters, and supports optional fetch() POST.
 */
(() => {
  'use strict';

  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  function getErrorMessage(field) {
    const value = field.type === 'checkbox' ? field.checked : field.value.trim();

    if (field.required) {
      if (field.type === 'checkbox' && !value) {
        return field.dataset.errorRequired || 'Please accept this requirement to continue.';
      }
      if (field.type !== 'checkbox' && !value) {
        return field.dataset.errorRequired || 'This field is required.';
      }
    }

    if (field.type === 'email' && value && !EMAIL_REGEX.test(value)) {
      return field.dataset.errorEmail || 'Please enter a valid email address.';
    }

    if (typeof field.minLength === 'number' && field.minLength > 0 && value && value.length < field.minLength) {
      return (
        field.dataset.errorMinlength ||
        `Please enter at least ${field.minLength} characters.`
      );
    }

    if (typeof field.maxLength === 'number' && field.maxLength > 0 && value && value.length > field.maxLength) {
      return (
        field.dataset.errorMaxlength ||
        `Please keep this under ${field.maxLength} characters.`
      );
    }

    return '';
  }

  function initFormInstance(form) {
    if (form.dataset.cfInitialized === 'true') return;
    form.dataset.cfInitialized = 'true';

    const fields = Array.from(form.querySelectorAll('[data-cf-field]'));
    const messageEl = form.querySelector('[data-cf-message]');
    const charCountEl = form.querySelector('[data-cf-char-count]');
    const honeypotEl = form.querySelector('[data-cf-honeypot]');
    const submitBtn = form.querySelector('[data-cf-submit]');
    const submitLabelEl = form.querySelector('[data-cf-submit-label]');
    const bannerEl = form.querySelector('[data-cf-banner]');

    const endpoint = (form.dataset.cfEndpoint || '').trim();
    const successMessage =
      form.dataset.cfSuccessMessage ||
      'Thank you! Your message has been sent successfully.';
    const defaultBtnLabel = submitLabelEl ? submitLabelEl.textContent : 'Send Message';

    function setBanner(type, message) {
      if (!bannerEl) return;
      bannerEl.classList.remove('cf-banner--success', 'cf-banner--error');
      if (!message) {
        bannerEl.textContent = '';
        bannerEl.hidden = true;
        return;
      }
      bannerEl.classList.add(
        type === 'success' ? 'cf-banner--success' : 'cf-banner--error'
      );
      bannerEl.textContent = message;
      bannerEl.hidden = false;
    }

    function setLoading(isLoading) {
      if (!submitBtn) return;
      submitBtn.disabled = isLoading;
      submitBtn.classList.toggle('is-loading', isLoading);
      submitBtn.setAttribute('aria-busy', String(isLoading));
      if (submitLabelEl) {
        submitLabelEl.textContent = isLoading ? 'Sending...' : defaultBtnLabel;
      }
    }

    function validateField(field) {
      const errorId = field.getAttribute('aria-describedby');
      const errorEl = errorId ? document.getElementById(errorId) : null;
      const message = getErrorMessage(field);
      const isInvalid = message.length > 0;

      field.setAttribute('aria-invalid', String(isInvalid));
      if (errorEl) {
        errorEl.textContent = message;
      }

      return !isInvalid;
    }

    function updateCharCount() {
      if (!messageEl || !charCountEl) return;
      const maxLen = messageEl.maxLength > 0 ? messageEl.maxLength : 1000;
      const currentLen = messageEl.value.length;
      charCountEl.textContent = `${currentLen} / ${maxLen}`;
      charCountEl.classList.toggle('is-limit', currentLen >= maxLen);
    }

    fields.forEach((field) => {
      field.addEventListener('blur', () => {
        field.dataset.cfTouched = 'true';
        validateField(field);
      });

      const liveEvent = field.type === 'checkbox' || field.tagName === 'SELECT' ? 'change' : 'input';
      field.addEventListener(liveEvent, () => {
        if (field.dataset.cfTouched === 'true' || field.getAttribute('aria-invalid') === 'true') {
          validateField(field);
        }
      });
    });

    if (messageEl) {
      messageEl.addEventListener('input', updateCharCount);
      updateCharCount();
    }

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      setBanner('', '');

      if (honeypotEl && honeypotEl.value.trim() !== '') {
        form.reset();
        updateCharCount();
        setBanner('success', successMessage);
        return;
      }

      let firstInvalidField = null;
      fields.forEach((field) => {
        field.dataset.cfTouched = 'true';
        const isValid = validateField(field);
        if (!isValid && !firstInvalidField) {
          firstInvalidField = field;
        }
      });

      if (firstInvalidField) {
        firstInvalidField.focus();
        setBanner('error', 'Please fix the highlighted fields before submitting.');
        return;
      }

      const payload = {};
      fields.forEach((field) => {
        if (field.name) {
          payload[field.name] =
            field.type === 'checkbox' ? field.checked : field.value.trim();
        }
      });

      const customEvent = new CustomEvent('cf:submit', {
        bubbles: true,
        cancelable: true,
        detail: { payload, form }
      });

      if (!form.dispatchEvent(customEvent)) {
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
            body: JSON.stringify(payload)
          });

          if (!response.ok) {
            throw new Error(`Submission failed with status ${response.status}`);
          }
        }

        form.reset();
        fields.forEach((field) => {
          field.removeAttribute('data-cf-touched');
          field.setAttribute('aria-invalid', 'false');
          const errorId = field.getAttribute('aria-describedby');
          const errorEl = errorId ? document.getElementById(errorId) : null;
          if (errorEl) errorEl.textContent = '';
        });
        updateCharCount();
        setBanner('success', successMessage);

        form.dispatchEvent(
          new CustomEvent('cf:success', {
            bubbles: true,
            detail: { payload }
          })
        );
      } catch (err) {
        setBanner(
          'error',
          'Unable to send your message right now. Please try again in a moment.'
        );
        form.dispatchEvent(
          new CustomEvent('cf:error', {
            bubbles: true,
            detail: { error: err }
          })
        );
      } finally {
        setLoading(false);
      }
    });
  }

  function initValidatedContactForm() {
    document.querySelectorAll('[data-cf-form]').forEach(initFormInstance);
  }

  window.initValidatedContactForm = initValidatedContactForm;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initValidatedContactForm);
  } else {
    initValidatedContactForm();
  }
})();
```

## Accessible Contact Form Markup Partial (`frontend/partials/validated-contact-form.html`)

```html
<section
  id="contact"
  class="cf-section"
  aria-labelledby="cf-heading"
>
  <div class="cf-container">
    <header class="cf-header">
      <h2 id="cf-heading" class="cf-title">Get in Touch</h2>
      <p class="cf-subtitle">
        Have a project in mind or a question about our platform? Send us a message and we will respond within one business day.
      </p>
    </header>

    <div class="cf-card">
      <form
        class="cf-form"
        data-cf-form
        data-cf-endpoint=""
        data-cf-success-message="Thank you! Your message has been received and we will get back to you shortly."
        novalidate
      >
        <div class="cf-honeypot" aria-hidden="true">
          <label for="cf-company-website">Leave this field empty</label>
          <input
            id="cf-company-website"
            type="text"
            name="company_website"
            tabindex="-1"
            autocomplete="off"
            data-cf-honeypot
          />
        </div>

        <div class="cf-row">
          <div class="cf-field">
            <label for="cf-name" class="cf-label">
              Full Name<span class="cf-required-mark" aria-hidden="true">*</span>
            </label>
            <input
              id="cf-name"
              name="name"
              type="text"
              class="cf-input"
              placeholder="Jane Doe"
              autocomplete="name"
              minlength="2"
              maxlength="100"
              required
              aria-invalid="false"
              aria-describedby="cf-name-error"
              data-cf-field
              data-error-required="Please enter your full name."
              data-error-minlength="Name must be at least 2 characters."
            />
            <p id="cf-name-error" class="cf-error" role="alert"></p>
          </div>

          <div class="cf-field">
            <label for="cf-email" class="cf-label">
              Email Address<span class="cf-required-mark" aria-hidden="true">*</span>
            </label>
            <input
              id="cf-email"
              name="email"
              type="email"
              class="cf-input"
              placeholder="jane@example.com"
              autocomplete="email"
              maxlength="150"
              required
              aria-invalid="false"
              aria-describedby="cf-email-error"
              data-cf-field
              data-error-required="Please enter your email address."
              data-error-email="Please enter a valid email address (e.g., name@domain.com)."
            />
            <p id="cf-email-error" class="cf-error" role="alert"></p>
          </div>
        </div>

        <div class="cf-field">
          <label for="cf-subject" class="cf-label">
            Topic<span class="cf-required-mark" aria-hidden="true">*</span>
          </label>
          <select
            id="cf-subject"
            name="subject"
            class="cf-select"
            required
            aria-invalid="false"
            aria-describedby="cf-subject-error"
            data-cf-field
            data-error-required="Please select a topic."
          >
            <option value="">Select a topic...</option>
            <option value="general">General Inquiry</option>
            <option value="project">New Project Estimate</option>
            <option value="support">Technical Support</option>
            <option value="partnership">Partnership</option>
          </select>
          <p id="cf-subject-error" class="cf-error" role="alert"></p>
        </div>

        <div class="cf-field">
          <div class="cf-label-row">
            <label for="cf-message" class="cf-label">
              Message<span class="cf-required-mark" aria-hidden="true">*</span>
            </label>
            <span class="cf-char-count" data-cf-char-count aria-live="off">0 / 1000</span>
          </div>
          <textarea
            id="cf-message"
            name="message"
            class="cf-textarea"
            placeholder="Tell us about your project, timeline, or question..."
            minlength="10"
            maxlength="1000"
            required
            aria-invalid="false"
            aria-describedby="cf-message-error"
            data-cf-field
            data-cf-message
            data-error-required="Please enter your message."
            data-error-minlength="Please provide at least 10 characters so we can help effectively."
          ></textarea>
          <p id="cf-message-error" class="cf-error" role="alert"></p>
        </div>

        <div class="cf-field">
          <div class="cf-check-wrap">
            <input
              id="cf-consent"
              name="consent"
              type="checkbox"
              class="cf-checkbox"
              required
              aria-invalid="false"
              aria-describedby="cf-consent-error"
              data-cf-field
              data-error-required="Please agree to the privacy policy before sending."
            />
            <label for="cf-consent" class="cf-check-label">
              I agree to the <a href="/privacy.html">Privacy Policy</a> and consent to having my inquiry answered.
            </label>
          </div>
          <p id="cf-consent-error" class="cf-error" role="alert"></p>
        </div>

        <div class="cf-banner" data-cf-banner role="status" aria-live="polite" hidden></div>

        <div class="cf-actions">
          <p class="cf-hint">Fields marked with * are required.</p>
          <button type="submit" class="cf-submit" data-cf-submit>
            <span class="cf-spinner" aria-hidden="true"></span>
            <span data-cf-submit-label>Send Message</span>
          </button>
        </div>
      </form>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`form_endpoint` Slot:** Set `data-cf-endpoint` on `<form data-cf-form>` to a static form provider (such as Formspree or Web3Forms) or your own backend JSON API endpoint. Leave it empty (`""`) for client-only demo mode or intercept the `cf:submit` event.
- **`submit_button_label` Slot:** Change the text inside `<span data-cf-submit-label>` (default `Send Message`); the controller automatically preserves and restores it after the `Sending...` loading state completes.
- **`subject_options` Slot:** Edit the `<option>` items inside `#cf-subject` to match your application's inquiry categories, keeping the first empty-value option so required validation triggers cleanly.
- **`max_message_length` Slot:** Update `maxlength` on `#cf-message` (default `1000`); the live `[data-cf-char-count]` display reads `messageEl.maxLength` automatically.
- **`success_message` & `honeypot_field_name` Slots:** Customize `data-cf-success-message` on the `<form>` for your confirmation copy, and rename `name="company_website"` on the `.cf-honeypot` input if your backend expects a specific trap field name.
- **Dynamic Injection Hook:** If the form partial is loaded asynchronously via `fetch()`, call `window.initValidatedContactForm()` immediately after inserting the markup into the DOM.
