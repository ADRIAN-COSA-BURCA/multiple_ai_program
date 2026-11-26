---
id: ui-service-menu-list
name: Editorial Service & Menu Directory
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [menu_categories, currency_symbol, tag_definitions, columns_desktop, enable_tag_filter]
tags: [menu, service-list, pricing, restaurant, salon, clinic, dotted-leader, filter, accessibility, responsive]
priority: 72
---

# Editorial Service & Menu Directory

A production-grade, zero-dependency editorial service and menu directory built with semantic HTML5, CSS3, and Vanilla ES6 JavaScript. Designed for restaurants, cafes, salons, clinics, and agency rate cards, it features responsive two-column category grids, dynamically stretching dotted price leaders, `tabular-nums` price alignment, accessible dietary/feature tag badges, sticky category anchor navigation, and optional live tag filtering.

## Service & Menu Directory Styles (`frontend/assets/css/service-menu-list.css`)

```css
/* ==========================================================================
   Editorial Service & Menu Directory
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

:root {
  --sm-sticky-offset: 4.5rem;
  --sm-columns-desktop: 2;
  --sm-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --sm-tag-vegan-bg: rgba(16, 185, 129, 0.14);
  --sm-tag-vegan-border: rgba(16, 185, 129, 0.42);
  --sm-tag-vegan-text: #6ee7b7;
  --sm-tag-gf-bg: rgba(245, 158, 11, 0.14);
  --sm-tag-gf-border: rgba(245, 158, 11, 0.42);
  --sm-tag-gf-text: #fcd34d;
}

[data-theme="light"] {
  --sm-tag-vegan-bg: rgba(5, 150, 105, 0.1);
  --sm-tag-vegan-border: rgba(5, 150, 105, 0.35);
  --sm-tag-vegan-text: #047857;
  --sm-tag-gf-bg: rgba(217, 119, 6, 0.1);
  --sm-tag-gf-border: rgba(217, 119, 6, 0.35);
  --sm-tag-gf-text: #b45309;
}

.sm-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.sm-container {
  width: 100%;
  max-width: 72rem;
  margin-inline: auto;
}

/* Section Header */
.sm-header {
  max-width: 44rem;
  margin-bottom: 2rem;
}

.sm-eyebrow {
  margin: 0 0 0.5rem;
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
}

.sm-title {
  margin: 0 0 0.625rem;
  font-size: clamp(1.75rem, 3.4vw, 2.625rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.sm-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

/* Sticky Category Anchor Bar & Optional Tag Filter Toolbar */
.sm-controls {
  position: sticky;
  top: var(--sm-sticky-offset);
  z-index: 20;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.875rem 1.25rem;
  padding: 0.875rem 1.125rem;
  margin-bottom: 2.5rem;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.sm-cat-nav {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  max-width: 100%;
  overflow-x: auto;
  scrollbar-width: none;
}

.sm-cat-nav::-webkit-scrollbar {
  display: none;
}

.sm-cat-link {
  display: inline-flex;
  align-items: center;
  min-height: 2.25rem;
  padding: 0.375rem 0.875rem;
  border-radius: 0.5rem;
  color: var(--text-muted);
  font-size: 0.875rem;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  transition: background-color 160ms ease, color 160ms ease;
}

.sm-cat-link:hover,
.sm-cat-link.is-active {
  background-color: var(--surface-hover);
  color: var(--text);
}

.sm-cat-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

/* Tag Filter Pills */
.sm-filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4375rem;
}

.sm-menu[data-sm-enable-filter="false"] .sm-filters {
  display: none;
}

.sm-filter-btn {
  display: inline-flex;
  align-items: center;
  min-height: 2.125rem;
  padding: 0.3125rem 0.75rem;
  border-radius: 9999px;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.8125rem;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.sm-filter-btn:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.sm-filter-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.sm-filter-btn[aria-pressed="true"] {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

/* Category Sections */
.sm-categories {
  display: flex;
  flex-direction: column;
  gap: 3rem;
}

.sm-category {
  scroll-margin-top: calc(var(--sm-sticky-offset) + 5.25rem);
}

.sm-category[hidden] {
  display: none;
}

.sm-category-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem 1rem;
  padding-bottom: 0.75rem;
  margin-bottom: 1.5rem;
  border-bottom: 1px solid var(--border);
}

.sm-category-title {
  margin: 0;
  font-size: clamp(1.25rem, 2.2vw, 1.625rem);
  font-weight: 800;
  letter-spacing: -0.015em;
  color: var(--text);
}

.sm-category-note {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-subtle);
}

/* Editorial Two-Column Menu Grid */
.sm-list {
  display: grid;
  grid-template-columns: repeat(var(--sm-columns-desktop), minmax(0, 1fr));
  gap: 1.5rem 2.75rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.sm-item {
  display: flex;
  flex-direction: column;
  gap: 0.4375rem;
  padding: 0.875rem 1rem;
  border-radius: 0.75rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  transition: border-color 180ms ease, transform 180ms var(--sm-ease), box-shadow 180ms ease;
}

.sm-item:hover {
  border-color: var(--border-focus);
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.sm-item[hidden] {
  display: none;
}

/* Title + Dotted Leader + Tabular Price Row */
.sm-item-top {
  display: flex;
  align-items: baseline;
  gap: 0.625rem;
  width: 100%;
}

.sm-item-name {
  margin: 0;
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.sm-leader {
  flex: 1 1 1.25rem;
  min-width: 1rem;
  border-bottom: 1px dotted var(--border);
  transform: translateY(-0.25rem);
}

.sm-price {
  font-size: 1.0625rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  color: var(--text);
  white-space: nowrap;
  flex-shrink: 0;
}

.sm-item-desc {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.55;
  color: var(--text-muted);
}

/* Dietary & Feature Tag Badges */
.sm-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem;
  margin-top: 0.25rem;
}

.sm-tag {
  display: inline-flex;
  align-items: center;
  padding: 0.125rem 0.5rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.02em;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-subtle);
}

.sm-tag abbr {
  text-decoration: none;
}

.sm-tag--popular {
  background-color: color-mix(in srgb, var(--primary) 16%, transparent);
  border-color: color-mix(in srgb, var(--primary) 45%, transparent);
  color: var(--primary);
}

.sm-tag--vegan {
  background-color: var(--sm-tag-vegan-bg);
  border-color: var(--sm-tag-vegan-border);
  color: var(--sm-tag-vegan-text);
}

.sm-tag--gf {
  background-color: var(--sm-tag-gf-bg);
  border-color: var(--sm-tag-gf-border);
  color: var(--sm-tag-gf-text);
}

/* Empty Filter State */
.sm-empty {
  padding: 2.5rem 1.5rem;
  text-align: center;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px dashed var(--border);
}

.sm-empty[hidden] {
  display: none;
}

.sm-empty-title {
  margin: 0 0 0.5rem;
  font-size: 1.0625rem;
  font-weight: 700;
  color: var(--text);
}

.sm-empty-desc {
  margin: 0 0 1rem;
  font-size: 0.9375rem;
  color: var(--text-muted);
}

.sm-reset-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.375rem;
  padding: 0.4375rem 1.125rem;
  border-radius: 0.5rem;
  border: 1px solid var(--primary);
  background-color: var(--primary);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.sm-reset-btn:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

.sm-reset-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.sm-sr-only {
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
  .sm-list {
    grid-template-columns: 1fr;
    gap: 1rem;
  }

  .sm-controls {
    position: static;
    padding: 0.75rem 0.875rem;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .sm-section {
    padding-inline: 1rem;
  }

  .sm-item {
    padding: 0.875rem;
  }

  .sm-item-name,
  .sm-price {
    font-size: 1rem;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .sm-cat-link,
  .sm-filter-btn,
  .sm-item {
    transition: none;
  }

  .sm-item:hover {
    transform: none;
  }
}
```

## Menu Tag Filter & Category Jump Controller (`frontend/assets/js/service-menu-list.js`)

```javascript
/**
 * Editorial Service & Menu Directory Controller.
 * Manages dietary/feature tag filtering, category visibility collapsing,
 * active anchor link highlighting, and ARIA live announcements.
 */
(() => {
  'use strict';

  function initServiceMenuInstance(root) {
    if (root.dataset.smInitialized === 'true') return;
    root.dataset.smInitialized = 'true';

    const filterBtns = Array.from(root.querySelectorAll('[data-sm-filter]'));
    const categories = Array.from(root.querySelectorAll('[data-sm-category]'));
    const items = Array.from(root.querySelectorAll('[data-sm-item]'));
    const catLinks = Array.from(root.querySelectorAll('[data-sm-cat-link]'));
    const emptyState = root.querySelector('[data-sm-empty]');
    const resetBtn = root.querySelector('[data-sm-reset]');
    const statusRegion = root.querySelector('[data-sm-status]');

    if (!items.length) return;

    let activeTag = 'all';

    function applyTagFilter(tag, announce = true) {
      activeTag = tag.toLowerCase();
      let totalVisible = 0;

      items.forEach((item) => {
        const rawTags = (item.dataset.smTags || '')
          .toLowerCase()
          .split(/\s+/)
          .filter(Boolean);
        const matches = activeTag === 'all' || rawTags.includes(activeTag);
        item.hidden = !matches;
        if (matches) totalVisible += 1;
      });

      // Hide category sections that have zero matching items
      categories.forEach((cat) => {
        const visibleInCat = cat.querySelectorAll('[data-sm-item]:not([hidden])').length;
        cat.hidden = visibleInCat === 0;
      });

      filterBtns.forEach((btn) => {
        const btnTag = (btn.dataset.smFilter || 'all').toLowerCase();
        btn.setAttribute('aria-pressed', String(btnTag === activeTag));
      });

      if (emptyState) {
        emptyState.hidden = totalVisible > 0;
      }

      if (announce && statusRegion) {
        statusRegion.textContent =
          activeTag === 'all'
            ? `Showing all ${totalVisible} menu items.`
            : `Showing ${totalVisible} items tagged ${activeTag}.`;
      }

      root.dispatchEvent(
        new CustomEvent('sm:filter', {
          bubbles: true,
          detail: { tag: activeTag, visibleCount: totalVisible }
        })
      );
    }

    filterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const nextTag = btn.dataset.smFilter || 'all';
        applyTagFilter(nextTag, true);
      });
    });

    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        applyTagFilter('all', true);
        const allBtn = filterBtns.find(
          (b) => (b.dataset.smFilter || '').toLowerCase() === 'all'
        );
        if (allBtn) allBtn.focus({ preventScroll: true });
      });
    }

    // Highlight active category anchor on click
    catLinks.forEach((link) => {
      link.addEventListener('click', () => {
        catLinks.forEach((el) => el.classList.remove('is-active'));
        link.classList.add('is-active');
      });
    });

    applyTagFilter('all', false);
  }

  function initServiceMenuList() {
    document.querySelectorAll('[data-sm-root]').forEach(initServiceMenuInstance);
  }

  window.initServiceMenuList = initServiceMenuList;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initServiceMenuList);
  } else {
    initServiceMenuList();
  }
})();
```

## Editorial Service & Menu Directory Partial (`frontend/partials/service-menu-list.html`)

```html
<!--
  Configurable attribute on [data-sm-root]:
  - data-sm-enable-filter: "true" | "false"
-->
<section
  id="menu"
  class="sm-section"
  aria-labelledby="sm-heading"
>
  <div class="sm-container">
    <header class="sm-header">
      <p class="sm-eyebrow">Curated Selection</p>
      <h2 id="sm-heading" class="sm-title">Menu &amp; Services</h2>
      <p class="sm-subtitle">
        Seasonal plates and house specialties prepared fresh daily. Filter by dietary preference or jump directly to a section.
      </p>
    </header>

    <div class="sm-menu" data-sm-root data-sm-enable-filter="true">
      <!-- Sticky Category Jump Bar & Tag Filters -->
      <div class="sm-controls">
        <nav class="sm-cat-nav" aria-label="Menu categories">
          <a href="#sm-cat-starters" class="sm-cat-link is-active" data-sm-cat-link>Starters</a>
          <a href="#sm-cat-mains" class="sm-cat-link" data-sm-cat-link>Mains</a>
          <a href="#sm-cat-drinks" class="sm-cat-link" data-sm-cat-link>Drinks</a>
        </nav>

        <div class="sm-filters" role="group" aria-label="Filter items by tag">
          <button type="button" class="sm-filter-btn" data-sm-filter="all" aria-pressed="true">
            All
          </button>
          <button type="button" class="sm-filter-btn" data-sm-filter="popular" aria-pressed="false">
            Popular
          </button>
          <button type="button" class="sm-filter-btn" data-sm-filter="vegan" aria-pressed="false">
            Vegan
          </button>
          <button type="button" class="sm-filter-btn" data-sm-filter="gf" aria-pressed="false">
            Gluten-Free
          </button>
        </div>
      </div>

      <div class="sm-categories">
        <!-- Category 1: Starters -->
        <section id="sm-cat-starters" class="sm-category" data-sm-category aria-labelledby="sm-cat-starters-title">
          <div class="sm-category-head">
            <h3 id="sm-cat-starters-title" class="sm-category-title">Starters</h3>
            <p class="sm-category-note">Served from 12:00 PM</p>
          </div>

          <ul class="sm-list">
            <li class="sm-item" data-sm-item data-sm-tags="popular vegan gf">
              <div class="sm-item-top">
                <h4 class="sm-item-name">Charred Heirloom Carrots</h4>
                <span class="sm-leader" aria-hidden="true"></span>
                <span class="sm-price">£9.50</span>
              </div>
              <p class="sm-item-desc">
                Whipped tahini, toasted pistachio dukkah, pomegranate molasses, and fresh dill.
              </p>
              <div class="sm-tags">
                <span class="sm-tag sm-tag--popular">Popular</span>
                <span class="sm-tag sm-tag--vegan">Vegan</span>
                <span class="sm-tag sm-tag--gf"><abbr title="Gluten-Free">GF</abbr></span>
              </div>
            </li>

            <li class="sm-item" data-sm-item data-sm-tags="gf">
              <div class="sm-item-top">
                <h4 class="sm-item-name">Burrata &amp; Heritage Tomato</h4>
                <span class="sm-leader" aria-hidden="true"></span>
                <span class="sm-price">£11.00</span>
              </div>
              <p class="sm-item-desc">
                Creamy Pugliese burrata, aged balsamic glaze, basil oil, and flaky sea salt.
              </p>
              <div class="sm-tags">
                <span class="sm-tag sm-tag--gf"><abbr title="Gluten-Free">GF</abbr></span>
              </div>
            </li>
          </ul>
        </section>

        <!-- Category 2: Mains -->
        <section id="sm-cat-mains" class="sm-category" data-sm-category aria-labelledby="sm-cat-mains-title">
          <div class="sm-category-head">
            <h3 id="sm-cat-mains-title" class="sm-category-title">Mains</h3>
            <p class="sm-category-note">Wood-fired &amp; seasonal</p>
          </div>

          <ul class="sm-list">
            <li class="sm-item" data-sm-item data-sm-tags="popular gf">
              <div class="sm-item-top">
                <h4 class="sm-item-name">Pan-Seared Sea Bass</h4>
                <span class="sm-leader" aria-hidden="true"></span>
                <span class="sm-price">£24.00</span>
              </div>
              <p class="sm-item-desc">
                Crushed new potatoes, charred tenderstem broccoli, and lemon-caper brown butter.
              </p>
              <div class="sm-tags">
                <span class="sm-tag sm-tag--popular">Popular</span>
                <span class="sm-tag sm-tag--gf"><abbr title="Gluten-Free">GF</abbr></span>
              </div>
            </li>

            <li class="sm-item" data-sm-item data-sm-tags="vegan">
              <div class="sm-item-top">
                <h4 class="sm-item-name">Wild Mushroom Rigatoni</h4>
                <span class="sm-leader" aria-hidden="true"></span>
                <span class="sm-price">£18.50</span>
              </div>
              <p class="sm-item-desc">
                Slow-roasted chanterelles, garlic-thyme cashew cream, and toasted sourdough pangrattato.
              </p>
              <div class="sm-tags">
                <span class="sm-tag sm-tag--vegan">Vegan</span>
              </div>
            </li>
          </ul>
        </section>

        <!-- Category 3: Drinks -->
        <section id="sm-cat-drinks" class="sm-category" data-sm-category aria-labelledby="sm-cat-drinks-title">
          <div class="sm-category-head">
            <h3 id="sm-cat-drinks-title" class="sm-category-title">Drinks</h3>
            <p class="sm-category-note">House infusions &amp; botanicals</p>
          </div>

          <ul class="sm-list">
            <li class="sm-item" data-sm-item data-sm-tags="popular vegan gf">
              <div class="sm-item-top">
                <h4 class="sm-item-name">Yuzu &amp; Rosemary Spritz</h4>
                <span class="sm-leader" aria-hidden="true"></span>
                <span class="sm-price">£7.50</span>
              </div>
              <p class="sm-item-desc">
                Fresh yuzu citrus, smoked rosemary syrup, and chilled sparkling botanical tonic.
              </p>
              <div class="sm-tags">
                <span class="sm-tag sm-tag--popular">Popular</span>
                <span class="sm-tag sm-tag--vegan">Vegan</span>
                <span class="sm-tag sm-tag--gf"><abbr title="Gluten-Free">GF</abbr></span>
              </div>
            </li>

            <li class="sm-item" data-sm-item data-sm-tags="vegan gf">
              <div class="sm-item-top">
                <h4 class="sm-item-name">Single-Origin Cold Brew</h4>
                <span class="sm-leader" aria-hidden="true"></span>
                <span class="sm-price">£4.50</span>
              </div>
              <p class="sm-item-desc">
                18-hour steeped Ethiopian roast served over crystal ice with optional oat milk.
              </p>
              <div class="sm-tags">
                <span class="sm-tag sm-tag--vegan">Vegan</span>
                <span class="sm-tag sm-tag--gf"><abbr title="Gluten-Free">GF</abbr></span>
              </div>
            </li>
          </ul>
        </section>
      </div>

      <!-- Empty Filter State -->
      <div class="sm-empty" data-sm-empty hidden>
        <h3 class="sm-empty-title">No items match this filter</h3>
        <p class="sm-empty-desc">Reset the filter to view the complete menu.</p>
        <button type="button" class="sm-reset-btn" data-sm-reset>Show All Items</button>
      </div>

      <span class="sm-sr-only" role="status" aria-live="polite" data-sm-status></span>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

* **`menu_categories` Slot:** Add or rename `<section class="sm-category" id="sm-cat-...">` blocks and matching `<a href="#sm-cat-..." class="sm-cat-link">` jump links for restaurants, salons (e.g., Haircuts, Color, Styling), or clinics (e.g., Consultations, Treatments).
* **`currency_symbol` Slot:** Replace `£` inside `.sm-price` with `$`, `€`, or duration + price pairs (e.g., `45 min • £55`).
* **`tag_definitions` Slot:** Customize `data-sm-filter` buttons and space-separated `data-sm-tags` on each `.sm-item` (e.g., `new`, `express`, `signature`, `vegan`, `gf`).
* **`columns_desktop` Slot:** Override `--sm-columns-desktop` in CSS (default `2`) to `1` for a single-column editorial list or `3` for compact rate cards.
* **`enable_tag_filter` Slot:** Set `data-sm-enable-filter="false"` on `[data-sm-root]` if you only need category anchor jumps without tag filtering, and adjust `--sm-sticky-offset` to match your fixed header height.
