---
id: ui-aria-tabs
name: Accessible Tabs & Segmented Panels
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [tab_orientation, tab_variant, default_tab_id, sync_url_hash]
tags: [tabs, tablist, tabpanel, segmented-control, aria, accessibility, responsive]
priority: 74
---

# Accessible Tabs & Segmented Panels

A production-grade, zero-dependency Tabs component engineered to the W3C WAI-ARIA Authoring Practices Guide. It supports both `horizontal` and `vertical` orientations, `underline` and `pill` (segmented) visual variants, roving `tabindex` keyboard navigation (`ArrowLeft`, `ArrowRight`, `ArrowUp`, `ArrowDown`, `Home`, `End`), optional URL hash deep-linking, and 100% alignment with your Master CSS dark and light tokens.

## Accessible Tabs & Panel Styles (`frontend/assets/css/aria-tabs.css`)

```css
/* ==========================================================================
   Accessible Tabs & Segmented Panels
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.at-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3rem, 6vw, 5.5rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.at-container {
  width: 100%;
  max-width: 64rem;
  margin-inline: auto;
}

.at-header {
  max-width: 42rem;
  margin-bottom: 2rem;
}

.at-title {
  margin: 0 0 0.5rem;
  font-size: clamp(1.625rem, 3vw, 2.25rem);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.at-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.at-tabs {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.at-tabs[data-tabs-orientation="vertical"] {
  display: grid;
  grid-template-columns: minmax(12rem, 16rem) minmax(0, 1fr);
  align-items: start;
  gap: 1.75rem;
}

.at-tablist {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.25rem;
  max-width: 100%;
  overflow-x: auto;
  overscroll-behavior-x: contain;
  scroll-snap-type: x proximity;
  scrollbar-width: none;
  box-sizing: border-box;
}

.at-tablist::-webkit-scrollbar {
  display: none;
}

.at-tabs[data-tabs-variant="underline"] .at-tablist,
.at-tabs:not([data-tabs-variant]) .at-tablist {
  border-bottom: 1px solid var(--border);
  gap: 0.5rem;
}

.at-tabs[data-tabs-variant="pill"] .at-tablist {
  display: inline-flex;
  align-self: flex-start;
  padding: 0.3125rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}

.at-tabs[data-tabs-orientation="vertical"] .at-tablist {
  flex-direction: column;
  align-items: stretch;
  overflow-x: visible;
}

.at-tabs[data-tabs-orientation="vertical"][data-tabs-variant="underline"] .at-tablist,
.at-tabs[data-tabs-orientation="vertical"]:not([data-tabs-variant]) .at-tablist {
  border-bottom: none;
  border-right: 1px solid var(--border);
  padding-right: 0.75rem;
}

.at-tab {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.625rem;
  padding: 0.625rem 1.125rem;
  border: 1px solid transparent;
  background-color: transparent;
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
  cursor: pointer;
  scroll-snap-align: start;
  flex-shrink: 0;
  transition:
    color 180ms ease,
    background-color 180ms ease,
    border-color 180ms ease,
    box-shadow 180ms ease;
}

.at-tabs[data-tabs-orientation="vertical"] .at-tab {
  justify-content: flex-start;
  text-align: left;
  width: 100%;
}

.at-tab:hover {
  color: var(--text);
}

.at-tab:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -2px;
  border-radius: 0.5rem;
}

.at-tabs[data-tabs-variant="underline"] .at-tab::after,
.at-tabs:not([data-tabs-variant]) .at-tab::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--primary), var(--accent));
  transform: scaleX(0);
  transform-origin: center;
  transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1);
}

.at-tabs[data-tabs-variant="underline"] .at-tab[aria-selected="true"],
.at-tabs:not([data-tabs-variant]) .at-tab[aria-selected="true"] {
  color: var(--text);
}

.at-tabs[data-tabs-variant="underline"] .at-tab[aria-selected="true"]::after,
.at-tabs:not([data-tabs-variant]) .at-tab[aria-selected="true"]::after {
  transform: scaleX(1);
}

.at-tabs[data-tabs-orientation="vertical"][data-tabs-variant="underline"] .at-tab::after,
.at-tabs[data-tabs-orientation="vertical"]:not([data-tabs-variant]) .at-tab::after {
  left: auto;
  right: -0.75rem;
  top: 0.25rem;
  bottom: 0.25rem;
  width: 2px;
  height: auto;
  transform: scaleY(0);
}

.at-tabs[data-tabs-orientation="vertical"][data-tabs-variant="underline"] .at-tab[aria-selected="true"]::after,
.at-tabs[data-tabs-orientation="vertical"]:not([data-tabs-variant]) .at-tab[aria-selected="true"]::after {
  transform: scaleY(1);
}

.at-tabs[data-tabs-variant="pill"] .at-tab {
  border-radius: 0.5rem;
}

.at-tabs[data-tabs-variant="pill"] .at-tab:hover {
  background-color: var(--surface-hover);
}

.at-tabs[data-tabs-variant="pill"] .at-tab[aria-selected="true"] {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.at-tabs[data-tabs-variant="pill"] .at-tab[aria-selected="true"]:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  color: #ffffff;
}

.at-tab-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.125rem 0.5rem;
  border-radius: 9999px;
  font-size: 0.75rem;
  font-weight: 700;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--accent);
}

.at-tabs[data-tabs-variant="pill"] .at-tab[aria-selected="true"] .at-tab-badge {
  background-color: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.35);
  color: #ffffff;
}

.at-panels {
  min-width: 0;
}

.at-panel {
  padding: clamp(1.25rem, 3vw, 2rem);
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  color: var(--text-muted);
  font-size: 0.9375rem;
  line-height: 1.65;
  animation: at-panel-enter 220ms cubic-bezier(0.22, 1, 0.36, 1);
}

.at-panel[hidden] {
  display: none;
}

.at-panel:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.at-panel-title {
  margin: 0 0 0.75rem;
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text);
}

.at-panel > :last-child {
  margin-bottom: 0;
}

.at-feature-list {
  margin: 1rem 0 0;
  padding-left: 1.25rem;
  display: grid;
  gap: 0.5rem;
}

@keyframes at-panel-enter {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 768px) {
  .at-tabs[data-tabs-orientation="vertical"] {
    display: flex;
    flex-direction: column;
    gap: 1.25rem;
  }

  .at-tabs[data-tabs-orientation="vertical"] .at-tablist {
    flex-direction: row;
    overflow-x: auto;
    border-right: none;
    padding-right: 0;
    border-bottom: 1px solid var(--border);
  }

  .at-tabs[data-tabs-orientation="vertical"] .at-tab {
    width: auto;
    justify-content: center;
  }

  .at-tabs[data-tabs-orientation="vertical"][data-tabs-variant="underline"] .at-tab::after,
  .at-tabs[data-tabs-orientation="vertical"]:not([data-tabs-variant]) .at-tab::after {
    left: 0;
    right: 0;
    top: auto;
    bottom: -1px;
    width: auto;
    height: 2px;
    transform: scaleX(0);
  }

  .at-tabs[data-tabs-orientation="vertical"][data-tabs-variant="underline"] .at-tab[aria-selected="true"]::after,
  .at-tabs[data-tabs-orientation="vertical"]:not([data-tabs-variant]) .at-tab[aria-selected="true"]::after {
    transform: scaleX(1);
  }
}

@media (max-width: 480px) {
  .at-section {
    padding-inline: 1rem;
  }

  .at-tabs[data-tabs-variant="pill"] .at-tablist {
    display: flex;
    width: 100%;
  }

  .at-tab {
    padding: 0.5625rem 0.875rem;
    font-size: 0.875rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .at-tab,
  .at-tab::after {
    transition: none;
  }

  .at-panel {
    animation: none;
  }
}
```

## WAI-ARIA Tabs Controller (`frontend/assets/js/aria-tabs.js`)

```javascript
/**
 * Accessible WAI-ARIA Tabs Controller.
 * Implements roving tabindex, horizontal/vertical arrow-key navigation,
 * Home/End shortcuts, optional URL hash deep-linking, and custom events.
 */
(() => {
  'use strict';

  function initTabsInstance(root) {
    if (root.dataset.atInitialized === 'true') return;
    root.dataset.atInitialized = 'true';

    const tablist = root.querySelector('[role="tablist"]');
    const tabs = Array.from(root.querySelectorAll('[role="tab"]'));
    if (!tablist || !tabs.length) return;

    const orientation =
      root.dataset.tabsOrientation === 'vertical' ? 'vertical' : 'horizontal';
    const syncHash = root.dataset.tabsSyncHash === 'true';

    tablist.setAttribute('aria-orientation', orientation);

    const pairs = tabs
      .map((tab) => {
        const panelId = tab.getAttribute('aria-controls');
        const panel = panelId ? document.getElementById(panelId) : null;
        return panel ? { tab, panel } : null;
      })
      .filter(Boolean);

    if (!pairs.length) return;

    function activateTab(targetPair, { focusTab = false, updateHash = true } = {}) {
      pairs.forEach(({ tab, panel }) => {
        const isSelected = tab === targetPair.tab;
        tab.setAttribute('aria-selected', String(isSelected));
        tab.setAttribute('tabindex', isSelected ? '0' : '-1');
        panel.hidden = !isSelected;
      });

      if (focusTab) {
        targetPair.tab.focus();
      }

      if (updateHash && syncHash && targetPair.tab.id && typeof window.history.replaceState === 'function') {
        const url = new URL(window.location.href);
        url.hash = targetPair.tab.id;
        window.history.replaceState(null, '', url.toString());
      }

      root.dispatchEvent(
        new CustomEvent('tabs:change', {
          bubbles: true,
          detail: {
            tabId: targetPair.tab.id,
            panelId: targetPair.panel.id
          }
        })
      );
    }

    pairs.forEach((pair, index) => {
      pair.tab.addEventListener('click', () => {
        activateTab(pair, { focusTab: false, updateHash: true });
      });

      pair.tab.addEventListener('keydown', (event) => {
        const isVertical =
          orientation === 'vertical' && window.innerWidth > 768;
        const prevKey = isVertical ? 'ArrowUp' : 'ArrowLeft';
        const nextKey = isVertical ? 'ArrowDown' : 'ArrowRight';

        let targetIndex = -1;

        if (event.key === nextKey) {
          targetIndex = (index + 1) % pairs.length;
        } else if (event.key === prevKey) {
          targetIndex = (index - 1 + pairs.length) % pairs.length;
        } else if (event.key === 'Home') {
          targetIndex = 0;
        } else if (event.key === 'End') {
          targetIndex = pairs.length - 1;
        }

        if (targetIndex !== -1) {
          event.preventDefault();
          activateTab(pairs[targetIndex], { focusTab: true, updateHash: true });
        }
      });
    });

    let initialPair = null;

    if (syncHash && window.location.hash) {
      const hashId = window.location.hash.slice(1);
      initialPair = pairs.find(({ tab }) => tab.id === hashId) || null;
    }

    if (!initialPair && root.dataset.tabsDefault) {
      initialPair =
        pairs.find(({ tab }) => tab.id === root.dataset.tabsDefault) || null;
    }

    if (!initialPair) {
      initialPair =
        pairs.find(({ tab }) => tab.getAttribute('aria-selected') === 'true') ||
        pairs[0];
    }

    activateTab(initialPair, { focusTab: false, updateHash: false });
  }

  function initAriaTabs() {
    document.querySelectorAll('[data-tabs-root]').forEach(initTabsInstance);
  }

  window.initAriaTabs = initAriaTabs;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAriaTabs);
  } else {
    initAriaTabs();
  }
})();
```

## Accessible Tabs Markup Partial (`frontend/partials/aria-tabs.html`)

```html
<section
  id="tabs-showcase"
  class="at-section"
  aria-labelledby="at-section-heading"
>
  <div class="at-container">
    <header class="at-header">
      <h2 id="at-section-heading" class="at-title">Platform Architecture</h2>
      <p class="at-subtitle">
        Switch between layers using your pointer or keyboard arrow keys.
      </p>
    </header>

    <div
      class="at-tabs"
      data-tabs-root
      data-tabs-orientation="horizontal"
      data-tabs-variant="underline"
      data-tabs-default="tab-frontend"
      data-tabs-sync-hash="false"
    >
      <div class="at-tablist" role="tablist" aria-label="Architecture layers">
        <button
          type="button"
          id="tab-frontend"
          class="at-tab"
          role="tab"
          aria-selected="true"
          aria-controls="panel-frontend"
          tabindex="0"
        >
          <span>Frontend UI</span>
          <span class="at-tab-badge">Static</span>
        </button>

        <button
          type="button"
          id="tab-backend"
          class="at-tab"
          role="tab"
          aria-selected="false"
          aria-controls="panel-backend"
          tabindex="-1"
        >
          <span>Backend API</span>
        </button>

        <button
          type="button"
          id="tab-database"
          class="at-tab"
          role="tab"
          aria-selected="false"
          aria-controls="panel-database"
          tabindex="-1"
        >
          <span>Database Layer</span>
        </button>
      </div>

      <div class="at-panels">
        <div
          id="panel-frontend"
          class="at-panel"
          role="tabpanel"
          aria-labelledby="tab-frontend"
          tabindex="0"
        >
          <h3 class="at-panel-title">Zero-Dependency Frontend Components</h3>
          <p>
            Every UI module is built with semantic HTML5, Master CSS custom properties,
            and Vanilla ES6 JavaScript so it renders cleanly across dark and light modes.
          </p>
          <ul class="at-feature-list">
            <li>Roving tabindex keyboard navigation compliant with W3C WAI-ARIA.</li>
            <li>Horizontal scroll-snap on compact mobile viewports without page overflow.</li>
            <li>Automatic reduced-motion fallbacks for sensitive users.</li>
          </ul>
        </div>

        <div
          id="panel-backend"
          class="at-panel"
          role="tabpanel"
          aria-labelledby="tab-backend"
          tabindex="0"
          hidden
        >
          <h3 class="at-panel-title">Language-Agnostic API Contracts</h3>
          <p>
            Pair these frontend blueprints with Node.js, PHP, Python, or Java backends
            using standardized JSON response envelopes and server-side validation.
          </p>
          <ul class="at-feature-list">
            <li>Consistent error and metadata payloads across all stacks.</li>
            <li>Built-in CSRF, rate-limiting, and authentication middleware patterns.</li>
          </ul>
        </div>

        <div
          id="panel-database"
          class="at-panel"
          role="tabpanel"
          aria-labelledby="tab-database"
          tabindex="0"
          hidden
        >
          <h3 class="at-panel-title">Prepared-Statement Data Persistence</h3>
          <p>
            Schema blueprints use parameterized SQL queries, indexed foreign keys, and
            numbered migration scripts for predictable deployments.
          </p>
          <ul class="at-feature-list">
            <li>Compatible with MySQL, PostgreSQL, and SQLite adapters.</li>
            <li>Role-based access tables ready for multi-tenant applications.</li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

* **`tab_orientation` Slot:** Set `data-tabs-orientation` on `[data-tabs-root]` to `"horizontal"` or `"vertical"`. Vertical tabs automatically switch to `ArrowUp`/`ArrowDown` navigation on desktop and collapse cleanly to a horizontal scrollable strip below `768px`.
* **`tab_variant` Slot:** Set `data-tabs-variant` to `"underline"` for a minimal bottom-border indicator or `"pill"` for a segmented control container.
* **`default_tab_id` Slot:** Set `data-tabs-default` to the `id` of whichever `<button role="tab">` should open initially. Ensure every new tab has a unique `id` matching its panel's `aria-labelledby` and `aria-controls`.
* **`sync_url_hash` Slot:** Set `data-tabs-sync-hash="true"` to synchronize the active tab ID with the browser URL hash (`#tab-backend`) for shareable deep links. Keep it `"false"` if you place multiple tab widgets on the same page.
* **Dynamic Injection & Events:** Call `window.initAriaTabs()` after injecting tab markup dynamically, and listen for the `tabs:change` custom event (`event.detail.tabId`, `event.detail.panelId`) to lazy-load charts or remote content when a panel becomes active.
