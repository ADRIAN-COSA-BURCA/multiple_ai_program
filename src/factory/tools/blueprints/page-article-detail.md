---
id: page-article-detail
name: Article Detail Page (Blog, Case Study & Changelog)
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [brand_name, article_category, article_title, article_subtitle, author_name, author_role, author_initials, publish_date, prev_article_href, next_article_href]
tags: [article-page, blog-post, case-study, changelog, reading-time, code-copy, callouts, share-bar, accessibility, static-page]
priority: 73
---

# Article Detail Page (Blog, Case Study & Changelog)

A production-grade, zero-dependency long-form `<main>` page designed to sit cleanly between `ui-static-header-footer` landmarks for blog posts, case studies, and release changelogs. It pairs an optimal `68ch` reading measure with breadcrumb navigation, an author byline with automatic initials fallback, auto-calculated reading time, copyable heading anchors, semantic callout boxes (`.pad-callout--info`, `--tip`, `--warning`), keyboard-scrollable tables, one-click code copy buttons, a share bar with `navigator.share` fallback, and Previous/Next article cards.

## Article Detail Styles (`frontend/assets/css/page-article-detail.css`)

```css
/* ==========================================================================
   Article Detail Page (.pad-*)
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic callout & status colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --pad-max-width: 52rem;
  --pad-measure: 68ch;
  --pad-ease: cubic-bezier(0.22, 1, 0.36, 1);

  --pad-info-text: #93c5fd;
  --pad-info-bg: rgba(59, 130, 246, 0.12);
  --pad-info-border: rgba(59, 130, 246, 0.4);

  --pad-tip-text: #6ee7b7;
  --pad-tip-bg: rgba(16, 185, 129, 0.12);
  --pad-tip-border: rgba(16, 185, 129, 0.4);

  --pad-warn-text: #fde68a;
  --pad-warn-bg: rgba(245, 158, 11, 0.12);
  --pad-warn-border: rgba(245, 158, 11, 0.4);
}

[data-theme="light"] {
  --pad-info-text: #1d4ed8;
  --pad-info-bg: rgba(37, 99, 235, 0.08);
  --pad-info-border: rgba(37, 99, 235, 0.32);

  --pad-tip-text: #047857;
  --pad-tip-bg: rgba(5, 150, 105, 0.08);
  --pad-tip-border: rgba(5, 150, 105, 0.32);

  --pad-warn-text: #92400e;
  --pad-warn-bg: rgba(217, 119, 6, 0.08);
  --pad-warn-border: rgba(217, 119, 6, 0.34);
}

.pad-main {
  position: relative;
  width: 100%;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.pad-container {
  width: 100%;
  max-width: var(--pad-max-width);
  margin-inline: auto;
  padding-inline: 1.5rem;
  box-sizing: border-box;
}

.pad-article {
  padding-block: clamp(2.75rem, 5.5vw, 4.75rem) clamp(4rem, 7vw, 6rem);
}

/* ==========================================================================
   1. Breadcrumbs & Article Header
   ========================================================================== */

.pad-breadcrumb {
  margin-bottom: 1.5rem;
}

.pad-breadcrumb-list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4375rem;
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: 0.875rem;
  color: var(--text-subtle);
}

.pad-breadcrumb-link {
  color: var(--text-muted);
  text-decoration: none;
  transition: color 160ms ease;
}

.pad-breadcrumb-link:hover {
  color: var(--text);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.pad-breadcrumb-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.pad-breadcrumb-sep {
  color: var(--text-subtle);
  user-select: none;
}

.pad-header {
  padding-bottom: 2rem;
  margin-bottom: 2.25rem;
  border-bottom: 1px solid var(--border);
}

.pad-category-pill {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.8125rem;
  margin-bottom: 1rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 14%, var(--surface));
  border: 1px solid color-mix(in srgb, var(--accent) 40%, var(--border));
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.pad-title {
  margin: 0 0 1rem;
  font-size: clamp(2rem, 4.2vw, 3.125rem);
  font-weight: 800;
  line-height: 1.14;
  letter-spacing: -0.025em;
  color: var(--text);
}

.pad-subtitle {
  margin: 0 0 1.75rem;
  font-size: clamp(1.0625rem, 1.6vw, 1.25rem);
  line-height: 1.6;
  color: var(--text-muted);
}

/* Author Byline & Reading Time */
.pad-byline {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem 1.5rem;
}

.pad-author {
  display: flex;
  align-items: center;
  gap: 0.875rem;
}

.pad-avatar {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.875rem;
  height: 2.875rem;
  border-radius: 9999px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  color: #ffffff;
  font-size: 0.9375rem;
  font-weight: 800;
  overflow: hidden;
  flex-shrink: 0;
  box-shadow: var(--shadow-sm);
}

.pad-avatar-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.pad-avatar-img[hidden] {
  display: none;
}

.pad-author-name {
  display: block;
  font-size: 0.9375rem;
  font-weight: 700;
  color: var(--text);
  line-height: 1.3;
}

.pad-author-role {
  display: block;
  font-size: 0.8125rem;
  color: var(--text-subtle);
  line-height: 1.35;
}

.pad-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1.125rem;
  font-size: 0.875rem;
  color: var(--text-subtle);
}

.pad-meta-item {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
}

/* ==========================================================================
   2. Rich Prose Typography (68ch Optimal Measure)
   ========================================================================== */

.pad-prose {
  max-width: var(--pad-measure);
  font-size: 1.0625rem;
  line-height: 1.78;
  color: var(--text-muted);
}

.pad-prose > :first-child {
  margin-top: 0;
}

.pad-prose h2,
.pad-prose h3 {
  position: relative;
  color: var(--text);
  font-weight: 800;
  letter-spacing: -0.015em;
  scroll-margin-top: 5.5rem;
}

.pad-prose h2 {
  margin: 2.75rem 0 1rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--border);
  font-size: clamp(1.4375rem, 2.5vw, 1.875rem);
  line-height: 1.24;
}

.pad-prose h3 {
  margin: 2rem 0 0.75rem;
  font-size: clamp(1.1875rem, 1.9vw, 1.375rem);
  line-height: 1.35;
}

.pad-prose p {
  margin: 0 0 1.375rem;
}

.pad-prose ul,
.pad-prose ol {
  margin: 0 0 1.5rem;
  padding-left: 1.5rem;
}

.pad-prose li {
  margin-bottom: 0.5rem;
}

.pad-prose a {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.pad-prose a:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

/* Injected Heading Anchor Copy Button */
.pad-heading-anchor {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-left: 0.5rem;
  padding: 0.125rem 0.375rem;
  border-radius: 0.375rem;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-subtle);
  font-family: inherit;
  font-size: 0.875em;
  font-weight: 700;
  cursor: pointer;
  opacity: 0.45;
  vertical-align: middle;
  transition: opacity 160ms ease, color 160ms ease, background-color 160ms ease;
}

.pad-prose h2:hover .pad-heading-anchor,
.pad-prose h3:hover .pad-heading-anchor,
.pad-heading-anchor:focus-visible {
  opacity: 1;
  color: var(--primary);
  background-color: var(--surface);
}

.pad-heading-anchor:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

/* Pull-Quotes */
.pad-prose blockquote {
  margin: 2rem 0;
  padding: 1.25rem 1.5rem;
  border-left: 4px solid var(--primary);
  border-radius: 0 1rem 1rem 0;
  background-color: var(--card-bg);
  border-top: 1px solid var(--glass-border);
  border-right: 1px solid var(--glass-border);
  border-bottom: 1px solid var(--glass-border);
  color: var(--text);
  font-size: 1.125rem;
  line-height: 1.65;
  box-shadow: var(--shadow-sm);
}

.pad-prose blockquote > :last-child {
  margin-bottom: 0;
}

.pad-prose blockquote cite {
  display: block;
  margin-top: 0.75rem;
  font-size: 0.875rem;
  font-style: normal;
  font-weight: 600;
  color: var(--text-subtle);
}

/* Responsive Figures */
.pad-figure {
  margin: 2rem 0;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  overflow: hidden;
}

.pad-figure-media {
  display: block;
  width: 100%;
  height: auto;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  background-color: var(--surface);
}

.pad-figcaption {
  padding: 0.875rem 1.125rem;
  background-color: var(--surface);
  border-top: 1px solid var(--border);
  font-size: 0.875rem;
  line-height: 1.5;
  color: var(--text-subtle);
}

/* Scrollable Data Tables */
.pad-table-wrap {
  width: 100%;
  margin: 1.75rem 0;
  overflow-x: auto;
  border-radius: 0.875rem;
  border: 1px solid var(--border);
  background-color: var(--card-bg);
  box-shadow: var(--shadow-sm);
}

.pad-table-wrap:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pad-table {
  width: 100%;
  min-width: 30rem;
  border-collapse: collapse;
  font-size: 0.9375rem;
  text-align: left;
}

.pad-table th,
.pad-table td {
  padding: 0.875rem 1rem;
  border-bottom: 1px solid var(--border);
}

.pad-table thead th {
  background-color: var(--surface);
  color: var(--text);
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}

.pad-table tbody tr:last-child td {
  border-bottom: none;
}

/* Semantic Callout Boxes */
.pad-callout {
  margin: 1.75rem 0;
  padding: 1.125rem 1.25rem;
  border-radius: 0.875rem;
  border: 1px solid var(--border);
  font-size: 0.9375rem;
  line-height: 1.6;
}

.pad-callout-title {
  margin: 0 0 0.375rem;
  font-size: 0.875rem;
  font-weight: 800;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}

.pad-callout p {
  margin: 0;
  color: var(--text);
}

.pad-callout--info {
  background-color: var(--pad-info-bg);
  border-color: var(--pad-info-border);
}

.pad-callout--info .pad-callout-title {
  color: var(--pad-info-text);
}

.pad-callout--tip {
  background-color: var(--pad-tip-bg);
  border-color: var(--pad-tip-border);
}

.pad-callout--tip .pad-callout-title {
  color: var(--pad-tip-text);
}

.pad-callout--warning {
  background-color: var(--pad-warn-bg);
  border-color: var(--pad-warn-border);
}

.pad-callout--warning .pad-callout-title {
  color: var(--pad-warn-text);
}

/* Inline Code & Enhanced Code Blocks */
.pad-prose :not(pre) > code {
  padding: 0.125rem 0.375rem;
  border-radius: 0.375rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.875em;
}

.pad-code-block {
  margin: 1.75rem 0;
  border-radius: 0.875rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  max-width: 100%;
}

.pad-code-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.5rem 0.875rem;
  background-color: var(--card-bg);
  border-bottom: 1px solid var(--border);
}

.pad-code-lang {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--text-subtle);
}

.pad-copy-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 1.875rem;
  padding: 0.25rem 0.75rem;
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

.pad-copy-btn:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  color: var(--text);
}

.pad-copy-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pad-copy-btn.is-copied {
  background-color: var(--pad-tip-bg);
  border-color: var(--pad-tip-border);
  color: var(--pad-tip-text);
}

.pad-code-block pre {
  margin: 0;
  padding: 1rem 1.125rem;
  overflow-x: auto;
  max-width: 100%;
  box-sizing: border-box;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.875rem;
  line-height: 1.65;
  color: var(--text);
}

.pad-code-block pre code {
  background: transparent;
  border: none;
  padding: 0;
  font-size: inherit;
  color: inherit;
}

/* ==========================================================================
   3. Share Bar & Previous / Next Article Navigation
   ========================================================================== */

.pad-footer {
  max-width: var(--pad-measure);
  margin-top: 3rem;
  padding-top: 2rem;
  border-top: 1px solid var(--border);
}

.pad-share-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.125rem 1.25rem;
  margin-bottom: 2rem;
  border-radius: 1rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
}

.pad-share-label {
  font-size: 0.9375rem;
  font-weight: 700;
  color: var(--text);
}

.pad-share-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.625rem;
}

.pad-share-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.4375rem;
  min-height: 2.375rem;
  padding: 0.4375rem 1rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: var(--card-bg);
  color: var(--text);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.pad-share-btn:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

.pad-share-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pad-share-btn--primary {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.pad-share-btn--primary:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

.pad-share-btn.is-copied {
  background-color: var(--pad-tip-bg);
  border-color: var(--pad-tip-border);
  color: var(--pad-tip-text);
}

.pad-share-btn[hidden] {
  display: none;
}

/* Previous / Next Navigation Cards */
.pad-pager {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.25rem;
}

.pad-pager-card {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  padding: 1.25rem;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  text-decoration: none;
  transition: transform 180ms var(--pad-ease), border-color 180ms ease, box-shadow 180ms ease;
}

.pad-pager-card--next {
  text-align: right;
}

.pad-pager-card:hover {
  transform: translateY(-2px);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-md);
}

.pad-pager-card:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pad-pager-dir {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--accent);
}

.pad-pager-title {
  font-size: 1rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.pad-sr-only {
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

/* Mobile Breakpoint (<= 640px) */
@media (max-width: 640px) {
  .pad-container {
    padding-inline: 1rem;
  }

  .pad-prose {
    font-size: 1rem;
  }

  .pad-pager {
    grid-template-columns: 1fr;
  }

  .pad-pager-card--next {
    text-align: left;
  }

  .pad-share-actions {
    width: 100%;
  }

  .pad-share-btn {
    flex: 1 1 auto;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .pad-breadcrumb-link,
  .pad-heading-anchor,
  .pad-copy-btn,
  .pad-share-btn,
  .pad-pager-card {
    transition: none;
  }

  .pad-pager-card:hover {
    transform: none;
  }
}
```

## Article Detail Controller (`frontend/assets/js/page-article-detail.js`)

```js
/**
 * Article Detail Page Controller (window.PageArticleDetail).
 * Computes reading time from word count, binds author avatar fallbacks,
 * injects copyable heading anchor links, enhances <pre><code> blocks with
 * one-click Copy Code buttons, and manages the Share bar (Copy Link + Web Share API).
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

  function initArticleInstance(root) {
    if (!root || root.dataset.padInitialized === 'true') return;
    root.dataset.padInitialized = 'true';

    const proseEl = root.querySelector('[data-pad-prose]');
    const readingTimeEl = root.querySelector('[data-pad-reading-time]');
    const liveRegion = root.querySelector('[data-pad-live]');

    const announce = (msg) => {
      if (liveRegion) liveRegion.textContent = msg;
    };

    // 1. Author avatar initials fallback
    root.querySelectorAll('[data-pad-avatar-img]').forEach((img) => {
      const hideBroken = () => {
        img.hidden = true;
      };
      const src = (img.getAttribute('src') || '').trim();
      if (!src || src.includes('{{') || (img.complete && img.naturalWidth === 0)) {
        hideBroken();
        return;
      }
      img.addEventListener('error', hideBroken, { once: true });
    });

    // 2. Auto-calculated reading time
    if (proseEl && readingTimeEl) {
      const wpmRaw = Number.parseInt(root.dataset.padWpm || '220', 10);
      const wpm = Number.isFinite(wpmRaw) && wpmRaw > 0 ? wpmRaw : 220;
      const words = (proseEl.textContent || '')
        .trim()
        .split(/\s+/)
        .filter(Boolean).length;
      const minutes = Math.max(1, Math.ceil(words / wpm));
      readingTimeEl.textContent = `${minutes} min read`;
    }

    // 3. Heading anchor copy links
    if (proseEl) {
      const usedSlugs = new Set();
      proseEl.querySelectorAll('h2, h3').forEach((heading) => {
        const text = heading.textContent.trim();
        if (!text) return;

        let id = heading.id ? heading.id.trim() : slugify(text);
        if (usedSlugs.has(id)) {
          let counter = 2;
          while (usedSlugs.has(`${id}-${counter}`)) counter += 1;
          id = `${id}-${counter}`;
        }
        usedSlugs.add(id);
        heading.id = id;

        if (!heading.querySelector('.pad-heading-anchor')) {
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'pad-heading-anchor';
          btn.textContent = '#';
          btn.setAttribute('aria-label', `Copy link to section: ${text}`);
          btn.addEventListener('click', async () => {
            const url = new URL(window.location.href);
            url.hash = id;
            try {
              const copied = await copyToClipboard(url.toString());
              if (copied) {
                announce(`Link to "${text}" copied to clipboard.`);
              }
            } catch {
              announce('Unable to copy section link.');
            }
          });
          heading.appendChild(btn);
        }
      });

      // 4. Enhance <pre><code> blocks with language badge & one-click Copy Code button
      proseEl.querySelectorAll('pre').forEach((pre) => {
        if (pre.closest('.pad-code-block')) return;
        const codeEl = pre.querySelector('code');
        if (!codeEl) return;

        const langFromAttr = pre.dataset.lang || codeEl.dataset.lang || '';
        const langFromClass =
          (codeEl.className.match(/language-([a-z0-9-]+)/i) || [])[1] || '';
        const lang = (langFromAttr || langFromClass || 'code').toLowerCase();

        const wrapper = document.createElement('div');
        wrapper.className = 'pad-code-block';

        const header = document.createElement('div');
        header.className = 'pad-code-header';

        const langSpan = document.createElement('span');
        langSpan.className = 'pad-code-lang';
        langSpan.textContent = lang;

        const copyBtn = document.createElement('button');
        copyBtn.type = 'button';
        copyBtn.className = 'pad-copy-btn';
        copyBtn.textContent = 'Copy Code';
        copyBtn.setAttribute('aria-label', `Copy ${lang} code snippet`);

        let resetTimer = null;
        copyBtn.addEventListener('click', async () => {
          try {
            const copied = await copyToClipboard(codeEl.textContent || '');
            if (!copied) return;
            copyBtn.classList.add('is-copied');
            copyBtn.textContent = 'Copied!';
            announce(`${lang} code snippet copied to clipboard.`);

            window.clearTimeout(resetTimer);
            resetTimer = window.setTimeout(() => {
              copyBtn.classList.remove('is-copied');
              copyBtn.textContent = 'Copy Code';
            }, 1800);
          } catch {
            announce('Unable to copy code snippet.');
          }
        });

        header.appendChild(langSpan);
        header.appendChild(copyBtn);

        pre.parentNode.insertBefore(wrapper, pre);
        wrapper.appendChild(header);
        wrapper.appendChild(pre);
      });
    }

    // 5. Share Bar (Copy Link + Native navigator.share)
    const copyLinkBtn = root.querySelector('[data-pad-copy-link]');
    const nativeShareBtn = root.querySelector('[data-pad-native-share]');

    if (copyLinkBtn) {
      const defaultLabel = copyLinkBtn.textContent.trim();
      let resetTimer = null;

      copyLinkBtn.addEventListener('click', async () => {
        try {
          const copied = await copyToClipboard(window.location.href);
          if (!copied) return;
          copyLinkBtn.classList.add('is-copied');
          copyLinkBtn.textContent = 'Link Copied!';
          announce('Article link copied to clipboard.');

          window.clearTimeout(resetTimer);
          resetTimer = window.setTimeout(() => {
            copyLinkBtn.classList.remove('is-copied');
            copyLinkBtn.textContent = defaultLabel;
          }, 1800);
        } catch {
          announce('Unable to copy article link.');
        }
      });
    }

    if (nativeShareBtn && typeof navigator.share === 'function') {
      nativeShareBtn.hidden = false;
      nativeShareBtn.addEventListener('click', async () => {
        const titleEl = root.querySelector('.pad-title');
        try {
          await navigator.share({
            title: titleEl ? titleEl.textContent.trim() : document.title,
            url: window.location.href
          });
        } catch {
          // User cancelled share sheet
        }
      });
    }
  }

  function init() {
    document.querySelectorAll('[data-pad-root]').forEach(initArticleInstance);
  }

  window.PageArticleDetail = { init };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
```

## Article Detail Page Markup (`frontend/pages/article.html`)

```html
<!-- Designed to sit cleanly between ui-static-header-footer header and footer -->
<main id="main-content" class="pad-main" data-pad-root data-pad-wpm="220">
  <article class="pad-article" aria-labelledby="pad-article-title">
    <div class="pad-container">
      <!-- Breadcrumb Trail -->
      <nav class="pad-breadcrumb" aria-label="Breadcrumb">
        <ol class="pad-breadcrumb-list">
          <li><a href="/" class="pad-breadcrumb-link">Home</a></li>
          <li class="pad-breadcrumb-sep" aria-hidden="true">/</li>
          <li><a href="/blog.html" class="pad-breadcrumb-link">Articles</a></li>
          <li class="pad-breadcrumb-sep" aria-hidden="true">/</li>
          <li aria-current="page">{{ARTICLE_CATEGORY}}</li>
        </ol>
      </nav>

      <!-- Article Header -->
      <header class="pad-header">
        <span class="pad-category-pill">{{ARTICLE_CATEGORY}}</span>
        <h1 id="pad-article-title" class="pad-title">{{ARTICLE_TITLE}}</h1>
        <p class="pad-subtitle">{{ARTICLE_SUBTITLE}}</p>

        <div class="pad-byline">
          <div class="pad-author">
            <div class="pad-avatar">
              <span aria-hidden="true">{{AUTHOR_INITIALS}}</span>
              <img
                src="/assets/img/author-avatar.jpg"
                alt="Portrait of {{AUTHOR_NAME}}"
                class="pad-avatar-img"
                loading="lazy"
                data-pad-avatar-img
              />
            </div>
            <div>
              <span class="pad-author-name">{{AUTHOR_NAME}}</span>
              <span class="pad-author-role">{{AUTHOR_ROLE}}</span>
            </div>
          </div>

          <div class="pad-meta">
            <span class="pad-meta-item">
              <time datetime="{{PUBLISH_DATE_ISO}}">{{PUBLISH_DATE}}</time>
            </span>
            <span aria-hidden="true">&bull;</span>
            <span class="pad-meta-item" data-pad-reading-time>3 min read</span>
          </div>
        </div>
      </header>

      <!-- Rich Prose Body (68ch Optimal Measure) -->
      <div class="pad-prose" data-pad-prose>
        <p>
          Building maintainable web interfaces starts with a disciplined separation between design tokens, semantic HTML5 structure, and progressive JavaScript enhancements. At {{BRAND_NAME}}, every page blueprint is engineered to load fast without external framework overhead.
        </p>

        <div class="pad-callout pad-callout--info" role="note">
          <p class="pad-callout-title">Key Context</p>
          <p>
            This layout adapts seamlessly for long-form blog posts, customer case studies, and versioned product changelogs.
          </p>
        </div>

        <h2>Structuring Readable Long-Form Content</h2>
        <p>
          Keeping line lengths near <code>68ch</code> reduces eye fatigue across wide desktop monitors while preserving crisp scannability on mobile screens. Headings automatically receive copyable <code>#</code> anchor buttons so readers can link directly to any section.
        </p>

        <blockquote>
          <p>
            Good typography disappears into the reading experience—letting technical decisions, data, and narrative clarity take center stage.
          </p>
          <cite>&mdash; {{AUTHOR_NAME}}, {{BRAND_NAME}}</cite>
        </blockquote>

        <h3>Comparing Payload Budgets</h3>
        <div class="pad-table-wrap" tabindex="0" role="region" aria-label="Performance comparison table">
          <table class="pad-table">
            <thead>
              <tr>
                <th scope="col">Architecture</th>
                <th scope="col">JS Payload</th>
                <th scope="col">External Deps</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Zero-Dependency Blueprint</td>
                <td>&lt; 6 KB</td>
                <td>0</td>
              </tr>
              <tr>
                <td>Typical SPA Bundle</td>
                <td>180+ KB</td>
                <td>40+</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="pad-callout pad-callout--tip" role="note">
          <p class="pad-callout-title">Pro Tip</p>
          <p>
            Add <code>data-lang="css"</code> or <code>data-lang="js"</code> to any <code>&lt;pre&gt;</code> block to display a language badge alongside the one-click Copy Code button.
          </p>
        </div>

        <h2>Drop-In Code Snippet Example</h2>
        <pre data-lang="js"><code>window.addEventListener('DOMContentLoaded', () =&gt; {
  window.PageArticleDetail.init();
});</code></pre>

        <div class="pad-callout pad-callout--warning" role="note">
          <p class="pad-callout-title">Accessibility Reminder</p>
          <p>
            Always provide descriptive <code>alt</code> text on editorial images and concise <code>figcaption</code> context for charts or diagrams.
          </p>
        </div>

        <figure class="pad-figure">
          <img
            src="/assets/img/article-diagram.jpg"
            alt="Architecture diagram illustrating token-driven static page composition"
            class="pad-figure-media"
            width="1200"
            height="675"
            loading="lazy"
          />
          <figcaption class="pad-figcaption">
            Figure 1: Modular page composition sharing centralized Master CSS custom properties across dark and light modes.
          </figcaption>
        </figure>
      </div>

      <!-- Share Bar & Previous / Next Navigation -->
      <footer class="pad-footer">
        <div class="pad-share-bar">
          <span class="pad-share-label">Share this article</span>
          <div class="pad-share-actions">
            <button type="button" class="pad-share-btn" data-pad-copy-link>
              Copy Link
            </button>
            <button type="button" class="pad-share-btn pad-share-btn--primary" data-pad-native-share hidden>
              Share
            </button>
          </div>
        </div>

        <nav class="pad-pager" aria-label="Adjacent articles">
          <a href="{{PREV_ARTICLE_HREF}}" class="pad-pager-card">
            <span class="pad-pager-dir">&larr; Previous</span>
            <span class="pad-pager-title">{{PREV_ARTICLE_TITLE}}</span>
          </a>
          <a href="{{NEXT_ARTICLE_HREF}}" class="pad-pager-card pad-pager-card--next">
            <span class="pad-pager-dir">Next &rarr;</span>
            <span class="pad-pager-title">{{NEXT_ARTICLE_TITLE}}</span>
          </a>
        </nav>
      </footer>
    </div>

    <span class="pad-sr-only" role="status" aria-live="polite" data-pad-live></span>
  </article>
</main>
```

## Integration Notes

* **Shell Placement:** Mount `<main id="main-content" class="pad-main">` directly between `ui-static-header-footer` header and footer partials.
* **Placeholders:** Replace `{{BRAND_NAME}}`, `{{ARTICLE_CATEGORY}}`, `{{ARTICLE_TITLE}}`, `{{ARTICLE_SUBTITLE}}`, `{{AUTHOR_NAME}}`, `{{AUTHOR_ROLE}}`, `{{AUTHOR_INITIALS}}`, `{{PUBLISH_DATE}}`, `{{PUBLISH_DATE_ISO}}`, and Previous/Next links/titles.
* **Reading Speed & Code Blocks:** Adjust `data-pad-wpm` (default `"220"`) on `<main>` to tune reading-time estimation, and tag `<pre data-lang="...">` blocks for automatic Copy Code headers.
* **Dynamic Injection:** Call `window.PageArticleDetail.init()` if article HTML is rendered asynchronously into the DOM.
