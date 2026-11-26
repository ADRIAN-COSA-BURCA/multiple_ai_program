---
id: page-legal-docs
name: Legal & Compliance Docs Page
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [brand_name, legal_entity, contact_email, jurisdiction, last_updated, effective_date]
tags: [legal-page, privacy-policy, terms-of-service, disclaimer, compliance, table-of-contents, scroll-spy, print-styles, accessibility, static-page]
priority: 75
---

# Legal & Compliance Docs Page

A production-grade, zero-dependency Legal & Compliance `<main>` page designed to sit cleanly between `ui-static-header-footer` landmarks. It unifies **Privacy Policy**, **Terms of Service**, and **Disclaimer** behind a WAI-ARIA document-switcher tablist (or works as a standalone single-document page), pairing a metadata and print bar with a plain-English Key Takeaways callout, an auto-generated sticky left Table of Contents with scroll-spy, a `[data-cc-open]` hook for `ui-cookie-consent`, and a crisp black-on-white `@media print` stylesheet.

## Legal & Compliance Styles (`frontend/assets/css/page-legal-docs.css`)

```css
/* ==========================================================================
   Legal & Compliance Docs Page (.pld-*)
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic notice colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --pld-max-width: 75rem;
  --pld-sticky-top: 5rem;
  --pld-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --pld-notice-text: #fde68a;
  --pld-notice-bg: rgba(245, 158, 11, 0.12);
  --pld-notice-border: rgba(245, 158, 11, 0.38);
}

[data-theme="light"] {
  --pld-notice-text: #92400e;
  --pld-notice-bg: rgba(217, 119, 6, 0.08);
  --pld-notice-border: rgba(217, 119, 6, 0.35);
}

.pld-main {
  position: relative;
  width: 100%;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.pld-container {
  width: 100%;
  max-width: var(--pld-max-width);
  margin-inline: auto;
  padding-inline: 1.5rem;
  box-sizing: border-box;
}

/* ==========================================================================
   Header, Document Switcher & Metadata Bar
   ========================================================================== */

.pld-hero {
  padding-block: clamp(3rem, 5.5vw, 4.75rem) 2rem;
  border-bottom: 1px solid var(--border);
}

.pld-hero-top {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.pld-hero-copy {
  max-width: 44rem;
}

.pld-doc-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.75rem;
  margin-bottom: 0.875rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 14%, var(--surface));
  border: 1px solid color-mix(in srgb, var(--accent) 38%, var(--border));
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.pld-title {
  margin: 0 0 0.625rem;
  font-size: clamp(2rem, 3.8vw, 3rem);
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: -0.025em;
  color: var(--text);
}

.pld-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.pld-print-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.5rem;
  padding: 0.5rem 1.0625rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  white-space: nowrap;
  box-shadow: var(--shadow-sm);
  transition: background-color 160ms ease, border-color 160ms ease, transform 140ms ease;
}

.pld-print-btn:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  transform: translateY(-1px);
}

.pld-print-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

/* Metadata Strip */
.pld-meta-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1.5rem;
  padding: 0.875rem 1.125rem;
  margin-bottom: 1.5rem;
  border-radius: 0.875rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  font-size: 0.875rem;
  color: var(--text-muted);
}

.pld-meta-item {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
}

.pld-meta-label {
  font-weight: 700;
  color: var(--text);
}

/* Accessible Document Switcher Tabs */
.pld-tabs {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem;
  padding: 0.3125rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  max-width: 100%;
  box-sizing: border-box;
}

.pld-tab {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.375rem;
  padding: 0.4375rem 1rem;
  border-radius: 0.5rem;
  border: 1px solid transparent;
  background-color: transparent;
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1.2;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 160ms ease, color 160ms ease, border-color 160ms ease;
}

.pld-tab:hover {
  color: var(--text);
  background-color: var(--surface-hover);
}

.pld-tab:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pld-tab[aria-selected="true"] {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

/* ==========================================================================
   2-Column Legal Reader Layout (Sticky Left TOC + 68ch Prose)
   ========================================================================== */

.pld-content-section {
  padding-block: clamp(2rem, 4vw, 3.5rem) clamp(4rem, 7vw, 6rem);
}

.pld-layout {
  display: grid;
  grid-template-columns: minmax(14rem, 17.5rem) minmax(0, 1fr);
  gap: clamp(2rem, 4vw, 3.5rem);
  align-items: start;
}

/* Sticky Left Table of Contents */
.pld-sidebar {
  position: sticky;
  top: var(--pld-sticky-top);
  min-width: 0;
}

.pld-toc-box {
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  overflow: hidden;
}

.pld-toc-summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.9375rem 1.125rem;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text);
  list-style: none;
  cursor: pointer;
  user-select: none;
  border-bottom: 1px solid transparent;
}

.pld-toc-summary::-webkit-details-marker {
  display: none;
}

.pld-toc-summary:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -2px;
}

.pld-toc-box[open] .pld-toc-summary {
  border-bottom-color: var(--border);
}

.pld-toc-chevron {
  width: 1rem;
  height: 1rem;
  color: var(--text-subtle);
  transition: transform 200ms var(--pld-ease);
}

.pld-toc-box[open] .pld-toc-chevron {
  transform: rotate(180deg);
}

.pld-toc-nav {
  max-height: calc(100dvh - var(--pld-sticky-top) - 6rem);
  overflow-y: auto;
  padding: 0.75rem 0.875rem 1rem;
}

.pld-toc-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.1875rem;
  border-left: 1px solid var(--border);
}

.pld-toc-link {
  display: block;
  padding: 0.375rem 0.75rem;
  margin-left: -1px;
  border-left: 2px solid transparent;
  color: var(--text-muted);
  font-size: 0.875rem;
  line-height: 1.4;
  text-decoration: none;
  transition: color 160ms ease, border-color 160ms ease, background-color 160ms ease;
}

.pld-toc-link--sub {
  padding-left: 1.375rem;
  font-size: 0.8125rem;
  color: var(--text-subtle);
}

.pld-toc-link:hover {
  color: var(--text);
  background-color: var(--surface-hover);
  border-radius: 0 0.375rem 0.375rem 0;
}

.pld-toc-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -2px;
  border-radius: 0.375rem;
}

.pld-toc-link.is-active,
.pld-toc-link[aria-current="location"] {
  color: var(--text);
  font-weight: 700;
  border-left-color: var(--primary);
  background-color: color-mix(in srgb, var(--primary) 12%, transparent);
  border-radius: 0 0.375rem 0.375rem 0;
}

/* Right Prose Column (68ch Optimal Measure) */
.pld-prose-col {
  min-width: 0;
  max-width: 68ch;
}

/* Counsel Review Notice */
.pld-counsel-notice {
  padding: 0.9375rem 1.125rem;
  margin-bottom: 1.5rem;
  border-radius: 0.75rem;
  background-color: var(--pld-notice-bg);
  border: 1px solid var(--pld-notice-border);
  color: var(--pld-notice-text);
  font-size: 0.875rem;
  line-height: 1.55;
}

.pld-counsel-notice strong {
  font-weight: 700;
}

/* Plain-English Key Takeaways Box */
.pld-takeaways {
  padding: 1.375rem 1.5rem;
  margin-bottom: 2rem;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
}

.pld-takeaways-title {
  margin: 0 0 0.75rem;
  font-size: 1rem;
  font-weight: 800;
  color: var(--text);
}

.pld-takeaways-list {
  margin: 0;
  padding-left: 1.25rem;
  display: grid;
  gap: 0.5rem;
  font-size: 0.9375rem;
  line-height: 1.55;
  color: var(--text-muted);
}

/* Document Panels & Typography */
.pld-doc-panel[hidden] {
  display: none;
}

.pld-doc-panel:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 4px;
  border-radius: 0.5rem;
}

.pld-doc-panel h2 {
  margin: 2.25rem 0 0.75rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--border);
  font-size: clamp(1.3125rem, 2.2vw, 1.625rem);
  font-weight: 800;
  line-height: 1.25;
  color: var(--text);
  scroll-margin-top: calc(var(--pld-sticky-top) + 1rem);
}

.pld-doc-panel h2:first-of-type {
  margin-top: 0;
}

.pld-doc-panel h3 {
  margin: 1.5rem 0 0.5rem;
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
  scroll-margin-top: calc(var(--pld-sticky-top) + 1rem);
}

.pld-doc-panel p {
  margin: 0 0 1.125rem;
  font-size: 0.96875rem;
  line-height: 1.72;
  color: var(--text-muted);
}

.pld-doc-panel ul,
.pld-doc-panel ol {
  margin: 0 0 1.25rem;
  padding-left: 1.375rem;
  color: var(--text-muted);
  font-size: 0.96875rem;
  line-height: 1.7;
}

.pld-doc-panel li {
  margin-bottom: 0.4375rem;
}

.pld-doc-panel a {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.pld-doc-panel a:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

/* Cookie Preferences Hook Button (Wired to ui-cookie-consent) */
.pld-cookie-action {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1rem 1.25rem;
  margin: 1.25rem 0 1.5rem;
  border-radius: 0.875rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
}

.pld-cookie-action p {
  margin: 0;
  font-size: 0.875rem;
  line-height: 1.5;
  flex: 1 1 16rem;
}

.pld-cookie-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.375rem;
  padding: 0.4375rem 1rem;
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

.pld-cookie-btn:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

.pld-cookie-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

/* Tablet Breakpoint (<= 960px) */
@media (max-width: 960px) {
  .pld-layout {
    grid-template-columns: 1fr;
    gap: 1.75rem;
  }

  .pld-sidebar {
    position: static;
  }

  .pld-prose-col {
    max-width: 100%;
  }

  .pld-toc-nav {
    max-height: 18rem;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .pld-container {
    padding-inline: 1rem;
  }

  .pld-tabs {
    display: flex;
    width: 100%;
  }

  .pld-tab {
    flex: 1 1 auto;
    padding-inline: 0.625rem;
    font-size: 0.8125rem;
  }

  .pld-print-btn,
  .pld-cookie-btn {
    width: 100%;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .pld-print-btn,
  .pld-tab,
  .pld-toc-chevron,
  .pld-toc-link,
  .pld-cookie-btn {
    transition: none;
  }

  .pld-print-btn:hover {
    transform: none;
  }
}

/* ==========================================================================
   Clean Black-on-White Print Stylesheet
   ========================================================================== */

@media print {
  .pld-main {
    background-color: #ffffff !important;
    color: #000000 !important;
  }

  .pld-tabs,
  .pld-print-btn,
  .pld-sidebar,
  .pld-cookie-btn,
  .pld-counsel-notice {
    display: none !important;
  }

  .pld-hero {
    padding: 0 0 1rem !important;
    border-bottom: 1px solid #cccccc !important;
  }

  .pld-meta-bar,
  .pld-takeaways,
  .pld-cookie-action {
    background: #ffffff !important;
    border: 1px solid #cccccc !important;
    box-shadow: none !important;
    color: #000000 !important;
  }

  .pld-layout {
    display: block !important;
  }

  .pld-prose-col {
    max-width: 100% !important;
  }

  .pld-title,
  .pld-doc-badge,
  .pld-meta-label,
  .pld-takeaways-title,
  .pld-doc-panel h2,
  .pld-doc-panel h3,
  .pld-doc-panel p,
  .pld-doc-panel li,
  .pld-doc-panel a {
    color: #000000 !important;
    border-color: #cccccc !important;
  }

  .pld-doc-panel h2,
  .pld-doc-panel h3 {
    break-after: avoid;
    page-break-after: avoid;
  }
}
```

## Legal Docs Switcher & Auto-TOC Controller (`frontend/assets/js/page-legal-docs.js`)

```js
/**
 * Legal & Compliance Docs Controller (window.PageLegalDocs).
 * Manages WAI-ARIA document switcher tabs, URL hash sync, print button,
 * dynamic h2/h3 Table of Contents generation for the active document,
 * and IntersectionObserver scroll-spy highlighting.
 */
(() => {
  'use strict';

  function slugify(text) {
    return (
      text
        .toLowerCase()
        .trim()
        .replace(/[^a-z0-9\s-]/g, '')
        .replace(/\s+/g, '-')
        .replace(/-+/g, '-') || 'section'
    );
  }

  function prefersReducedMotion() {
    return (
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function initLegalInstance(root) {
    if (!root || root.dataset.pldInitialized === 'true') return;
    root.dataset.pldInitialized = 'true';

    const tabs = Array.from(root.querySelectorAll('[data-pld-tab]'));
    const panels = Array.from(root.querySelectorAll('[data-pld-panel]'));
    const docBadge = root.querySelector('[data-pld-doc-badge]');
    const docTitle = root.querySelector('[data-pld-doc-title]');
    const printBtn = root.querySelector('[data-pld-print]');
    const tocList = root.querySelector('[data-pld-toc-list]');
    const tocDetails = root.querySelector('[data-pld-toc-details]');
    const sidebar = root.querySelector('[data-pld-sidebar]');

    let activeObserver = null;

    if (printBtn) {
      printBtn.addEventListener('click', () => window.print());
    }

    if (tocDetails) {
      tocDetails.open = window.innerWidth > 960;
    }

    function buildTocForPanel(panel) {
      if (activeObserver) {
        activeObserver.disconnect();
        activeObserver = null;
      }

      if (!tocList || !panel) return;
      const headings = Array.from(panel.querySelectorAll('h2, h3'));
      tocList.innerHTML = '';

      if (!headings.length) {
        if (sidebar) sidebar.hidden = true;
        return;
      }

      if (sidebar) sidebar.hidden = false;

      const usedIds = new Set();
      const linkMap = new Map();
      const prefix = panel.id || 'doc';

      headings.forEach((heading) => {
        const text = heading.textContent.trim();
        if (!text) return;

        let id = heading.id ? heading.id.trim() : `${prefix}-${slugify(text)}`;
        if (usedIds.has(id)) {
          let counter = 2;
          while (usedIds.has(`${id}-${counter}`)) counter += 1;
          id = `${id}-${counter}`;
        }
        usedIds.add(id);
        heading.id = id;

        const li = document.createElement('li');
        const link = document.createElement('a');
        link.href = `#${id}`;
        link.textContent = text;
        link.className =
          heading.tagName.toLowerCase() === 'h3'
            ? 'pld-toc-link pld-toc-link--sub'
            : 'pld-toc-link';

        link.addEventListener('click', (event) => {
          const target = document.getElementById(id);
          if (!target) return;
          event.preventDefault();
          target.scrollIntoView({
            behavior: prefersReducedMotion() ? 'auto' : 'smooth',
            block: 'start'
          });
          if (tocDetails && window.innerWidth <= 960) {
            tocDetails.open = false;
          }
        });

        li.appendChild(link);
        tocList.appendChild(li);
        linkMap.set(id, link);
      });

      const setActive = (activeId) => {
        linkMap.forEach((link, id) => {
          const isCurrent = id === activeId;
          link.classList.toggle('is-active', isCurrent);
          if (isCurrent) {
            link.setAttribute('aria-current', 'location');
          } else {
            link.removeAttribute('aria-current');
          }
        });
      };

      if (headings[0]) setActive(headings[0].id);

      if (typeof window.IntersectionObserver === 'function') {
        activeObserver = new window.IntersectionObserver(
          (entries) => {
            const visible = entries
              .filter((entry) => entry.isIntersecting)
              .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
            if (visible.length > 0) {
              setActive(visible[0].target.id);
            }
          },
          { rootMargin: '-88px 0px -65% 0px', threshold: 0 }
        );

        headings.forEach((heading) => activeObserver.observe(heading));
      }
    }

    function activateDocument(docKey, { focusTab = false, updateHash = true } = {}) {
      if (!tabs.length) {
        if (panels[0]) buildTocForPanel(panels[0]);
        return;
      }

      const targetTab =
        tabs.find((t) => t.dataset.pldTab === docKey) || tabs[0];
      const targetPanelId = targetTab.getAttribute('aria-controls');
      const targetPanel = panels.find((p) => p.id === targetPanelId) || panels[0];

      tabs.forEach((tab) => {
        const isSelected = tab === targetTab;
        tab.setAttribute('aria-selected', String(isSelected));
        tab.setAttribute('tabindex', isSelected ? '0' : '-1');
      });

      panels.forEach((panel) => {
        panel.hidden = panel !== targetPanel;
      });

      if (docBadge && targetTab.dataset.pldBadge) {
        docBadge.textContent = targetTab.dataset.pldBadge;
      }
      if (docTitle && targetTab.dataset.pldTitle) {
        docTitle.textContent = targetTab.dataset.pldTitle;
      }

      if (focusTab) {
        targetTab.focus();
      }

      if (
        updateHash &&
        targetTab.dataset.pldTab &&
        typeof window.history.replaceState === 'function'
      ) {
        const url = new URL(window.location.href);
        url.hash = targetTab.dataset.pldTab;
        window.history.replaceState(null, '', url.toString());
      }

      buildTocForPanel(targetPanel);
    }

    // Bind WAI-ARIA tablist click and keyboard navigation
    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => {
        activateDocument(tab.dataset.pldTab, { focusTab: false, updateHash: true });
      });

      tab.addEventListener('keydown', (event) => {
        let nextIndex = -1;
        if (event.key === 'ArrowRight') nextIndex = (index + 1) % tabs.length;
        else if (event.key === 'ArrowLeft')
          nextIndex = (index - 1 + tabs.length) % tabs.length;
        else if (event.key === 'Home') nextIndex = 0;
        else if (event.key === 'End') nextIndex = tabs.length - 1;

        if (nextIndex !== -1) {
          event.preventDefault();
          activateDocument(tabs[nextIndex].dataset.pldTab, {
            focusTab: true,
            updateHash: true
          });
        }
      });
    });

    // Resolve initial document from URL hash or default selected tab
    const hashKey = (window.location.hash || '').replace(/^#/, '').toLowerCase();
    const initialTab =
      tabs.find((t) => t.dataset.pldTab === hashKey) ||
      tabs.find((t) => t.getAttribute('aria-selected') === 'true') ||
      tabs[0];

    activateDocument(initialTab ? initialTab.dataset.pldTab : '', {
      focusTab: false,
      updateHash: false
    });
  }

  function init() {
    document.querySelectorAll('[data-pld-root]').forEach(initLegalInstance);
  }

  window.PageLegalDocs = { init };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
```

## Legal & Compliance Page Markup (`frontend/pages/legal-docs.html`)

```html
<!-- Designed to sit cleanly between ui-static-header-footer header and footer -->
<main id="main-content" class="pld-main" data-pld-root>
  <!-- Header, Metadata Bar & Document Switcher -->
  <section class="pld-hero" aria-labelledby="pld-page-title">
    <div class="pld-container">
      <div class="pld-hero-top">
        <div class="pld-hero-copy">
          <span class="pld-doc-badge" data-pld-doc-badge>Privacy &amp; Data Protection</span>
          <h1 id="pld-page-title" class="pld-title" data-pld-doc-title>Privacy Policy</h1>
          <p class="pld-subtitle">
            Transparency documentation governing how {{BRAND_NAME}} operates, protects personal data, and defines service terms.
          </p>
        </div>

        <button type="button" class="pld-print-btn" data-pld-print>
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <polyline points="6 9 6 2 18 2 18 9"></polyline>
            <path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"></path>
            <rect x="6" y="14" width="12" height="8"></rect>
          </svg>
          <span>Print / Save PDF</span>
        </button>
      </div>

      <div class="pld-meta-bar" aria-label="Document metadata">
        <span class="pld-meta-item">
          <span class="pld-meta-label">Last Updated:</span>
          <span>{{LAST_UPDATED}}</span>
        </span>
        <span class="pld-meta-item">
          <span class="pld-meta-label">Effective Date:</span>
          <span>{{EFFECTIVE_DATE}}</span>
        </span>
        <span class="pld-meta-item">
          <span class="pld-meta-label">Jurisdiction:</span>
          <span>{{JURISDICTION}}</span>
        </span>
        <span class="pld-meta-item">
          <span class="pld-meta-label">Entity:</span>
          <span>{{LEGAL_ENTITY}}</span>
        </span>
      </div>

      <!-- Accessible Document Switcher (Remove tablist & unused panels for standalone single-doc pages) -->
      <div class="pld-tabs" role="tablist" aria-label="Legal documents">
        <button
          type="button"
          id="pld-tab-privacy"
          class="pld-tab"
          role="tab"
          aria-selected="true"
          aria-controls="pld-panel-privacy"
          tabindex="0"
          data-pld-tab="privacy"
          data-pld-badge="Privacy & Data Protection"
          data-pld-title="Privacy Policy"
        >
          Privacy Policy
        </button>
        <button
          type="button"
          id="pld-tab-terms"
          class="pld-tab"
          role="tab"
          aria-selected="false"
          aria-controls="pld-panel-terms"
          tabindex="-1"
          data-pld-tab="terms"
          data-pld-badge="Terms of Use"
          data-pld-title="Terms of Service"
        >
          Terms of Service
        </button>
        <button
          type="button"
          id="pld-tab-disclaimer"
          class="pld-tab"
          role="tab"
          aria-selected="false"
          aria-controls="pld-panel-disclaimer"
          tabindex="-1"
          data-pld-tab="disclaimer"
          data-pld-badge="General Notice"
          data-pld-title="Disclaimer"
        >
          Disclaimer
        </button>
      </div>
    </div>
  </section>

  <!-- 2-Column Legal Reader -->
  <section class="pld-content-section" aria-label="Legal document content">
    <div class="pld-container">
      <div class="pld-layout">
        <!-- Sticky Left Table of Contents -->
        <aside class="pld-sidebar" data-pld-sidebar aria-label="Document table of contents">
          <details class="pld-toc-box" data-pld-toc-details open>
            <summary class="pld-toc-summary">
              <span>On this document</span>
              <svg class="pld-toc-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </summary>
            <nav class="pld-toc-nav" aria-label="Section links">
              <ul class="pld-toc-list" data-pld-toc-list></ul>
            </nav>
          </details>
        </aside>

        <!-- Right 68ch Readable Prose Column -->
        <div class="pld-prose-col">
          <div class="pld-counsel-notice" role="note">
            <strong>Template Notice:</strong> This legal text is a structured starting template for {{BRAND_NAME}}. Have qualified legal counsel in {{JURISDICTION}} review and tailor all clauses before production launch.
          </div>

          <section class="pld-takeaways" aria-labelledby="pld-takeaways-heading">
            <h2 id="pld-takeaways-heading" class="pld-takeaways-title">Key Takeaways (Plain English)</h2>
            <ul class="pld-takeaways-list">
              <li>We collect only the minimum information required to deliver and support {{BRAND_NAME}} services.</li>
              <li>We never sell personal data to third-party brokers, and optional cookies remain off until you consent.</li>
              <li>You can request access, correction, export, or deletion of your data anytime via <a href="mailto:{{CONTACT_EMAIL}}">{{CONTACT_EMAIL}}</a>.</li>
            </ul>
          </section>

          <!-- Document 1: Privacy Policy -->
          <article
            id="pld-panel-privacy"
            class="pld-doc-panel"
            role="tabpanel"
            aria-labelledby="pld-tab-privacy"
            tabindex="0"
            data-pld-panel
          >
            <h2>1. Information We Collect</h2>
            <p>
              {{LEGAL_ENTITY}} (&ldquo;{{BRAND_NAME}}&rdquo;, &ldquo;we&rdquo;, &ldquo;us&rdquo;) collects personal information that you voluntarily provide when contacting us, subscribing to updates, or using our services—such as your name, email address, and inquiry details.
            </p>
            <h3>Technical &amp; Usage Logs</h3>
            <p>
              Our hosting infrastructure may record standard server logs (such as anonymized IP addresses, browser type, and request timestamps) strictly for security monitoring, abuse prevention, and service reliability.
            </p>

            <h2>2. How We Use Your Information</h2>
            <ul>
              <li>To respond to inquiries, support requests, and pre-contractual communications.</li>
              <li>To maintain the security, availability, and integrity of our website and applications.</li>
              <li>To comply with applicable statutory and regulatory obligations in {{JURISDICTION}}.</li>
            </ul>

            <h2>3. Cookies &amp; Storage Technologies</h2>
            <p>
              Essential cookies are strictly necessary for core site functionality and preference storage. Non-essential analytics or marketing technologies are disabled by default and load only after you provide explicit opt-in consent.
            </p>
            <div class="pld-cookie-action">
              <p>Review or withdraw your optional cookie preferences at any time.</p>
              <button type="button" class="pld-cookie-btn" data-cc-open>
                Manage Cookie Preferences
              </button>
            </div>

            <h2>4. Data Retention &amp; Your Rights</h2>
            <p>
              We retain personal data only for as long as necessary to fulfill the purposes outlined above or to satisfy legal accounting and reporting requirements. Subject to local law in {{JURISDICTION}}, you have the right to access, rectify, erase, restrict, or port your personal data.
            </p>
            <p>
              To exercise any privacy right, contact our data protection contact at <a href="mailto:{{CONTACT_EMAIL}}">{{CONTACT_EMAIL}}</a>.
            </p>
          </article>

          <!-- Document 2: Terms of Service -->
          <article
            id="pld-panel-terms"
            class="pld-doc-panel"
            role="tabpanel"
            aria-labelledby="pld-tab-terms"
            tabindex="0"
            data-pld-panel
            hidden
          >
            <h2>1. Acceptance of Terms</h2>
            <p>
              By accessing or using websites, documentation, or services operated by {{LEGAL_ENTITY}} (&ldquo;{{BRAND_NAME}}&rdquo;), you agree to be bound by these Terms of Service and all applicable laws in {{JURISDICTION}}.
            </p>

            <h2>2. Acceptable Use</h2>
            <p>
              You agree not to misuse our services, attempt unauthorized access to underlying systems, introduce malicious code, or scrape protected endpoints in violation of rate limits or robots policies.
            </p>

            <h2>3. Intellectual Property</h2>
            <p>
              All trademarks, original copy, interface designs, and proprietary code published by {{BRAND_NAME}} remain the intellectual property of {{LEGAL_ENTITY}} or its respective licensors unless explicitly licensed otherwise.
            </p>

            <h2>4. Limitation of Liability &amp; Governing Law</h2>
            <p>
              To the maximum extent permitted by law in {{JURISDICTION}}, {{LEGAL_ENTITY}} shall not be liable for indirect, incidental, or consequential damages arising from your use of this site. These terms are governed by the laws of {{JURISDICTION}}.
            </p>
            <p>
              Questions regarding these terms may be sent to <a href="mailto:{{CONTACT_EMAIL}}">{{CONTACT_EMAIL}}</a>.
            </p>
          </article>

          <!-- Document 3: Disclaimer -->
          <article
            id="pld-panel-disclaimer"
            class="pld-doc-panel"
            role="tabpanel"
            aria-labelledby="pld-tab-disclaimer"
            tabindex="0"
            data-pld-panel
            hidden
          >
            <h2>1. General Information Only</h2>
            <p>
              All content published on {{BRAND_NAME}} is provided for general informational and educational purposes only. Nothing on this site constitutes formal legal, financial, medical, or regulated professional advice.
            </p>

            <h2>2. Accuracy &amp; External Links</h2>
            <p>
              While {{LEGAL_ENTITY}} strives to keep information accurate and up to date, we make no warranties regarding completeness or reliability. External links are provided for convenience and do not imply endorsement of third-party content.
            </p>

            <h2>3. Contact</h2>
            <p>
              If you believe any published material requires correction or clarification, please email <a href="mailto:{{CONTACT_EMAIL}}">{{CONTACT_EMAIL}}</a>.
            </p>
          </article>
        </div>
      </div>
    </div>
  </section>
</main>
```

## Integration Notes

* **Shell Placement:** Mount `<main id="main-content" class="pld-main">` between `ui-static-header-footer` header and footer partials.
* **Unified vs. Standalone Mode:** Keep the `.pld-tabs` switcher for a single `/legal.html` hub (supporting `#privacy`, `#terms`, and `#disclaimer` deep links), or delete `.pld-tabs` and the unused `<article data-pld-panel>` blocks to deploy standalone `/privacy.html` or `/terms.html` pages.
* **Cookie Consent Integration:** The `[data-cc-open]` button inside the Privacy Policy automatically opens Batch 3's `ui-cookie-consent` preferences modal when both scripts are loaded.
* **Placeholders & Dynamic Init:** Replace `{{BRAND_NAME}}`, `{{LEGAL_ENTITY}}`, `{{CONTACT_EMAIL}}`, `{{JURISDICTION}}`, `{{LAST_UPDATED}}`, and `{{EFFECTIVE_DATE}}`. Call `window.PageLegalDocs.init()` if injected asynchronously.
