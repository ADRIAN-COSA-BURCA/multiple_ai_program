---
id: ui-article-toc
name: Long-Form Article Reader with Auto-TOC, Scroll-Spy & Code Copy
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [words_per_minute, toc_heading_levels, sticky_top_offset, code_copy_label, mobile_toc_summary]
tags: [article, blog, docs, toc, table-of-contents, scroll-spy, reading-time, code-copy, accessibility, responsive]
priority: 68
---

# Long-Form Article Reader with Auto-TOC, Scroll-Spy & Code Copy

A production-grade, zero-dependency editorial and documentation layout built with semantic HTML5, CSS3, and Vanilla ES6 JavaScript. It automatically scans article headings (`h2`/`h3`), generates collision-free anchor IDs, populates a sticky Table of Contents with `IntersectionObserver` scroll-spy (`aria-current="location"`), estimates reading time from word count, and enhances every `<pre><code>` block with a language badge and one-click clipboard copy button.

## Article & Sticky TOC Styles (`frontend/assets/css/article-toc.css`)

```css
/* ==========================================================================
   Long-Form Article Reader, Sticky TOC & Code Copy Blocks
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

:root {
  --atoc-sticky-top: 5rem;
  --atoc-copied-text: #6ee7b7;
  --atoc-copied-bg: rgba(16, 185, 129, 0.14);
  --atoc-copied-border: rgba(16, 185, 129, 0.42);
  --atoc-ease: cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="light"] {
  --atoc-copied-text: #047857;
  --atoc-copied-bg: rgba(5, 150, 105, 0.1);
  --atoc-copied-border: rgba(5, 150, 105, 0.35);
}

.atoc-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3rem, 6vw, 5.5rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.atoc-container {
  width: 100%;
  max-width: 74rem;
  margin-inline: auto;
}

/* Two-Column Editorial Layout */
.atoc-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(15rem, 18.5rem);
  gap: clamp(2rem, 4vw, 3.5rem);
  align-items: start;
}

/* Article Header & Metadata */
.atoc-article {
  min-width: 0;
  max-width: 48rem;
}

.atoc-article-header {
  padding-bottom: 1.75rem;
  margin-bottom: 2rem;
  border-bottom: 1px solid var(--border);
}

.atoc-eyebrow {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.75rem;
  margin-bottom: 1rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 16%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 42%, transparent);
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.atoc-title {
  margin: 0 0 1rem;
  font-size: clamp(1.875rem, 4vw, 2.875rem);
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: -0.025em;
  color: var(--text);
}

.atoc-lead {
  margin: 0 0 1.375rem;
  font-size: clamp(1.0625rem, 1.6vw, 1.1875rem);
  line-height: 1.65;
  color: var(--text-muted);
}

.atoc-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.625rem 1.25rem;
  font-size: 0.875rem;
  color: var(--text-subtle);
}

.atoc-meta-item {
  display: inline-flex;
  align-items: center;
  gap: 0.4375rem;
}

.atoc-meta-icon {
  width: 0.9375rem;
  height: 0.9375rem;
  color: var(--accent);
  flex-shrink: 0;
}

/* Readable Prose Typography */
.atoc-body {
  font-size: 1.03125rem;
  line-height: 1.75;
  color: var(--text-muted);
  max-width: 68ch;
}

.atoc-body > :first-child {
  margin-top: 0;
}

.atoc-body h2,
.atoc-body h3 {
  position: relative;
  color: var(--text);
  font-weight: 800;
  letter-spacing: -0.015em;
  scroll-margin-top: calc(var(--atoc-sticky-top) + 1rem);
}

.atoc-body h2 {
  margin: 2.5rem 0 0.875rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--border);
  font-size: clamp(1.375rem, 2.4vw, 1.75rem);
  line-height: 1.25;
}

.atoc-body h3 {
  margin: 1.875rem 0 0.625rem;
  font-size: clamp(1.125rem, 1.8vw, 1.3125rem);
  line-height: 1.35;
}

.atoc-body p {
  margin: 0 0 1.25rem;
}

.atoc-body ul,
.atoc-body ol {
  margin: 0 0 1.375rem;
  padding-left: 1.375rem;
}

.atoc-body li {
  margin-bottom: 0.4375rem;
}

.atoc-body a {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.atoc-body a:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.atoc-body blockquote {
  margin: 1.5rem 0;
  padding: 1rem 1.25rem;
  border-left: 3px solid var(--primary);
  border-radius: 0 0.75rem 0.75rem 0;
  background-color: var(--card-bg);
  color: var(--text);
}

.atoc-body blockquote > :last-child {
  margin-bottom: 0;
}

.atoc-body :not(pre) > code {
  padding: 0.125rem 0.375rem;
  border-radius: 0.375rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.875em;
}

/* Injected Heading Anchor Link */
.atoc-anchor {
  display: inline-flex;
  align-items: center;
  margin-left: 0.5rem;
  color: var(--text-subtle);
  text-decoration: none;
  font-weight: 600;
  opacity: 0.45;
  transition: opacity 160ms ease, color 160ms ease;
}

.atoc-body h2:hover .atoc-anchor,
.atoc-body h3:hover .atoc-anchor,
.atoc-anchor:focus-visible {
  opacity: 1;
  color: var(--primary);
}

/* Enhanced Code Block with Header & One-Click Copy Button */
.atoc-code-block {
  margin: 1.5rem 0;
  border-radius: 0.875rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  max-width: 100%;
}

.atoc-code-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.5rem 0.875rem;
  background-color: var(--card-bg);
  border-bottom: 1px solid var(--border);
}

.atoc-code-lang {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--text-subtle);
}

.atoc-copy-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  min-height: 1.875rem;
  padding: 0.25rem 0.6875rem;
  border-radius: 0.4375rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.atoc-copy-btn:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  color: var(--text);
}

.atoc-copy-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.atoc-copy-btn.is-copied {
  background-color: var(--atoc-copied-bg);
  border-color: var(--atoc-copied-border);
  color: var(--atoc-copied-text);
}

.atoc-code-block pre {
  margin: 0;
  padding: 1rem 1.125rem;
  overflow-x: auto;
  max-width: 100%;
  box-sizing: border-box;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.875rem;
  line-height: 1.6;
  color: var(--text);
}

.atoc-code-block pre code {
  background: transparent;
  border: none;
  padding: 0;
  font-size: inherit;
  color: inherit;
}

/* Sticky Table of Contents Sidebar */
.atoc-sidebar {
  position: sticky;
  top: var(--atoc-sticky-top);
  min-width: 0;
}

.atoc-toc-details {
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  overflow: hidden;
}

.atoc-toc-summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 1rem 1.125rem;
  font-size: 0.8125rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text);
  list-style: none;
  cursor: pointer;
  user-select: none;
  border-bottom: 1px solid transparent;
}

.atoc-toc-summary::-webkit-details-marker {
  display: none;
}

.atoc-toc-summary:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -2px;
  border-radius: 0.875rem;
}

.atoc-toc-details[open] .atoc-toc-summary {
  border-bottom-color: var(--border);
}

.atoc-toc-chevron {
  width: 1rem;
  height: 1rem;
  color: var(--text-subtle);
  transition: transform 200ms var(--atoc-ease);
}

.atoc-toc-details[open] .atoc-toc-chevron {
  transform: rotate(180deg);
}

.atoc-nav {
  max-height: calc(100dvh - var(--atoc-sticky-top) - 6rem);
  overflow-y: auto;
  padding: 0.75rem 0.875rem 1rem;
}

.atoc-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.1875rem;
  border-left: 1px solid var(--border);
}

.atoc-link {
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

.atoc-link--sub {
  padding-left: 1.375rem;
  font-size: 0.8125rem;
  color: var(--text-subtle);
}

.atoc-link:hover {
  color: var(--text);
  background-color: var(--surface-hover);
  border-radius: 0 0.375rem 0.375rem 0;
}

.atoc-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -2px;
  border-radius: 0.375rem;
}

.atoc-link.is-active,
.atoc-link[aria-current="location"] {
  color: var(--text);
  font-weight: 700;
  border-left-color: var(--primary);
  background-color: color-mix(in srgb, var(--primary) 12%, transparent);
  border-radius: 0 0.375rem 0.375rem 0;
}

.atoc-sr-only {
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

/* Tablet Breakpoint (<= 1024px): Move TOC above article as collapsible dropdown */
@media (max-width: 1024px) {
  .atoc-layout {
    grid-template-columns: 1fr;
    gap: 1.75rem;
  }

  .atoc-sidebar {
    position: static;
    order: -1;
  }

  .atoc-article {
    max-width: 100%;
  }

  .atoc-nav {
    max-height: 20rem;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .atoc-section {
    padding-inline: 1rem;
  }

  .atoc-body {
    font-size: 0.96875rem;
  }

  .atoc-code-block pre {
    padding: 0.875rem;
    font-size: 0.8125rem;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .atoc-anchor,
  .atoc-copy-btn,
  .atoc-toc-chevron,
  .atoc-link {
    transition: none;
  }
}
```

## Auto-TOC, Scroll-Spy & Code Copy Controller (`frontend/assets/js/article-toc.js`)

```javascript
/**
 * Long-Form Article Auto-TOC, Scroll-Spy, Reading-Time & Code Copy Controller.
 * Scans headings in [data-atoc-body], assigns unique slugs, renders the TOC,
 * tracks active sections via IntersectionObserver, computes reading time,
 * and enhances every <pre><code> block with a one-click copy button.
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

  function prefersReducedMotion() {
    return (
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function initArticleInstance(root) {
    if (root.dataset.atocInitialized === 'true') return;
    root.dataset.atocInitialized = 'true';

    const bodyEl = root.querySelector('[data-atoc-body]');
    const tocListEl = root.querySelector('[data-atoc-list]');
    const tocDetailsEl = root.querySelector('[data-atoc-details]');
    const sidebarEl = root.querySelector('[data-atoc-sidebar]');
    const readingTimeEl = root.querySelector('[data-atoc-reading-time]');
    const liveRegion = root.querySelector('[data-atoc-live]');

    if (!bodyEl) return;

    const wpmRaw = Number.parseInt(root.dataset.atocWpm || '220', 10);
    const wpm = Number.isFinite(wpmRaw) && wpmRaw > 0 ? wpmRaw : 220;
    const headingSelector = (root.dataset.atocHeadings || 'h2, h3').trim();
    const copyLabel = (root.dataset.atocCopyLabel || 'Copy').trim();

    // 1. Reading-Time Estimator
    if (readingTimeEl) {
      const words = (bodyEl.textContent || '')
        .trim()
        .split(/\s+/)
        .filter(Boolean).length;
      const minutes = Math.max(1, Math.ceil(words / wpm));
      readingTimeEl.textContent = `${minutes} min read`;
    }

    // 2. Enhance <pre><code> Blocks with Language Badge & One-Click Copy Button
    const preBlocks = Array.from(bodyEl.querySelectorAll('pre'));
    preBlocks.forEach((pre) => {
      if (pre.closest('.atoc-code-block')) return;
      const codeEl = pre.querySelector('code');
      if (!codeEl) return;

      const langFromAttr = pre.dataset.lang || codeEl.dataset.lang || '';
      const langFromClass =
        (codeEl.className.match(/language-([a-z0-9-]+)/i) || [])[1] || '';
      const langLabel = (langFromAttr || langFromClass || 'code').toLowerCase();

      const wrapper = document.createElement('div');
      wrapper.className = 'atoc-code-block';

      const header = document.createElement('div');
      header.className = 'atoc-code-header';

      const langSpan = document.createElement('span');
      langSpan.className = 'atoc-code-lang';
      langSpan.textContent = langLabel;

      const copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'atoc-copy-btn';
      copyBtn.textContent = copyLabel;
      copyBtn.setAttribute('aria-label', `Copy ${langLabel} code snippet`);

      let resetTimer = null;
      copyBtn.addEventListener('click', async () => {
        try {
          const copied = await copyToClipboard(codeEl.textContent || '');
          if (!copied) return;

          copyBtn.classList.add('is-copied');
          copyBtn.textContent = 'Copied!';
          if (liveRegion) {
            liveRegion.textContent = `${langLabel} code snippet copied to clipboard.`;
          }

          window.clearTimeout(resetTimer);
          resetTimer = window.setTimeout(() => {
            copyBtn.classList.remove('is-copied');
            copyBtn.textContent = copyLabel;
          }, 1800);
        } catch {
          if (liveRegion) {
            liveRegion.textContent = 'Unable to copy code snippet.';
          }
        }
      });

      header.appendChild(langSpan);
      header.appendChild(copyBtn);

      pre.parentNode.insertBefore(wrapper, pre);
      wrapper.appendChild(header);
      wrapper.appendChild(pre);
    });

    // 3. Auto-Generate Table of Contents & Section Anchor Links
    const headings = Array.from(bodyEl.querySelectorAll(headingSelector));
    if (!headings.length || !tocListEl) {
      if (sidebarEl) sidebarEl.hidden = true;
      return;
    }

    const usedSlugs = new Set();
    const tocLinks = new Map();

    tocListEl.innerHTML = '';

    headings.forEach((heading) => {
      const rawText = heading.textContent.trim();
      if (!rawText) return;

      let id = heading.id ? heading.id.trim() : slugify(rawText);
      if (usedSlugs.has(id)) {
        let suffix = 2;
        while (usedSlugs.has(`${id}-${suffix}`)) {
          suffix += 1;
        }
        id = `${id}-${suffix}`;
      }
      usedSlugs.add(id);
      heading.id = id;

      // Append accessible anchor link if not already present
      if (!heading.querySelector('.atoc-anchor')) {
        const anchor = document.createElement('a');
        anchor.className = 'atoc-anchor';
        anchor.href = `#${id}`;
        anchor.textContent = '#';
        anchor.setAttribute('aria-label', `Link to section: ${rawText}`);
        heading.appendChild(anchor);
      }

      const li = document.createElement('li');
      const link = document.createElement('a');
      link.href = `#${id}`;
      link.textContent = rawText;
      link.className =
        heading.tagName.toLowerCase() === 'h3'
          ? 'atoc-link atoc-link--sub'
          : 'atoc-link';

      link.addEventListener('click', (event) => {
        const target = document.getElementById(id);
        if (!target) return;
        event.preventDefault();
        target.scrollIntoView({
          behavior: prefersReducedMotion() ? 'auto' : 'smooth',
          block: 'start'
        });
        if (typeof window.history.replaceState === 'function') {
          window.history.replaceState(null, '', `#${id}`);
        }
        // Collapse mobile TOC dropdown after selection
        if (tocDetailsEl && window.innerWidth <= 1024) {
          tocDetailsEl.open = false;
        }
      });

      li.appendChild(link);
      tocListEl.appendChild(li);
      tocLinks.set(id, link);
    });

    // 4. Responsive <details> default state (open on desktop, collapsed on mobile/tablet)
    if (tocDetailsEl) {
      tocDetailsEl.open = window.innerWidth > 1024;
    }

    // 5. IntersectionObserver Scroll-Spy
    function setActiveLink(activeId) {
      tocLinks.forEach((link, id) => {
        const isActive = id === activeId;
        link.classList.toggle('is-active', isActive);
        if (isActive) {
          link.setAttribute('aria-current', 'location');
        } else {
          link.removeAttribute('aria-current');
        }
      });
    }

    if (headings[0]) {
      setActiveLink(headings[0].id);
    }

    if (typeof window.IntersectionObserver === 'function') {
      const observer = new window.IntersectionObserver(
        (entries) => {
          const visible = entries
            .filter((entry) => entry.isIntersecting)
            .sort(
              (a, b) => a.boundingClientRect.top - b.boundingClientRect.top
            );

          if (visible.length > 0) {
            setActiveLink(visible[0].target.id);
          }
        },
        {
          rootMargin: '-88px 0px -65% 0px',
          threshold: 0
        }
      );

      headings.forEach((heading) => observer.observe(heading));
    }
  }

  function initArticleToc() {
    document.querySelectorAll('[data-atoc-root]').forEach(initArticleInstance);
  }

  window.initArticleToc = initArticleToc;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initArticleToc);
  } else {
    initArticleToc();
  }
})();
```

## Long-Form Article & TOC Partial (`frontend/partials/article-toc.html`)

```html
<!--
  Configurable attributes on [data-atoc-root]:
  - data-atoc-wpm: reading speed in words per minute (default "220")
  - data-atoc-headings: CSS selector for TOC headings (default "h2, h3")
  - data-atoc-copy-label: button label on code blocks (default "Copy")
-->
<section
  class="atoc-section"
  data-atoc-root
  data-atoc-wpm="220"
  data-atoc-headings="h2, h3"
  data-atoc-copy-label="Copy"
  aria-labelledby="atoc-article-title"
>
  <div class="atoc-container">
    <div class="atoc-layout">
      <!-- Primary Editorial / Documentation Content -->
      <article class="atoc-article">
        <header class="atoc-article-header">
          <span class="atoc-eyebrow">Architecture Guide</span>
          <h1 id="atoc-article-title" class="atoc-title">
            Designing Token-Driven Zero-Dependency Components
          </h1>
          <p class="atoc-lead">
            How centralized CSS custom properties, semantic HTML5 landmarks, and modular
            Vanilla JavaScript controllers deliver fast, accessible interfaces at scale.
          </p>

          <div class="atoc-meta">
            <span class="atoc-meta-item">
              <svg class="atoc-meta-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect>
                <line x1="16" y1="2" x2="16" y2="6"></line>
                <line x1="8" y1="2" x2="8" y2="6"></line>
                <line x1="3" y1="10" x2="21" y2="10"></line>
              </svg>
              <time datetime="2026-11-26">November 26, 2026</time>
            </span>

            <span class="atoc-meta-item">
              <svg class="atoc-meta-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="10"></circle>
                <polyline points="12 6 12 12 16 14"></polyline>
              </svg>
              <span data-atoc-reading-time>2 min read</span>
            </span>
          </div>
        </header>

        <div class="atoc-body" data-atoc-body>
          <h2>Why Blueprints Beat Greenfield Generation</h2>
          <p>
            Regenerating navigation bars, modals, and form validators from scratch on every
            project introduces subtle regressions in keyboard focus management, contrast ratios,
            and responsive breakpoints. A curated vault of pre-verified blueprints eliminates
            boilerplate drift while keeping output lean.
          </p>

          <h3>Centralized Design Tokens</h3>
          <p>
            By referencing shared <code>:root</code> custom properties such as
            <code>--bg</code>, <code>--card-bg</code>, and <code>--primary</code>, every
            component inherits dark and light theme changes automatically without duplicate
            stylesheet overrides.
          </p>

          <pre data-lang="css"><code>:root {
  --primary: #8b5cf6;
  --accent: #06b6d4;
  --border-focus: #a78bfa;
}</code></pre>

          <h2>Progressive Enhancement and Accessibility</h2>
          <p>
            Start with native HTML5 semantics—using <code>&lt;article&gt;</code>,
            <code>&lt;nav&gt;</code>, <code>&lt;details&gt;</code>, and <code>&lt;dialog&gt;</code>—before
            layering JavaScript enhancements. This guarantees readable content and logical
            keyboard order even on constrained devices.
          </p>

          <blockquote>
            <p>
              Accessible components are not an afterthought; baking ARIA states and focus
              restoration into reusable blueprints makes every downstream application compliant by default.
            </p>
          </blockquote>

          <h3>Scroll-Spy and Keyboard Navigation</h3>
          <p>
            Using <code>IntersectionObserver</code> instead of raw scroll event listeners keeps
            main-thread overhead near zero while accurately updating <code>aria-current="location"</code>
            as readers move through long-form documentation.
          </p>

          <pre data-lang="javascript"><code>const observer = new IntersectionObserver(onIntersect, {
  rootMargin: '-88px 0px -65% 0px',
  threshold: 0
});</code></pre>

          <h2>Production Deployment Checklist</h2>
          <ul>
            <li>Verify all heading levels follow a logical hierarchy without skipping levels.</li>
            <li>Confirm code blocks scroll horizontally inside their container without causing page overflow.</li>
            <li>Test keyboard navigation and <code>prefers-reduced-motion</code> behavior across viewports.</li>
          </ul>
        </div>
      </article>

      <!-- Sticky Desktop TOC / Collapsible Mobile Dropdown -->
      <aside class="atoc-sidebar" data-atoc-sidebar aria-label="Article table of contents">
        <details class="atoc-toc-details" data-atoc-details open>
          <summary class="atoc-toc-summary">
            <span>On this page</span>
            <svg
              class="atoc-toc-chevron"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="2.2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <polyline points="6 9 12 15 18 9"></polyline>
            </svg>
          </summary>

          <nav class="atoc-nav" aria-label="Table of contents">
            <ul class="atoc-list" data-atoc-list></ul>
          </nav>
        </details>
      </aside>
    </div>

    <span class="atoc-sr-only" role="status" aria-live="polite" data-atoc-live></span>
  </div>
</section>
```

## Integration & Adaptation Checklist

* **`words_per_minute` Slot:** Adjust `data-atoc-wpm` on `[data-atoc-root]` (default `"220"`, or lower to `"180"` for dense technical docs) to calibrate the automatic reading-time badge.
* **`toc_heading_levels` Slot:** Set `data-atoc-headings` to `"h2"` for a flat high-level outline or `"h2, h3"` for nested sub-headings; the controller automatically deduplicates heading slugs and injects `#` section links.
* **`sticky_top_offset` Slot:** Override `--atoc-sticky-top` in `article-toc.css` (default `5rem`) to match your sticky header height so both the TOC sidebar and scrolled headings dock cleanly underneath it.
* **`code_copy_label` Slot:** Change `data-atoc-copy-label` (default `"Copy"`) to localize the code block button, and tag each `<pre>` with `data-lang="html|css|js|php|sql"` (or `class="language-..."` on `<code>`) for the language badge.
* **`mobile_toc_summary` Slot:** Update the `<span>On this page</span>` text inside `.atoc-toc-summary`; on viewports `<= 1024px`, the `<details>` dropdown starts collapsed above the article and closes automatically when a section link is clicked.
* **Dynamic Injection Hook:** If article markdown/HTML is rendered asynchronously into `[data-atoc-body]`, call `window.initArticleToc()` immediately after DOM insertion.
