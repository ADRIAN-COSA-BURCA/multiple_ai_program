---
id: page-about-team
name: About & Team Page
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [brand_name, founding_year, mission_headline, story_quote, story_quote_author, values_list, team_members, contact_href, careers_href]
tags: [about-page, team-grid, leadership, company-story, core-values, department-filter, avatar-fallback, accessibility, responsive, static-page]
priority: 77
---

# About & Team Page

A production-grade, zero-dependency About & Team `<main>` page designed to sit cleanly between `ui-static-header-footer` landmarks. It combines an editorial Mission & Story hero with a 2-column story/quote callout, collapsible cross-blueprint slots for `ui-stats-counter` and `ui-timeline-process`, a 3-column Core Values bento grid, a department-filterable Team Member grid with automatic initials avatar fallbacks, and a closing recruitment/partnership CTA card.

## About & Team Styles (`frontend/assets/css/page-about-team.css`)

```css
/* ==========================================================================
   About & Team Page (.pat-*)
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

:root {
  --pat-max-width: 75rem;
  --pat-ease: cubic-bezier(0.22, 1, 0.36, 1);
}

.pat-main {
  position: relative;
  width: 100%;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.pat-container {
  width: 100%;
  max-width: var(--pat-max-width);
  margin-inline: auto;
  padding-inline: 1.5rem;
  box-sizing: border-box;
}

.pat-section {
  padding-block: clamp(3rem, 6vw, 5.25rem);
}

/* Cross-Blueprint Drop-In Slots (Collapse cleanly when empty) */
.pat-slot:empty {
  display: none;
}

/* Shared Section Headings */
.pat-section-head {
  max-width: 44rem;
  margin-bottom: clamp(2rem, 4vw, 3rem);
}

.pat-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.3125rem 0.875rem;
  margin: 0 0 1rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 14%, var(--surface));
  border: 1px solid color-mix(in srgb, var(--accent) 38%, var(--border));
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.pat-heading {
  margin: 0 0 0.75rem;
  font-size: clamp(1.75rem, 3.2vw, 2.5rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.pat-lead {
  margin: 0;
  font-size: clamp(1rem, 1.5vw, 1.125rem);
  line-height: 1.65;
  color: var(--text-muted);
}

/* ==========================================================================
   1. Mission & Story Hero
   ========================================================================== */

.pat-hero {
  padding-block: clamp(3.5rem, 6.5vw, 5.75rem) clamp(2.5rem, 5vw, 4rem);
}

.pat-hero-head {
  max-width: 48rem;
  margin-bottom: clamp(2.25rem, 4.5vw, 3.5rem);
}

.pat-title {
  margin: 0 0 1rem;
  font-size: clamp(2.125rem, 4.4vw, 3.375rem);
  font-weight: 800;
  line-height: 1.12;
  letter-spacing: -0.03em;
  color: var(--text);
}

.pat-story-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: clamp(1.5rem, 3.5vw, 2.75rem);
  align-items: stretch;
}

.pat-story-copy {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 1.125rem;
  font-size: 1rem;
  line-height: 1.72;
  color: var(--text-muted);
}

.pat-story-copy p {
  margin: 0;
}

.pat-story-subtitle {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.pat-quote-card {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.5rem;
  padding: clamp(1.75rem, 3.5vw, 2.5rem);
  border-radius: 1.25rem;
  background:
    radial-gradient(
      circle at 90% 10%,
      color-mix(in srgb, var(--primary) 20%, transparent),
      transparent 60%
    ),
    var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.pat-quote-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--primary);
}

.pat-quote-text {
  margin: 0;
  font-size: clamp(1.125rem, 1.8vw, 1.3125rem);
  font-weight: 600;
  line-height: 1.55;
  color: var(--text);
}

.pat-quote-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding-top: 1.125rem;
  border-top: 1px solid var(--border);
  font-size: 0.875rem;
}

.pat-quote-author {
  font-weight: 700;
  color: var(--text);
}

.pat-quote-meta {
  color: var(--text-subtle);
  font-weight: 600;
}

/* ==========================================================================
   2. Core Values 3-Column Bento Grid
   ========================================================================== */

.pat-values-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.375rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.pat-value-card {
  display: flex;
  flex-direction: column;
  gap: 0.875rem;
  padding: 1.75rem;
  border-radius: 1.125rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  transition: transform 200ms var(--pat-ease), border-color 200ms ease, box-shadow 200ms ease;
}

.pat-value-card:hover {
  transform: translateY(-3px);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-lg);
}

.pat-value-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--accent);
}

.pat-value-title {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.pat-value-desc {
  margin: 0;
  font-size: 0.9375rem;
  line-height: 1.6;
  color: var(--text-muted);
}

/* ==========================================================================
   3. Leadership & Team Member Grid with Department Filters
   ========================================================================== */

.pat-team-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.pat-team-header .pat-section-head {
  margin-bottom: 0;
}

.pat-filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}

.pat-filter-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.375rem;
  padding: 0.4375rem 1rem;
  border-radius: 9999px;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.pat-filter-btn:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.pat-filter-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pat-filter-btn[aria-pressed="true"] {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.pat-team-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.5rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.pat-member-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.25rem;
  padding: 1.5rem;
  border-radius: 1.125rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  transition: transform 200ms var(--pat-ease), border-color 200ms ease, box-shadow 200ms ease;
}

.pat-member-card:hover {
  transform: translateY(-3px);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-lg);
}

.pat-member-card[hidden] {
  display: none;
}

.pat-member-top {
  display: flex;
  align-items: center;
  gap: 1rem;
}

/* Avatar with Automatic Initials Fallback */
.pat-avatar {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 3.75rem;
  height: 3.75rem;
  border-radius: 9999px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  color: #ffffff;
  font-size: 1.125rem;
  font-weight: 800;
  letter-spacing: 0.02em;
  overflow: hidden;
  flex-shrink: 0;
  box-shadow: var(--shadow-sm);
}

.pat-avatar-initials {
  line-height: 1;
  user-select: none;
}

.pat-avatar-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.pat-avatar-img[hidden] {
  display: none;
}

.pat-member-identity {
  min-width: 0;
}

.pat-member-name {
  margin: 0 0 0.3125rem;
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.3;
  color: var(--text);
}

.pat-role-pill {
  display: inline-flex;
  align-items: center;
  padding: 0.1875rem 0.625rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 600;
  line-height: 1.3;
}

.pat-member-bio {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.pat-member-socials {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
}

.pat-social-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.125rem;
  height: 2.125rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text-muted);
  text-decoration: none;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.pat-social-link:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  color: var(--text);
}

.pat-social-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

/* Empty Filter State */
.pat-empty {
  padding: 2.25rem 1.5rem;
  text-align: center;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px dashed var(--border);
  color: var(--text-muted);
}

.pat-empty[hidden] {
  display: none;
}

/* ==========================================================================
   4. Closing CTA Card
   ========================================================================== */

.pat-cta-section {
  padding-block: clamp(1.5rem, 3vw, 2.5rem) clamp(4rem, 7vw, 6rem);
}

.pat-cta-card {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem 2rem;
  padding: clamp(2rem, 4.5vw, 3.25rem);
  border-radius: 1.5rem;
  background:
    radial-gradient(
      ellipse 70% 80% at 100% 0%,
      color-mix(in srgb, var(--primary) 22%, transparent),
      transparent 65%
    ),
    var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.pat-cta-copy {
  max-width: 38rem;
}

.pat-cta-title {
  margin: 0 0 0.5rem;
  font-size: clamp(1.5rem, 2.8vw, 2.125rem);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.pat-cta-text {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.pat-cta-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  flex-shrink: 0;
}

.pat-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.75rem;
  padding: 0.625rem 1.375rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  font-family: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 160ms ease, border-color 160ms ease, transform 140ms ease, box-shadow 160ms ease;
}

.pat-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pat-btn--primary {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.pat-btn--primary:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}

.pat-btn--secondary {
  background-color: var(--surface);
  color: var(--text);
}

.pat-btn--secondary:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

.pat-sr-only {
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
  .pat-story-grid {
    grid-template-columns: 1fr;
  }

  .pat-values-grid,
  .pat-team-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .pat-container {
    padding-inline: 1rem;
  }

  .pat-values-grid,
  .pat-team-grid {
    grid-template-columns: 1fr;
  }

  .pat-cta-actions {
    width: 100%;
    flex-direction: column;
    align-items: stretch;
  }

  .pat-btn {
    width: 100%;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .pat-value-card,
  .pat-filter-btn,
  .pat-member-card,
  .pat-social-link,
  .pat-btn {
    transition: none;
  }

  .pat-value-card:hover,
  .pat-member-card:hover,
  .pat-btn--primary:hover {
    transform: none;
  }
}
```

## About & Team Controller (`frontend/assets/js/page-about-team.js`)

```js
/**
 * About & Team Page Controller (window.PageAboutTeam).
 * Handles automatic avatar initials fallback when images are missing or fail
 * to load, plus accessible department filtering with ARIA live announcements.
 */
(() => {
  'use strict';

  function bindAvatarFallbacks(root) {
    const imgs = root.querySelectorAll('[data-pat-avatar-img]');
    imgs.forEach((img) => {
      const hideBroken = () => {
        img.hidden = true;
      };

      const src = (img.getAttribute('src') || '').trim();
      if (!src || src.includes('{{')) {
        hideBroken();
        return;
      }

      if (img.complete && img.naturalWidth === 0) {
        hideBroken();
        return;
      }

      img.addEventListener('error', hideBroken, { once: true });
    });
  }

  function applyDepartmentFilter(root, department, announce = true) {
    const targetDept = (department || 'all').toLowerCase().trim();
    const filterBtns = Array.from(root.querySelectorAll('[data-pat-filter]'));
    const cards = Array.from(root.querySelectorAll('[data-pat-member]'));
    const emptyEl = root.querySelector('[data-pat-empty]');
    const liveRegion = root.querySelector('[data-pat-live]');

    if (!cards.length) return;

    let visibleCount = 0;
    cards.forEach((card) => {
      const memberDepts = (card.dataset.patDept || '')
        .toLowerCase()
        .split(/\s+/)
        .filter(Boolean);
      const matches = targetDept === 'all' || memberDepts.includes(targetDept);
      card.hidden = !matches;
      if (matches) visibleCount += 1;
    });

    filterBtns.forEach((btn) => {
      const btnDept = (btn.dataset.patFilter || 'all').toLowerCase().trim();
      btn.setAttribute('aria-pressed', String(btnDept === targetDept));
    });

    if (emptyEl) {
      emptyEl.hidden = visibleCount > 0;
    }

    if (announce && liveRegion) {
      liveRegion.textContent =
        targetDept === 'all'
          ? `Showing all ${visibleCount} team members.`
          : `Showing ${visibleCount} team members in ${targetDept}.`;
    }

    root.dispatchEvent(
      new CustomEvent('pat:filter', {
        bubbles: true,
        detail: { department: targetDept, visibleCount }
      })
    );
  }

  function initAboutInstance(root) {
    if (!root || root.dataset.patInitialized === 'true') return;
    root.dataset.patInitialized = 'true';

    bindAvatarFallbacks(root);

    const filterBtns = Array.from(root.querySelectorAll('[data-pat-filter]'));
    if (filterBtns.length) {
      filterBtns.forEach((btn) => {
        btn.addEventListener('click', () => {
          applyDepartmentFilter(root, btn.dataset.patFilter || 'all', true);
        });
      });
      applyDepartmentFilter(root, 'all', false);
    }
  }

  function init() {
    document.querySelectorAll('[data-pat-root]').forEach(initAboutInstance);
  }

  function filterBy(department) {
    document.querySelectorAll('[data-pat-root]').forEach((root) => {
      applyDepartmentFilter(root, department, true);
    });
  }

  window.PageAboutTeam = { init, filterBy };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
```

## About & Team Page Markup (`frontend/pages/about.html`)

```html
<!-- Designed to sit cleanly between ui-static-header-footer header and footer -->
<main id="main-content" class="pat-main" data-pat-root>
  <!-- 1. Editorial Mission & Story Hero -->
  <section class="pat-hero" aria-labelledby="pat-page-title">
    <div class="pat-container">
      <div class="pat-hero-head">
        <p class="pat-eyebrow">About {{BRAND_NAME}}</p>
        <h1 id="pat-page-title" class="pat-title">{{MISSION_HEADLINE}}</h1>
        <p class="pat-lead">
          Founded in {{FOUNDING_YEAR}}, {{BRAND_NAME}} builds reliable, human-centered digital products designed for clarity, speed, and long-term maintainability.
        </p>
      </div>

      <div class="pat-story-grid">
        <div class="pat-story-copy">
          <h2 class="pat-story-subtitle">Our Story</h2>
          <p>
            We started {{BRAND_NAME}} with a straightforward conviction: modern software should feel effortless to use and transparent to maintain. Too many teams lose months fighting brittle abstractions and inconsistent interfaces.
          </p>
          <p>
            Today, our engineers, designers, and strategists partner with ambitious organizations to ship accessible, resilient platforms—grounded in clean architecture and measurable outcomes.
          </p>
        </div>

        <figure class="pat-quote-card">
          <span class="pat-quote-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 21c3 0 7-1 7-8V5c0-1.25-.756-2.017-2-2H4c-1.25 0-2 .75-2 1.972V11c0 1.25.75 2 2 2 1 0 1 0 1 1v1c0 1-1 2-2 2s-1 .008-1 1.031V20c0 1 0 1 1 1z"></path>
              <path d="M15 21c3 0 7-1 7-8V5c0-1.25-.757-2.017-2-2h-4c-1.25 0-2 .75-2 1.972V11c0 1.25.75 2 2 2h.75c0 2.25.25 4-2.75 4v3c0 1 0 1 1 1z"></path>
            </svg>
          </span>
          <blockquote class="pat-quote-text">
            &ldquo;{{STORY_QUOTE}}&rdquo;
          </blockquote>
          <figcaption class="pat-quote-footer">
            <span class="pat-quote-author">{{STORY_QUOTE_AUTHOR}}</span>
            <span class="pat-quote-meta">Est. {{FOUNDING_YEAR}}</span>
          </figcaption>
        </figure>
      </div>
    </div>
  </section>

  <!-- Optional Cross-Blueprint Slot: Drop ui-stats-counter partial here -->
  <div class="pat-slot" data-stats-counter-slot></div>

  <!-- 2. Core Values Bento Grid -->
  <section class="pat-section" aria-labelledby="pat-values-heading">
    <div class="pat-container">
      <header class="pat-section-head">
        <p class="pat-eyebrow">What Guides Us</p>
        <h2 id="pat-values-heading" class="pat-heading">Our Core Values</h2>
        <p class="pat-lead">
          Every product decision and client engagement is anchored in three non-negotiable engineering principles.
        </p>
      </header>

      <ul class="pat-values-grid">
        <li class="pat-value-card">
          <span class="pat-value-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="10"></circle>
              <path d="M12 16v-4"></path>
              <path d="M12 8h.01"></path>
            </svg>
          </span>
          <h3 class="pat-value-title">Clarity Over Complexity</h3>
          <p class="pat-value-desc">
            We favor clean, readable systems and zero unnecessary dependencies so products stay fast and easy to evolve.
          </p>
        </li>

        <li class="pat-value-card">
          <span class="pat-value-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
            </svg>
          </span>
          <h3 class="pat-value-title">Accessible &amp; Secure by Default</h3>
          <p class="pat-value-desc">
            WCAG 2.1 AA usability, privacy-first defaults, and defensive engineering are built into every release from day one.
          </p>
        </li>

        <li class="pat-value-card">
          <span class="pat-value-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>
            </svg>
          </span>
          <h3 class="pat-value-title">Measurable Craft</h3>
          <p class="pat-value-desc">
            We measure success by real-world speed, reliability, and the tangible time we save the teams who rely on our work.
          </p>
        </li>
      </ul>
    </div>
  </section>

  <!-- Optional Cross-Blueprint Slot: Drop ui-timeline-process partial here -->
  <div class="pat-slot" data-timeline-slot></div>

  <!-- 3. Leadership & Team Member Grid -->
  <section class="pat-section" aria-labelledby="pat-team-heading">
    <div class="pat-container">
      <div class="pat-team-header">
        <header class="pat-section-head">
          <p class="pat-eyebrow">The People</p>
          <h2 id="pat-team-heading" class="pat-heading">Meet the Team</h2>
          <p class="pat-lead">
            A multidisciplinary group of builders dedicated to shipping thoughtful, dependable software.
          </p>
        </header>

        <div class="pat-filters" role="group" aria-label="Filter team members by department">
          <button type="button" class="pat-filter-btn" data-pat-filter="all" aria-pressed="true">
            All
          </button>
          <button type="button" class="pat-filter-btn" data-pat-filter="leadership" aria-pressed="false">
            Leadership
          </button>
          <button type="button" class="pat-filter-btn" data-pat-filter="engineering" aria-pressed="false">
            Engineering
          </button>
          <button type="button" class="pat-filter-btn" data-pat-filter="design" aria-pressed="false">
            Design
          </button>
        </div>
      </div>

      <ul class="pat-team-grid" aria-label="Team members">
        <li class="pat-member-card" data-pat-member data-pat-dept="leadership">
          <div>
            <div class="pat-member-top">
              <div class="pat-avatar">
                <span class="pat-avatar-initials" aria-hidden="true">EL</span>
                <img
                  src="/assets/img/team-elena.jpg"
                  alt="Portrait of Elena Lin"
                  class="pat-avatar-img"
                  loading="lazy"
                  data-pat-avatar-img
                />
              </div>
              <div class="pat-member-identity">
                <h3 class="pat-member-name">Elena Lin</h3>
                <span class="pat-role-pill">Co-Founder &amp; CEO</span>
              </div>
            </div>
            <p class="pat-member-bio">
              Leads company strategy and partner relationships with 12+ years scaling distributed product teams.
            </p>
          </div>
          <div class="pat-member-socials" aria-label="Elena Lin social links">
            <a href="https://linkedin.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="Elena Lin on LinkedIn">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
                <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77Z"/>
              </svg>
            </a>
            <a href="https://x.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="Elena Lin on X">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="currentColor" aria-hidden="true">
                <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>
              </svg>
            </a>
          </div>
        </li>

        <li class="pat-member-card" data-pat-member data-pat-dept="leadership engineering">
          <div>
            <div class="pat-member-top">
              <div class="pat-avatar">
                <span class="pat-avatar-initials" aria-hidden="true">DK</span>
                <img
                  src="/assets/img/team-david.jpg"
                  alt="Portrait of David Kim"
                  class="pat-avatar-img"
                  loading="lazy"
                  data-pat-avatar-img
                />
              </div>
              <div class="pat-member-identity">
                <h3 class="pat-member-name">David Kim</h3>
                <span class="pat-role-pill">CTO &amp; Principal Architect</span>
              </div>
            </div>
            <p class="pat-member-bio">
              Oversees platform architecture, security posture, and zero-dependency frontend performance standards.
            </p>
          </div>
          <div class="pat-member-socials" aria-label="David Kim social links">
            <a href="https://github.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="David Kim on GitHub">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
                <path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.15-1.11-1.46-1.11-1.46-.91-.62.07-.61.07-.61 1 .07 1.53 1.03 1.53 1.03.9 1.52 2.34 1.08 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.64 0 0 .84-.27 2.75 1.02A9.56 9.56 0 0 1 12 6.84c.85 0 1.71.11 2.51.33 1.91-1.29 2.75-1.02 2.75-1.02.55 1.37.2 2.39.1 2.64.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.69-4.57 4.93.36.31.68.92.68 1.85v2.75c0 .27.18.58.69.48A10 10 0 0 0 12 2Z"/>
              </svg>
            </a>
            <a href="https://linkedin.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="David Kim on LinkedIn">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
                <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77Z"/>
              </svg>
            </a>
          </div>
        </li>

        <li class="pat-member-card" data-pat-member data-pat-dept="design">
          <div>
            <div class="pat-member-top">
              <div class="pat-avatar">
                <span class="pat-avatar-initials" aria-hidden="true">MR</span>
                <img
                  src="/assets/img/team-marcus.jpg"
                  alt="Portrait of Marcus Reid"
                  class="pat-avatar-img"
                  loading="lazy"
                  data-pat-avatar-img
                />
              </div>
              <div class="pat-member-identity">
                <h3 class="pat-member-name">Marcus Reid</h3>
                <span class="pat-role-pill">Head of Design Systems</span>
              </div>
            </div>
            <p class="pat-member-bio">
              Crafts token-driven dark/light design systems and leads WCAG 2.1 AA accessibility audits across every release.
            </p>
          </div>
          <div class="pat-member-socials" aria-label="Marcus Reid social links">
            <a href="https://linkedin.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="Marcus Reid on LinkedIn">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
                <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77Z"/>
              </svg>
            </a>
            <a href="https://example.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="Marcus Reid website">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="2" y1="12" x2="22" y2="12"></line>
                <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path>
              </svg>
            </a>
          </div>
        </li>

        <li class="pat-member-card" data-pat-member data-pat-dept="engineering">
          <div>
            <div class="pat-member-top">
              <div class="pat-avatar">
                <span class="pat-avatar-initials" aria-hidden="true">SP</span>
                <img
                  src="/assets/img/team-sonia.jpg"
                  alt="Portrait of Sonia Patel"
                  class="pat-avatar-img"
                  loading="lazy"
                  data-pat-avatar-img
                />
              </div>
              <div class="pat-member-identity">
                <h3 class="pat-member-name">Sonia Patel</h3>
                <span class="pat-role-pill">Staff Full-Stack Engineer</span>
              </div>
            </div>
            <p class="pat-member-bio">
              Builds high-throughput API pipelines, automated verification harnesses, and database migration tooling.
            </p>
          </div>
          <div class="pat-member-socials" aria-label="Sonia Patel social links">
            <a href="https://github.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="Sonia Patel on GitHub">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
                <path d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34-.45-1.15-1.11-1.46-1.11-1.46-.91-.62.07-.61.07-.61 1 .07 1.53 1.03 1.53 1.03.9 1.52 2.34 1.08 2.91.83.09-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.94 0-1.09.39-1.98 1.03-2.68-.1-.25-.45-1.27.1-2.64 0 0 .84-.27 2.75 1.02A9.56 9.56 0 0 1 12 6.84c.85 0 1.71.11 2.51.33 1.91-1.29 2.75-1.02 2.75-1.02.55 1.37.2 2.39.1 2.64.64.7 1.03 1.59 1.03 2.68 0 3.84-2.34 4.69-4.57 4.93.36.31.68.92.68 1.85v2.75c0 .27.18.58.69.48A10 10 0 0 0 12 2Z"/>
              </svg>
            </a>
            <a href="https://linkedin.com" class="pat-social-link" target="_blank" rel="noopener noreferrer" aria-label="Sonia Patel on LinkedIn">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true">
                <path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.88 8.56a1.68 1.68 0 0 0 1.68-1.68c0-.93-.75-1.69-1.68-1.69a1.69 1.69 0 0 0-1.69 1.69c0 .93.76 1.68 1.69 1.68m1.39 9.94v-8.37H5.5v8.37h2.77Z"/>
              </svg>
            </a>
          </div>
        </li>
      </ul>

      <div class="pat-empty" data-pat-empty hidden>
        No team members found in this department.
      </div>
    </div>
  </section>

  <!-- 4. Closing CTA Card -->
  <section class="pat-cta-section" aria-labelledby="pat-cta-heading">
    <div class="pat-container">
      <div class="pat-cta-card">
        <div class="pat-cta-copy">
          <h2 id="pat-cta-heading" class="pat-cta-title">Ready to build with {{BRAND_NAME}}?</h2>
          <p class="pat-cta-text">
            Whether you are launching a new product or looking to join a high-craft team, we would love to hear from you.
          </p>
        </div>
        <div class="pat-cta-actions">
          <a href="{{CONTACT_HREF}}" class="pat-btn pat-btn--primary">Work With Us</a>
          <a href="{{CAREERS_HREF}}" class="pat-btn pat-btn--secondary">Join the Team</a>
        </div>
      </div>
    </div>
  </section>

  <span class="pat-sr-only" role="status" aria-live="polite" data-pat-live></span>
</main>
```

## Integration Notes

* **Shell Placement:** Mount `<main id="main-content" class="pat-main">` between `ui-static-header-footer` header and footer partials.
* **Cross-Blueprint Slots:** Drop `ui-stats-counter` inside `[data-stats-counter-slot]` and `ui-timeline-process` inside `[data-timeline-slot]`; both containers collapse automatically via `:empty` when unused.
* **Placeholders:** Replace `{{BRAND_NAME}}`, `{{FOUNDING_YEAR}}`, `{{MISSION_HEADLINE}}`, `{{STORY_QUOTE}}`, `{{STORY_QUOTE_AUTHOR}}`, `{{CONTACT_HREF}}`, and `{{CAREERS_HREF}}`, and update team card photos, initials, and `data-pat-dept` tags.
* **Avatar Fallback & API:** Missing or broken `.pat-avatar-img` assets hide automatically so `.pat-avatar-initials` displays cleanly. Call `window.PageAboutTeam.init()` after dynamic injection or `window.PageAboutTeam.filterBy('engineering')` to filter programmatically.
