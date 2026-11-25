---
id: ui-filterable-grid
name: Filterable & Searchable Card Grid
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [filter_categories, search_placeholder, sync_url_params, grid_columns]
tags: [filter, search, card-grid, portfolio, catalog, live-search, accessibility, responsive]
priority: 76
---

# Filterable & Searchable Card Grid

A production-grade, zero-dependency card grid with category pill filtering, debounced live text search, optional URL query synchronization (`?category=...&q=...`), screen-reader result announcements (`aria-live="polite"`), and an interactive empty state with one-click reset. Ideal for portfolios, template libraries, product catalogs, and documentation directories.

## Filterable Grid Styles (`frontend/assets/css/filterable-grid.css`)

```css
/* ==========================================================================
   Filterable & Searchable Card Grid
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.fg-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.fg-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
}

.fg-header {
  max-width: 44rem;
  margin-bottom: 2rem;
}

.fg-title {
  margin: 0 0 0.625rem;
  font-size: clamp(1.75rem, 3.2vw, 2.5rem);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.fg-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.fg-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1.25rem;
}

.fg-pills {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}

.fg-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.375rem;
  padding: 0.4375rem 0.9375rem;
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
  transition:
    background-color 180ms ease,
    border-color 180ms ease,
    color 180ms ease,
    transform 140ms ease;
}

.fg-pill:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.fg-pill:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.fg-pill[aria-pressed="true"] {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.fg-pill[aria-pressed="true"]:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  color: #ffffff;
}

.fg-search-wrap {
  position: relative;
  flex: 0 1 20rem;
  min-width: 15rem;
  max-width: 100%;
}

.fg-search-icon {
  position: absolute;
  left: 0.875rem;
  top: 50%;
  transform: translateY(-50%);
  width: 1rem;
  height: 1rem;
  color: var(--text-subtle);
  pointer-events: none;
}

.fg-search-input {
  width: 100%;
  min-height: 2.5rem;
  padding: 0.5rem 2.5rem 0.5rem 2.5rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 0.9375rem;
  box-sizing: border-box;
  transition: border-color 180ms ease, box-shadow 180ms ease;
}

.fg-search-input::placeholder {
  color: var(--text-subtle);
}

.fg-search-input:focus {
  outline: none;
  border-color: var(--border-focus);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--border-focus) 24%, transparent);
}

.fg-clear-btn {
  position: absolute;
  right: 0.5rem;
  top: 50%;
  transform: translateY(-50%);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.75rem;
  height: 1.75rem;
  padding: 0;
  border: none;
  border-radius: 0.375rem;
  background: transparent;
  color: var(--text-subtle);
  cursor: pointer;
  transition: background-color 150ms ease, color 150ms ease;
}

.fg-clear-btn:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.fg-clear-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 1px;
}

.fg-clear-btn[hidden] {
  display: none;
}

.fg-meta-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1.25rem;
  font-size: 0.875rem;
  color: var(--text-subtle);
}

.fg-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.25rem;
}

.fg-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.125rem;
  padding: 1.5rem;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  transition:
    transform 220ms cubic-bezier(0.22, 1, 0.36, 1),
    border-color 220ms ease,
    box-shadow 220ms ease;
}

.fg-card[hidden] {
  display: none;
}

.fg-card:hover {
  transform: translateY(-4px);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-lg);
}

.fg-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}

.fg-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.625rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 16%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 40%, transparent);
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}

.fg-card-title {
  margin: 0 0 0.5rem;
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.fg-card-desc {
  margin: 0;
  font-size: 0.9375rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.fg-card-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
}

.fg-tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
}

.fg-tag {
  font-size: 0.75rem;
  padding: 0.1875rem 0.5rem;
  border-radius: 0.375rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-subtle);
}

.fg-card-link {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--primary);
  text-decoration: none;
}

.fg-card-link:hover {
  color: var(--primary-hover);
  text-decoration: underline;
}

.fg-card-link:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.fg-empty {
  padding: 3rem 1.5rem;
  text-align: center;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px dashed var(--border);
}

.fg-empty[hidden] {
  display: none;
}

.fg-empty-title {
  margin: 0 0 0.5rem;
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--text);
}

.fg-empty-desc {
  margin: 0 0 1.25rem;
  font-size: 0.9375rem;
  color: var(--text-muted);
}

.fg-reset-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.5rem;
  padding: 0.5rem 1.25rem;
  border-radius: 0.5rem;
  border: 1px solid var(--primary);
  background-color: var(--primary);
  color: #ffffff;
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 160ms ease, border-color 160ms ease;
}

.fg-reset-btn:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

.fg-reset-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.fg-sr-only {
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

@media (max-width: 768px) {
  .fg-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .fg-search-wrap {
    flex: 1 1 100%;
    min-width: 0;
  }
}

@media (max-width: 480px) {
  .fg-section {
    padding-inline: 1rem;
  }

  .fg-grid {
    grid-template-columns: 1fr;
  }

  .fg-card {
    padding: 1.25rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .fg-pill,
  .fg-search-input,
  .fg-clear-btn,
  .fg-card,
  .fg-reset-btn {
    transition: none;
  }

  .fg-card:hover {
    transform: none;
  }
}
```

## Filter & Live Search Controller (`frontend/assets/js/filterable-grid.js`)

```javascript
/**
 * Accessible Category Filter & Debounced Live Search Controller.
 * Supports multi-instance grids, empty-state management, ARIA live counts,
 * and optional URL query parameter synchronization (?category=...&q=...).
 */
(() => {
  'use strict';

  function initGridInstance(root) {
    if (root.dataset.fgInitialized === 'true') return;
    root.dataset.fgInitialized = 'true';

    const pills = Array.from(root.querySelectorAll('[data-fg-filter]'));
    const searchInput = root.querySelector('[data-fg-search]');
    const clearBtn = root.querySelector('[data-fg-clear]');
    const cards = Array.from(root.querySelectorAll('[data-fg-card]'));
    const countEl = root.querySelector('[data-fg-count]');
    const emptyEl = root.querySelector('[data-fg-empty]');
    const resetBtn = root.querySelector('[data-fg-reset]');
    const syncUrl = root.dataset.fgSyncUrl === 'true';

    if (!cards.length) return;

    const validCategories = new Set(
      pills.map((btn) => (btn.dataset.fgFilter || 'all').toLowerCase())
    );

    let activeCategory = 'all';
    let searchQuery = '';
    let debounceTimer = null;

    const cardIndex = cards.map((card) => {
      const category = (card.dataset.fgCategory || '').toLowerCase().trim();
      const tags = (card.dataset.fgTags || '').toLowerCase();
      const text = (card.textContent || '').toLowerCase();
      return {
        el: card,
        category,
        searchable: `${category} ${tags} ${text}`.replace(/\s+/g, ' ').trim()
      };
    });

    function updateUrlParams() {
      if (!syncUrl || typeof window.history.replaceState !== 'function') return;
      const url = new URL(window.location.href);

      if (activeCategory && activeCategory !== 'all') {
        url.searchParams.set('category', activeCategory);
      } else {
        url.searchParams.delete('category');
      }

      if (searchQuery) {
        url.searchParams.set('q', searchQuery);
      } else {
        url.searchParams.delete('q');
      }

      window.history.replaceState({}, '', url.toString());
    }

    function applyFilters({ updateUrl = true } = {}) {
      const normalizedQuery = searchQuery.toLowerCase().trim();
      let visibleCount = 0;

      cardIndex.forEach(({ el, category, searchable }) => {
        const matchesCategory =
          activeCategory === 'all' || category === activeCategory;
        const matchesQuery =
          !normalizedQuery || searchable.includes(normalizedQuery);
        const isVisible = matchesCategory && matchesQuery;

        el.hidden = !isVisible;
        if (isVisible) visibleCount += 1;
      });

      pills.forEach((btn) => {
        const cat = (btn.dataset.fgFilter || 'all').toLowerCase();
        btn.setAttribute('aria-pressed', String(cat === activeCategory));
      });

      if (clearBtn) {
        clearBtn.hidden = searchQuery.length === 0;
      }

      if (emptyEl) {
        emptyEl.hidden = visibleCount > 0;
      }

      if (countEl) {
        const total = cards.length;
        countEl.textContent =
          visibleCount === total
            ? `Showing all ${total} items`
            : `Showing ${visibleCount} of ${total} items`;
      }

      if (updateUrl) {
        updateUrlParams();
      }

      root.dispatchEvent(
        new CustomEvent('fg:filter', {
          bubbles: true,
          detail: {
            category: activeCategory,
            query: searchQuery,
            visibleCount,
            totalCount: cards.length
          }
        })
      );
    }

    function resetFilters() {
      activeCategory = 'all';
      searchQuery = '';
      if (searchInput) {
        searchInput.value = '';
      }
      applyFilters({ updateUrl: true });
      if (searchInput) {
        searchInput.focus({ preventScroll: true });
      }
    }

    pills.forEach((btn) => {
      btn.addEventListener('click', () => {
        const nextCat = (btn.dataset.fgFilter || 'all').toLowerCase();
        if (nextCat === activeCategory) return;
        activeCategory = nextCat;
        applyFilters({ updateUrl: true });
      });
    });

    if (searchInput) {
      searchInput.addEventListener('input', () => {
        searchQuery = searchInput.value;
        if (clearBtn) clearBtn.hidden = searchQuery.length === 0;

        window.clearTimeout(debounceTimer);
        debounceTimer = window.setTimeout(() => {
          applyFilters({ updateUrl: true });
        }, 120);
      });

      searchInput.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && searchInput.value) {
          event.preventDefault();
          searchQuery = '';
          searchInput.value = '';
          applyFilters({ updateUrl: true });
        }
      });
    }

    if (clearBtn && searchInput) {
      clearBtn.addEventListener('click', () => {
        searchQuery = '';
        searchInput.value = '';
        applyFilters({ updateUrl: true });
        searchInput.focus({ preventScroll: true });
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener('click', resetFilters);
    }

    if (syncUrl) {
      const params = new URLSearchParams(window.location.search);
      const urlCat = (params.get('category') || '').toLowerCase();
      const urlQuery = params.get('q') || '';

      if (urlCat && validCategories.has(urlCat)) {
        activeCategory = urlCat;
      }
      if (urlQuery && searchInput) {
        searchQuery = urlQuery;
        searchInput.value = urlQuery;
      }
    }

    applyFilters({ updateUrl: false });
  }

  function initFilterableGrid() {
    document.querySelectorAll('[data-fg-root]').forEach(initGridInstance);
  }

  window.initFilterableGrid = initFilterableGrid;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initFilterableGrid);
  } else {
    initFilterableGrid();
  }
})();
```

## Filterable Card Grid Markup Partial (`frontend/partials/filterable-grid.html`)

```html
<section
  id="catalog"
  class="fg-section"
  data-fg-root
  data-fg-sync-url="true"
  aria-labelledby="fg-heading"
>
  <div class="fg-container">
    <header class="fg-header">
      <h2 id="fg-heading" class="fg-title">Explore Blueprints</h2>
      <p class="fg-subtitle">
        Filter by category or search by keyword to find ready-to-use components.
      </p>
    </header>

    <div class="fg-toolbar">
      <div class="fg-pills" role="group" aria-label="Filter items by category">
        <button type="button" class="fg-pill" data-fg-filter="all" aria-pressed="true">
          All
        </button>
        <button type="button" class="fg-pill" data-fg-filter="layout" aria-pressed="false">
          Layout
        </button>
        <button type="button" class="fg-pill" data-fg-filter="navigation" aria-pressed="false">
          Navigation
        </button>
        <button type="button" class="fg-pill" data-fg-filter="interactive" aria-pressed="false">
          Interactive
        </button>
      </div>

      <div class="fg-search-wrap">
        <label for="fg-search-field" class="fg-sr-only">Search items</label>
        <svg class="fg-search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="11" cy="11" r="8"></circle>
          <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
        </svg>
        <input
          id="fg-search-field"
          type="search"
          class="fg-search-input"
          placeholder="Search blueprints..."
          autocomplete="off"
          data-fg-search
        />
        <button
          type="button"
          class="fg-clear-btn"
          data-fg-clear
          aria-label="Clear search"
          hidden
        >
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>
      </div>
    </div>

    <div class="fg-meta-bar">
      <span role="status" aria-live="polite" data-fg-count>Showing all 6 items</span>
    </div>

    <div class="fg-grid">
      <article class="fg-card" data-fg-card data-fg-category="navigation" data-fg-tags="hamburger drawer glow menu">
        <div>
          <div class="fg-card-top">
            <span class="fg-badge">Navigation</span>
          </div>
          <h3 class="fg-card-title">Glowing Hamburger Menu</h3>
          <p class="fg-card-desc">
            Glassmorphism slide-out drawer with morphing 3-bar-to-X trigger and radial spotlight hover.
          </p>
        </div>
        <div class="fg-card-footer">
          <div class="fg-tag-list">
            <span class="fg-tag">HTML5</span>
            <span class="fg-tag">CSS3</span>
            <span class="fg-tag">Vanilla JS</span>
          </div>
          <a href="#item-hamburger" class="fg-card-link">Inspect &rarr;</a>
        </div>
      </article>

      <article class="fg-card" data-fg-card data-fg-category="interactive" data-fg-tags="dark light theme switcher zero-fowt">
        <div>
          <div class="fg-card-top">
            <span class="fg-badge">Interactive</span>
          </div>
          <h3 class="fg-card-title">Zero-FOWT Theme Switcher</h3>
          <p class="fg-card-desc">
            Three-state Dark, Light, and System switcher with pre-paint hydration and tab sync.
          </p>
        </div>
        <div class="fg-card-footer">
          <div class="fg-tag-list">
            <span class="fg-tag">WCAG AA</span>
            <span class="fg-tag">Tokens</span>
          </div>
          <a href="#item-theme" class="fg-card-link">Inspect &rarr;</a>
        </div>
      </article>

      <article class="fg-card" data-fg-card data-fg-category="interactive" data-fg-tags="modal dialog drawer overlay focus-trap">
        <div>
          <div class="fg-card-top">
            <span class="fg-badge">Interactive</span>
          </div>
          <h3 class="fg-card-title">Modal &amp; Slide-Over Drawer</h3>
          <p class="fg-card-desc">
            Native HTML5 dialog system supporting centered modals and left/right drawers.
          </p>
        </div>
        <div class="fg-card-footer">
          <div class="fg-tag-list">
            <span class="fg-tag">Dialog API</span>
            <span class="fg-tag">A11y</span>
          </div>
          <a href="#item-modal" class="fg-card-link">Inspect &rarr;</a>
        </div>
      </article>

      <article class="fg-card" data-fg-card data-fg-category="layout" data-fg-tags="hero bento grid landing page">
        <div>
          <div class="fg-card-top">
            <span class="fg-badge">Layout</span>
          </div>
          <h3 class="fg-card-title">Split/Glow Hero &amp; Bento Grid</h3>
          <p class="fg-card-desc">
            Fluid hero layouts paired with an asymmetric 12-column CSS Grid feature showcase.
          </p>
        </div>
        <div class="fg-card-footer">
          <div class="fg-tag-list">
            <span class="fg-tag">CSS Grid</span>
            <span class="fg-tag">Zero JS</span>
          </div>
          <a href="#item-bento" class="fg-card-link">Inspect &rarr;</a>
        </div>
      </article>

      <article class="fg-card" data-fg-card data-fg-category="interactive" data-fg-tags="pricing saas toggle monthly annual">
        <div>
          <div class="fg-card-top">
            <span class="fg-badge">Interactive</span>
          </div>
          <h3 class="fg-card-title">Pricing Table with Toggle</h3>
          <p class="fg-card-desc">
            Three-tier SaaS pricing cards with an accessible switch for monthly and annual billing.
          </p>
        </div>
        <div class="fg-card-footer">
          <div class="fg-tag-list">
            <span class="fg-tag">SaaS</span>
            <span class="fg-tag">ARIA Switch</span>
          </div>
          <a href="#item-pricing" class="fg-card-link">Inspect &rarr;</a>
        </div>
      </article>

      <article class="fg-card" data-fg-card data-fg-category="navigation" data-fg-tags="header footer sticky glassmorphism">
        <div>
          <div class="fg-card-top">
            <span class="fg-badge">Navigation</span>
          </div>
          <h3 class="fg-card-title">Modern Header &amp; Footer</h3>
          <p class="fg-card-desc">
            Scroll-aware sticky glass header paired with a responsive 4-column newsletter footer.
          </p>
        </div>
        <div class="fg-card-footer">
          <div class="fg-tag-list">
            <span class="fg-tag">Responsive</span>
            <span class="fg-tag">Static</span>
          </div>
          <a href="#item-header-footer" class="fg-card-link">Inspect &rarr;</a>
        </div>
      </article>
    </div>

    <div class="fg-empty" data-fg-empty hidden>
      <h3 class="fg-empty-title">No matching items found</h3>
      <p class="fg-empty-desc">
        Try adjusting your search keywords or switching back to all categories.
      </p>
      <button type="button" class="fg-reset-btn" data-fg-reset>
        Reset Filters
      </button>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

* **`filter_categories` Slot:** Add or rename `<button class="fg-pill" data-fg-filter="your-slug">` pills and match each card's `data-fg-category="your-slug"` attribute (always keep one `"all"` pill).
* **`search_placeholder` Slot:** Update the `placeholder` attribute on `.fg-search-input` and enrich each card's hidden keyword matching via `data-fg-tags="keyword1 keyword2"`.
* **`sync_url_params` Slot:** Set `data-fg-sync-url="false"` on `<section data-fg-root>` if you have multiple filterable grids on the same page or do not want `?category=` and `?q=` written to the browser URL.
* **`grid_columns` Slot:** Adjust `.fg-grid` in `filterable-grid.css` from `repeat(3, minmax(0, 1fr))` to `repeat(4, minmax(0, 1fr))` or `repeat(2, minmax(0, 1fr))` depending on card density.
* **Dynamic Injection & Events:** Call `window.initFilterableGrid()` if cards are injected asynchronously, and listen for the `fg:filter` custom event (`event.detail`) to track analytics or trigger lazy media loading.
