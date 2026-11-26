---
id: ui-static-header-footer
name: Universal Static Header & Footer Shell
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [brand_name, nav_links, cta_label, cta_href, footer_columns, newsletter_endpoint]
tags: [header, footer, navbar, mobile-drawer, newsletter, shell, accessibility, responsive]
priority: 88
---

# Universal Static Header & Footer Shell

A production-grade, zero-dependency site chrome built with semantic HTML5, CSS3, and Vanilla ES6 JavaScript for static websites. It pairs a sticky glassmorphism header (with scroll-condensing height, automatic active-link detection, a dedicated `ui-theme-switcher` slot, and an accessible focus-trapped mobile drawer) with a responsive 4-column newsletter footer featuring a dynamic copyright year and a `ui-cookie-consent` preferences trigger.

## Static Header & Footer Styles (`frontend/assets/css/static-header-footer.css`)

```css
/* ==========================================================================
   Universal Static Header & Footer Shell
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

:root {
  --shf-header-height: 4.75rem;
  --shf-header-height-scrolled: 3.875rem;
  --shf-max-width: 75rem;
  --shf-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --shf-z-header: 900;
  --shf-error: #fca5a5;
  --shf-success: #6ee7b7;
}

[data-theme="light"] {
  --shf-error: #b91c1c;
  --shf-success: #047857;
}

.shf-skip-link {
  position: fixed;
  top: -100%;
  left: 1rem;
  z-index: calc(var(--shf-z-header) + 50);
  padding: 0.625rem 1.125rem;
  border-radius: 0.5rem;
  background-color: var(--primary);
  color: #ffffff;
  font-size: 0.875rem;
  font-weight: 600;
  text-decoration: none;
  box-shadow: var(--shadow-md);
}

.shf-skip-link:focus {
  top: 1rem;
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.shf-header {
  position: sticky;
  top: 0;
  z-index: var(--shf-z-header);
  width: 100%;
  height: var(--shf-header-height);
  background-color: var(--card-bg);
  border-bottom: 1px solid var(--glass-border);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  box-sizing: border-box;
  transition:
    height 240ms var(--shf-ease),
    border-color 240ms ease,
    box-shadow 240ms ease;
}

.shf-header.is-scrolled {
  height: var(--shf-header-height-scrolled);
  border-bottom-color: color-mix(in srgb, var(--primary) 35%, var(--border));
  box-shadow: var(--shadow-md);
}

.shf-container {
  width: 100%;
  max-width: var(--shf-max-width);
  height: 100%;
  margin-inline: auto;
  padding-inline: 1.5rem;
  box-sizing: border-box;
}

.shf-header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.25rem;
}

.shf-brand {
  display: inline-flex;
  align-items: center;
  gap: 0.625rem;
  color: var(--text);
  font-size: 1.125rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  text-decoration: none;
  white-space: nowrap;
  flex-shrink: 0;
}

.shf-brand:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 4px;
  border-radius: 0.375rem;
}

.shf-brand-mark {
  width: 1.625rem;
  height: 1.625rem;
  border-radius: 0.4375rem;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  box-shadow: var(--shadow-sm);
  flex-shrink: 0;
}

.shf-nav {
  display: flex;
  align-items: center;
}

.shf-nav-list {
  display: flex;
  align-items: center;
  gap: 1.75rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.shf-nav-link {
  position: relative;
  display: inline-block;
  padding: 0.375rem 0;
  color: var(--text-muted);
  font-size: 0.9375rem;
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  transition: color 180ms ease;
}

.shf-nav-link::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: -2px;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--primary), var(--accent));
  transform: scaleX(0);
  transform-origin: center;
  transition: transform 220ms var(--shf-ease);
}

.shf-nav-link:hover,
.shf-nav-link:focus-visible,
.shf-nav-link.is-active {
  color: var(--text);
  outline: none;
}

.shf-nav-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 4px;
  border-radius: 0.25rem;
}

.shf-nav-link:hover::after,
.shf-nav-link:focus-visible::after,
.shf-nav-link.is-active::after {
  transform: scaleX(1);
}

.shf-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-shrink: 0;
}

.shf-theme-slot {
  display: inline-flex;
  align-items: center;
}

.shf-cta {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.375rem;
  padding: 0.5rem 1.125rem;
  border-radius: 9999px;
  border: 1px solid var(--primary);
  background-color: var(--primary);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  text-decoration: none;
  white-space: nowrap;
  box-shadow: var(--shadow-sm);
  transition: background-color 180ms ease, border-color 180ms ease, transform 160ms ease, box-shadow 180ms ease;
}

.shf-cta:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.shf-cta:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.shf-cta--full {
  width: 100%;
  min-height: 2.75rem;
  margin-top: 1.25rem;
  box-sizing: border-box;
}

.shf-burger {
  display: none;
  position: relative;
  z-index: calc(var(--shf-z-header) + 20);
  width: 2.625rem;
  height: 2.625rem;
  padding: 0;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text);
  cursor: pointer;
  place-items: center;
  transition: background-color 180ms ease, border-color 180ms ease;
}

.shf-burger:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

.shf-burger:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.shf-burger-line {
  position: absolute;
  width: 1.25rem;
  height: 2px;
  border-radius: 2px;
  background-color: var(--text);
  transition: transform 260ms var(--shf-ease), opacity 180ms ease;
}

.shf-burger-line:nth-child(1) { transform: translateY(-6px); }
.shf-burger-line:nth-child(2) { transform: translateY(0); }
.shf-burger-line:nth-child(3) { transform: translateY(6px); }

.shf-burger[aria-expanded="true"] .shf-burger-line:nth-child(1) {
  transform: translateY(0) rotate(45deg);
}
.shf-burger[aria-expanded="true"] .shf-burger-line:nth-child(2) {
  opacity: 0;
  transform: scaleX(0);
}
.shf-burger[aria-expanded="true"] .shf-burger-line:nth-child(3) {
  transform: translateY(0) rotate(-45deg);
}

.shf-backdrop {
  position: fixed;
  inset: 0;
  z-index: calc(var(--shf-z-header) + 5);
  background-color: rgba(2, 6, 23, 0.62);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  opacity: 0;
  transition: opacity 240ms ease;
}

.shf-backdrop.is-visible {
  opacity: 1;
}

.shf-backdrop[hidden] {
  display: none;
}

.shf-drawer {
  position: fixed;
  top: 0;
  right: 0;
  z-index: calc(var(--shf-z-header) + 10);
  width: min(20rem, 88vw);
  height: 100dvh;
  padding: 5.25rem 1.5rem 2rem;
  box-sizing: border-box;
  background-color: var(--surface);
  border-left: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  transform: translateX(105%);
  transition: transform 300ms var(--shf-ease);
  overflow-y: auto;
  overscroll-behavior: contain;
}

.shf-drawer.is-open {
  transform: translateX(0);
}

.shf-drawer-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.375rem;
}

.shf-drawer-link {
  display: block;
  padding: 0.75rem 1rem;
  border-radius: 0.625rem;
  color: var(--text-muted);
  font-size: 1rem;
  font-weight: 600;
  text-decoration: none;
  transition: background-color 160ms ease, color 160ms ease;
}

.shf-drawer-link:hover,
.shf-drawer-link.is-active {
  background-color: var(--surface-hover);
  color: var(--text);
}

.shf-drawer-link.is-active {
  box-shadow: inset 3px 0 0 var(--primary);
}

.shf-drawer-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

html.shf-scroll-lock {
  overflow: hidden;
  scrollbar-gutter: stable;
}

.shf-footer {
  position: relative;
  width: 100%;
  background-color: var(--surface);
  color: var(--text);
  border-top: 1px solid var(--border);
  overflow-x: clip;
}

.shf-footer-glow {
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  width: min(44rem, 84%);
  height: 1px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--primary),
    var(--accent),
    transparent
  );
  pointer-events: none;
}

.shf-footer-inner {
  padding-block: clamp(3rem, 5vw, 4.5rem) 2rem;
}

.shf-footer-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1.45fr);
  gap: 2.5rem;
  padding-bottom: 2.75rem;
  border-bottom: 1px solid var(--border);
}

.shf-tagline {
  margin: 0.875rem 0 1.375rem;
  color: var(--text-muted);
  font-size: 0.9375rem;
  line-height: 1.6;
  max-width: 30ch;
}

.shf-socials {
  display: flex;
  flex-wrap: wrap;
  gap: 0.625rem;
}

.shf-social-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.375rem;
  height: 2.375rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--bg);
  color: var(--text-muted);
  text-decoration: none;
  transition: color 180ms ease, border-color 180ms ease, transform 180ms var(--shf-ease);
}

.shf-social-btn:hover {
  color: var(--accent);
  border-color: var(--border-focus);
  transform: translateY(-2px);
}

.shf-social-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.shf-footer-heading {
  margin: 0 0 1rem;
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text);
}

.shf-footer-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.625rem;
}

.shf-footer-link {
  display: inline-block;
  color: var(--text-muted);
  font-size: 0.9375rem;
  text-decoration: none;
  transition: color 160ms ease, transform 160ms ease;
}

.shf-footer-link:hover {
  color: var(--text);
  transform: translateX(3px);
}

.shf-footer-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.shf-newsletter-copy {
  margin: 0 0 1rem;
  color: var(--text-muted);
  font-size: 0.9rem;
  line-height: 1.55;
}

.shf-newsletter-form {
  display: flex;
  gap: 0.5rem;
}

.shf-newsletter-input {
  flex: 1 1 auto;
  min-width: 0;
  min-height: 2.625rem;
  padding: 0.5rem 0.875rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: var(--bg);
  color: var(--text);
  font-family: inherit;
  font-size: 0.9rem;
  box-sizing: border-box;
  transition: border-color 180ms ease, box-shadow 180ms ease;
}

.shf-newsletter-input::placeholder {
  color: var(--text-subtle);
}

.shf-newsletter-input:focus-visible {
  outline: none;
  border-color: var(--border-focus);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--border-focus) 24%, transparent);
}

.shf-newsletter-btn {
  min-height: 2.625rem;
  padding: 0.5rem 1.125rem;
  border-radius: 0.5rem;
  border: 1px solid var(--primary);
  background-color: var(--primary);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 160ms ease, border-color 160ms ease;
}

.shf-newsletter-btn:hover:not(:disabled) {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

.shf-newsletter-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.shf-newsletter-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.shf-newsletter-status {
  margin: 0.5rem 0 0;
  min-height: 1.25em;
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--shf-success);
}

.shf-newsletter-status.is-error {
  color: var(--shf-error);
}

.shf-footer-bottom {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding-top: 1.5rem;
  font-size: 0.875rem;
  color: var(--text-subtle);
}

.shf-copy {
  margin: 0;
}

.shf-legal-links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1.25rem;
}

.shf-legal-link,
.shf-cookie-btn {
  color: var(--text-subtle);
  font-family: inherit;
  font-size: 0.875rem;
  text-decoration: none;
  background: transparent;
  border: none;
  padding: 0;
  cursor: pointer;
  transition: color 160ms ease;
}

.shf-legal-link:hover,
.shf-cookie-btn:hover {
  color: var(--text);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.shf-legal-link:focus-visible,
.shf-cookie-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.shf-sr-only {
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

@media (max-width: 900px) {
  .shf-nav,
  .shf-actions .shf-cta {
    display: none;
  }

  .shf-burger {
    display: grid;
  }

  .shf-footer-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 2rem;
  }
}

@media (max-width: 480px) {
  .shf-container {
    padding-inline: 1rem;
  }

  .shf-footer-grid {
    grid-template-columns: 1fr;
    gap: 1.75rem;
  }

  .shf-newsletter-form {
    flex-direction: column;
  }

  .shf-newsletter-btn {
    width: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .shf-header,
  .shf-nav-link,
  .shf-nav-link::after,
  .shf-cta,
  .shf-burger,
  .shf-burger-line,
  .shf-backdrop,
  .shf-drawer,
  .shf-drawer-link,
  .shf-social-btn,
  .shf-footer-link,
  .shf-newsletter-input,
  .shf-newsletter-btn {
    transition: none;
  }

  .shf-cta:hover,
  .shf-social-btn:hover,
  .shf-footer-link:hover {
    transform: none;
  }
}
```

## Static Header & Footer Controller (`frontend/assets/js/static-header-footer.js`)

```javascript
/**
 * Universal Static Header & Footer Controller.
 * Manages sticky scroll state, automatic active-link highlighting,
 * accessible focus-trapped mobile drawer, dynamic copyright year,
 * and client-side newsletter validation with optional fetch() POST.
 */
(() => {
  'use strict';

  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  function normalizePath(href) {
    try {
      const url = new URL(href, window.location.origin);
      return url.pathname.replace(/\/index\.html$/i, '/').replace(/\/+$/, '') || '/';
    } catch {
      return '';
    }
  }

  function initStaticHeader() {
    const header = document.querySelector('[data-shf-header]');
    if (!header || header.dataset.shfInitialized === 'true') return;
    header.dataset.shfInitialized = 'true';

    const trigger = header.querySelector('[data-shf-trigger]');
    const drawer = document.querySelector('[data-shf-drawer]');
    const backdrop = document.querySelector('[data-shf-backdrop]');

    const onScroll = () => {
      header.classList.toggle('is-scrolled', window.scrollY > 24);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    const currentPath = normalizePath(window.location.href);
    document.querySelectorAll('[data-shf-link]').forEach((link) => {
      const linkPath = normalizePath(link.getAttribute('href') || '');
      const isActive = linkPath !== '' && linkPath === currentPath;
      link.classList.toggle('is-active', isActive);
      if (isActive) {
        link.setAttribute('aria-current', 'page');
      } else {
        link.removeAttribute('aria-current');
      }
    });

    if (!trigger || !drawer || !backdrop) return;

    let isOpen = false;
    if ('inert' in drawer) drawer.inert = true;

    const getFocusableElements = () => [
      trigger,
      ...Array.from(
        drawer.querySelectorAll('a[href], button:not([disabled]), input:not([disabled])')
      )
    ];

    const openDrawer = () => {
      isOpen = true;
      trigger.setAttribute('aria-expanded', 'true');
      trigger.setAttribute('aria-label', 'Close navigation menu');
      drawer.setAttribute('aria-hidden', 'false');
      if ('inert' in drawer) drawer.inert = false;
      drawer.classList.add('is-open');
      backdrop.hidden = false;
      window.requestAnimationFrame(() => backdrop.classList.add('is-visible'));
      document.documentElement.classList.add('shf-scroll-lock');

      const firstLink = drawer.querySelector('a[href], button');
      if (firstLink instanceof HTMLElement) {
        firstLink.focus({ preventScroll: true });
      }
    };

    const closeDrawer = ({ restoreFocus = true } = {}) => {
      if (!isOpen) return;
      isOpen = false;
      trigger.setAttribute('aria-expanded', 'false');
      trigger.setAttribute('aria-label', 'Open navigation menu');
      drawer.setAttribute('aria-hidden', 'true');
      if ('inert' in drawer) drawer.inert = true;
      drawer.classList.remove('is-open');
      backdrop.classList.remove('is-visible');
      document.documentElement.classList.remove('shf-scroll-lock');

      window.setTimeout(() => {
        if (!isOpen) backdrop.hidden = true;
      }, 280);

      if (restoreFocus && document.contains(trigger)) {
        trigger.focus({ preventScroll: true });
      }
    };

    trigger.addEventListener('click', () => (isOpen ? closeDrawer() : openDrawer()));
    backdrop.addEventListener('click', () => closeDrawer());

    document.addEventListener('keydown', (event) => {
      if (!isOpen) return;

      if (event.key === 'Escape') {
        event.preventDefault();
        closeDrawer();
        return;
      }

      if (event.key === 'Tab') {
        const focusables = getFocusableElements();
        const first = focusables[0];
        const last = focusables[focusables.length - 1];

        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    });

    window.addEventListener('resize', () => {
      if (window.innerWidth > 900 && isOpen) {
        closeDrawer({ restoreFocus: false });
      }
    });
  }

  function initStaticFooter() {
    const footer = document.querySelector('[data-shf-footer]');
    if (!footer || footer.dataset.shfInitialized === 'true') return;
    footer.dataset.shfInitialized = 'true';

    const yearEl = footer.querySelector('[data-shf-year]');
    if (yearEl) {
      yearEl.textContent = String(new Date().getFullYear());
    }

    const form = footer.querySelector('[data-shf-newsletter]');
    const statusEl = footer.querySelector('[data-shf-newsletter-status]');
    const submitBtn = form ? form.querySelector('button[type="submit"]') : null;

    if (form && statusEl) {
      const endpoint = (form.dataset.shfNewsletterEndpoint || '').trim();

      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const input = form.querySelector('input[type="email"]');
        const email = input ? input.value.trim() : '';

        if (!EMAIL_REGEX.test(email)) {
          statusEl.classList.add('is-error');
          statusEl.textContent = 'Please enter a valid email address.';
          if (input) input.focus();
          return;
        }

        statusEl.classList.remove('is-error');
        if (submitBtn) submitBtn.disabled = true;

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
              throw new Error(`Newsletter request failed (${response.status})`);
            }
          }

          statusEl.textContent = 'Subscribed! Check your inbox for updates.';
          form.reset();
        } catch {
          statusEl.classList.add('is-error');
          statusEl.textContent = 'Subscription failed. Please try again later.';
        } finally {
          if (submitBtn) submitBtn.disabled = false;
        }
      });
    }
  }

  function initStaticHeaderFooter() {
    initStaticHeader();
    initStaticFooter();
  }

  window.initStaticHeaderFooter = initStaticHeaderFooter;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initStaticHeaderFooter);
  } else {
    initStaticHeaderFooter();
  }
})();
```

## Static Header Markup Partial (`frontend/partials/static-header.html`)

```html
<a href="#main-content" class="shf-skip-link">Skip to main content</a>

<header class="shf-header" data-shf-header>
  <div class="shf-container shf-header-inner">
    <a href="/" class="shf-brand" aria-label="Home">
      <span class="shf-brand-mark" aria-hidden="true"></span>
      <span>NovaSite</span>
    </a>

    <nav class="shf-nav" aria-label="Primary navigation">
      <ul class="shf-nav-list">
        <li><a href="/" class="shf-nav-link" data-shf-link>Home</a></li>
        <li><a href="/features.html" class="shf-nav-link" data-shf-link>Features</a></li>
        <li><a href="/pricing.html" class="shf-nav-link" data-shf-link>Pricing</a></li>
        <li><a href="/about.html" class="shf-nav-link" data-shf-link>About</a></li>
      </ul>
    </nav>

    <div class="shf-actions">
      <div class="shf-theme-slot" data-theme-switcher-slot></div>

      <a href="/contact.html" class="shf-cta">Get Started</a>

      <button
        type="button"
        class="shf-burger"
        data-shf-trigger
        aria-label="Open navigation menu"
        aria-expanded="false"
        aria-controls="shf-mobile-drawer"
      >
        <span class="shf-burger-line" aria-hidden="true"></span>
        <span class="shf-burger-line" aria-hidden="true"></span>
        <span class="shf-burger-line" aria-hidden="true"></span>
      </button>
    </div>
  </div>
</header>

<div class="shf-backdrop" data-shf-backdrop hidden></div>

<aside
  id="shf-mobile-drawer"
  class="shf-drawer"
  data-shf-drawer
  aria-label="Mobile navigation"
  aria-hidden="true"
>
  <nav aria-label="Mobile links">
    <ul class="shf-drawer-list">
      <li><a href="/" class="shf-drawer-link" data-shf-link>Home</a></li>
      <li><a href="/features.html" class="shf-drawer-link" data-shf-link>Features</a></li>
      <li><a href="/pricing.html" class="shf-drawer-link" data-shf-link>Pricing</a></li>
      <li><a href="/about.html" class="shf-drawer-link" data-shf-link>About</a></li>
    </ul>
    <a href="/contact.html" class="shf-cta shf-cta--full">Get Started</a>
  </nav>
</aside>
```

## Static Footer Markup Partial (`frontend/partials/static-footer.html`)

```html
<footer class="shf-footer" data-shf-footer>
  <div class="shf-footer-glow" aria-hidden="true"></div>

  <div class="shf-container shf-footer-inner">
    <div class="shf-footer-grid">
      <div>
        <a href="/" class="shf-brand">
          <span class="shf-brand-mark" aria-hidden="true"></span>
          <span>NovaSite</span>
        </a>
        <p class="shf-tagline">
          Fast, accessible, zero-dependency web experiences engineered for clarity and speed.
        </p>

        <div class="shf-socials" aria-label="Social media links">
          <a href="https://github.com" class="shf-social-btn" target="_blank" rel="noopener noreferrer" aria-label="GitHub">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
              <path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.15-1.11-1.46-1.11-1.46-.91-.62.07-.61.07-.61 1 .07 1.53 1.03 1.53 1.03.9 1.52 2.34 1.08 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.64 0 0 .84-.27 2.75 1.02A9.56 9.56 0 0 1 12 6.84c.85 0 1.71.11 2.51.33 1.91-1.29 2.75-1.02 2.75-1.02.55 1.37.2 2.39.1 2.64.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.69-4.57 4.93.36.31.68.92.68 1.85v2.75c0 .27.18.58.69.48A10 10 0 0 0 12 2Z"/>
            </svg>
          </a>
          <a href="https://x.com" class="shf-social-btn" target="_blank" rel="noopener noreferrer" aria-label="X">
            <svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor" aria-hidden="true">
              <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
            </svg>
          </a>
          <a href="https://linkedin.com" class="shf-social-btn" target="_blank" rel="noopener noreferrer" aria-label="LinkedIn">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
              <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77Z"/>
            </svg>
          </a>
        </div>
      </div>

      <nav aria-label="Product links">
        <h3 class="shf-footer-heading">Product</h3>
        <ul class="shf-footer-list">
          <li><a href="/features.html" class="shf-footer-link">Features</a></li>
          <li><a href="/pricing.html" class="shf-footer-link">Pricing</a></li>
          <li><a href="/changelog.html" class="shf-footer-link">Changelog</a></li>
          <li><a href="/docs.html" class="shf-footer-link">Documentation</a></li>
        </ul>
      </nav>

      <nav aria-label="Company links">
        <h3 class="shf-footer-heading">Company</h3>
        <ul class="shf-footer-list">
          <li><a href="/about.html" class="shf-footer-link">About</a></li>
          <li><a href="/blog.html" class="shf-footer-link">Blog</a></li>
          <li><a href="/contact.html" class="shf-footer-link">Contact</a></li>
          <li><a href="/privacy.html" class="shf-footer-link">Privacy Policy</a></li>
        </ul>
      </nav>

      <div>
        <h3 class="shf-footer-heading">Stay Updated</h3>
        <p class="shf-newsletter-copy">
          Product releases and engineering notes—no spam, unsubscribe anytime.
        </p>
        <form
          class="shf-newsletter-form"
          data-shf-newsletter
          data-shf-newsletter-endpoint=""
          novalidate
        >
          <label for="shf-newsletter-email" class="shf-sr-only">Email address</label>
          <input
            id="shf-newsletter-email"
            type="email"
            name="email"
            class="shf-newsletter-input"
            placeholder="you@example.com"
            autocomplete="email"
            required
          />
          <button type="submit" class="shf-newsletter-btn">Join</button>
        </form>
        <p class="shf-newsletter-status" data-shf-newsletter-status role="status" aria-live="polite"></p>
      </div>
    </div>

    <div class="shf-footer-bottom">
      <p class="shf-copy">
        &copy; <span data-shf-year>2026</span> NovaSite. All rights reserved.
      </p>

      <div class="shf-legal-links">
        <a href="/terms.html" class="shf-legal-link">Terms</a>
        <a href="/privacy.html" class="shf-legal-link">Privacy</a>
        <button type="button" class="shf-cookie-btn" data-cc-open>Cookie Settings</button>
      </div>
    </div>
  </div>
</footer>
```

## Integration & Adaptation Checklist

* **`brand_name` Slot:** Replace `NovaSite` inside `.shf-brand` in both `static-header.html` and `static-footer.html`, and update the copyright line in the footer.
* **`nav_links` Slot:** Keep the desktop `.shf-nav-list` and mobile `.shf-drawer-list` links identical, retaining `data-shf-link` on every anchor so active-route highlighting (`aria-current="page"`) works automatically.
* **`cta_label` & `cta_href` Slots:** Update the `.shf-cta` button label and destination URL in both the desktop action bar and mobile drawer.
* **`footer_columns` Slot:** Edit the `<nav>` columns in `static-footer.html`, or remove the newsletter column and adjust `.shf-footer-grid` to `1.5fr 1fr 1fr` for a 3-column layout.
* **`newsletter_endpoint` Slot:** Set `data-shf-newsletter-endpoint` on `<form data-shf-newsletter>` to a static form provider (e.g., Formspree or Web3Forms) or leave empty (`""`) for client-only demo feedback.
* **Cross-Blueprint Slots & Dynamic Loading:** Insert `ui-theme-switcher` markup inside `[data-theme-switcher-slot]` and keep `[data-cc-open]` in the footer for `ui-cookie-consent`. If partials are injected via `fetch()`, call `window.initStaticHeaderFooter()` immediately after DOM insertion.
