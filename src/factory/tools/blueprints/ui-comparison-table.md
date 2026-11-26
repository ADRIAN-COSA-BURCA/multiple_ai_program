---
id: ui-comparison-table
name: Sticky Feature Comparison Matrix
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [plans_array, feature_groups, highlighted_plan_index, sticky_top_offset, enable_diff_toggle]
tags: [comparison-table, matrix, pricing, features, saas, sticky-header, accessibility, responsive]
priority: 70
---

# Sticky Feature Comparison Matrix

A production-grade, zero-dependency feature comparison matrix built with semantic HTML5 `<table>` markup, CSS3, and Vanilla ES6 JavaScript. It includes sticky column headers, grouped feature sections, a highlighted recommended column, accessible SVG status badges (Included, Not Included, Partial/Limit), an interactive "Differences Only" filter switch (`role="switch"`), and an automatic responsive mobile card layout below `768px` with zero horizontal scroll.

## Feature Comparison Matrix Styles (`frontend/assets/css/comparison-table.css`)

```css
/* ==========================================================================
   Sticky Feature Comparison Matrix
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic status colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --ct-sticky-top: 4rem;
  --ct-yes-text: #6ee7b7;
  --ct-yes-bg: rgba(16, 185, 129, 0.14);
  --ct-yes-border: rgba(16, 185, 129, 0.38);
  --ct-no-text: #94a3b8;
  --ct-partial-text: #fcd34d;
  --ct-partial-bg: rgba(245, 158, 11, 0.14);
  --ct-partial-border: rgba(245, 158, 11, 0.38);
  --ct-ease: cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="light"] {
  --ct-yes-text: #047857;
  --ct-yes-bg: rgba(5, 150, 105, 0.1);
  --ct-yes-border: rgba(5, 150, 105, 0.35);
  --ct-no-text: #64748b;
  --ct-partial-text: #b45309;
  --ct-partial-bg: rgba(217, 119, 6, 0.1);
  --ct-partial-border: rgba(217, 119, 6, 0.35);
}

.ct-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.ct-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
}

/* Header & Differences-Only Toolbar */
.ct-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.ct-header-copy {
  max-width: 42rem;
}

.ct-eyebrow {
  margin: 0 0 0.5rem;
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
}

.ct-title {
  margin: 0 0 0.625rem;
  font-size: clamp(1.75rem, 3.2vw, 2.5rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.ct-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

/* Differences-Only Toggle Control */
.ct-diff-control {
  display: inline-flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5625rem 0.9375rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}

.ct-matrix[data-ct-enable-diff="false"] .ct-diff-control {
  display: none;
}

.ct-diff-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text);
  cursor: pointer;
  user-select: none;
}

.ct-switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 2.875rem;
  height: 1.625rem;
  padding: 0.1875rem;
  border-radius: 9999px;
  border: 1px solid var(--border);
  background-color: var(--surface-hover);
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 180ms ease, border-color 180ms ease;
}

.ct-switch:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.ct-switch[aria-checked="true"] {
  background-color: var(--primary);
  border-color: var(--primary);
}

.ct-switch-thumb {
  width: 1.125rem;
  height: 1.125rem;
  border-radius: 9999px;
  background-color: #ffffff;
  box-shadow: var(--shadow-sm);
  transform: translateX(0);
  transition: transform 200ms var(--ct-ease);
}

.ct-switch[aria-checked="true"] .ct-switch-thumb {
  transform: translateX(1.25rem);
}

/* Table Shell */
.ct-table-shell {
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.ct-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  table-layout: fixed;
}

/* Sticky Column Headers */
.ct-table thead th {
  position: sticky;
  top: var(--ct-sticky-top);
  z-index: 10;
  padding: 1.375rem 1rem;
  vertical-align: bottom;
  text-align: center;
  background-color: var(--surface);
  border-bottom: 1px solid var(--border);
  color: var(--text);
}

.ct-table thead th:first-child {
  width: 34%;
  text-align: left;
  padding-left: 1.5rem;
  border-top-left-radius: 1.25rem;
}

.ct-table thead th:last-child {
  border-top-right-radius: 1.25rem;
}

/* Highlighted Recommended Column */
.ct-table th.is-featured,
.ct-table td.is-featured {
  background-color: color-mix(in srgb, var(--primary) 10%, var(--card-bg));
  border-inline: 1px solid color-mix(in srgb, var(--primary) 35%, var(--border));
}

.ct-table thead th.is-featured {
  background-color: color-mix(in srgb, var(--primary) 18%, var(--surface));
  border-top: 2px solid var(--primary);
}

.ct-plan-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.1875rem 0.625rem;
  margin-bottom: 0.5rem;
  border-radius: 9999px;
  background-color: var(--primary);
  color: #ffffff;
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.ct-plan-name {
  display: block;
  font-size: 1.0625rem;
  font-weight: 800;
  color: var(--text);
  line-height: 1.25;
}

.ct-plan-price {
  display: block;
  margin-top: 0.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--text-muted);
}

.ct-plan-cta {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.125rem;
  margin-top: 0.75rem;
  padding: 0.375rem 0.875rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: var(--bg);
  color: var(--text);
  font-size: 0.8125rem;
  font-weight: 600;
  text-decoration: none;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.ct-plan-cta:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

.ct-plan-cta:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.ct-table thead th.is-featured .ct-plan-cta {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.ct-table thead th.is-featured .ct-plan-cta:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

/* Feature Group Header Row */
.ct-group-row th {
  padding: 0.875rem 1.5rem;
  text-align: left;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
  background-color: var(--surface);
  border-bottom: 1px solid var(--border);
}

.ct-group-row[hidden] {
  display: none;
}

/* Feature Data Rows */
.ct-feature-row {
  transition: background-color 150ms ease;
}

.ct-feature-row:hover {
  background-color: color-mix(in srgb, var(--surface-hover) 55%, transparent);
}

.ct-feature-row[hidden] {
  display: none;
}

.ct-feature-row th[scope="row"] {
  padding: 1rem 1rem 1rem 1.5rem;
  text-align: left;
  font-weight: 600;
  font-size: 0.9375rem;
  line-height: 1.45;
  color: var(--text);
  border-bottom: 1px solid var(--border);
}

.ct-feature-note {
  display: block;
  margin-top: 0.1875rem;
  font-size: 0.8125rem;
  font-weight: 400;
  color: var(--text-subtle);
}

.ct-feature-row td {
  padding: 1rem;
  text-align: center;
  vertical-align: middle;
  border-bottom: 1px solid var(--border);
  font-size: 0.875rem;
  color: var(--text-muted);
}

.ct-table tbody tr:last-child th,
.ct-table tbody tr:last-child td {
  border-bottom: none;
}

/* Status Badges (Check / Cross / Partial) */
.ct-status {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  font-weight: 600;
}

.ct-status--yes {
  width: 1.875rem;
  height: 1.875rem;
  border-radius: 9999px;
  background-color: var(--ct-yes-bg);
  border: 1px solid var(--ct-yes-border);
  color: var(--ct-yes-text);
}

.ct-status--no {
  width: 1.875rem;
  height: 1.875rem;
  border-radius: 9999px;
  color: var(--ct-no-text);
}

.ct-status--partial {
  padding: 0.25rem 0.625rem;
  border-radius: 9999px;
  background-color: var(--ct-partial-bg);
  border: 1px solid var(--ct-partial-border);
  color: var(--ct-partial-text);
  font-size: 0.8125rem;
  line-height: 1.2;
}

.ct-sr-only {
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

/* ==========================================================================
   Tablet & Mobile Responsive Card Fallback (<= 768px, Zero Horizontal Scroll)
   ========================================================================== */

@media (max-width: 768px) {
  .ct-table-shell {
    background: transparent;
    border: none;
    box-shadow: none;
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
  }

  .ct-table,
  .ct-table thead,
  .ct-table tbody,
  .ct-table tr,
  .ct-table th,
  .ct-table td {
    display: block;
    width: 100%;
    box-sizing: border-box;
  }

  /* Transform column headers into a compact plan summary strip */
  .ct-table thead {
    margin-bottom: 1.25rem;
  }

  .ct-table thead tr {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.625rem;
  }

  .ct-table thead th:first-child {
    display: none;
  }

  .ct-table thead th {
    position: static;
    padding: 0.875rem 0.5rem;
    border: 1px solid var(--glass-border);
    border-radius: 0.875rem;
    background-color: var(--card-bg);
  }

  .ct-table thead th:last-child {
    border-top-right-radius: 0.875rem;
  }

  .ct-plan-cta {
    width: 100%;
    padding-inline: 0.5rem;
  }

  /* Group Header Banner */
  .ct-group-row {
    margin: 1.5rem 0 0.75rem;
  }

  .ct-group-row th {
    padding: 0.5rem 0.25rem;
    background: transparent;
    border-bottom: 1px solid var(--border);
  }

  /* Transform each feature row into an accessible stacked card */
  .ct-feature-row {
    margin-bottom: 0.875rem;
    border-radius: 0.875rem;
    background-color: var(--card-bg);
    border: 1px solid var(--glass-border);
    box-shadow: var(--shadow-sm);
    overflow: hidden;
  }

  .ct-feature-row th[scope="row"] {
    padding: 0.875rem 1rem;
    background-color: var(--surface);
    border-bottom: 1px solid var(--border);
  }

  .ct-feature-row td {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.75rem 1rem;
    text-align: right;
    border-inline: none;
  }

  .ct-feature-row td.is-featured {
    border-inline: none;
    border-left: 3px solid var(--primary);
  }

  .ct-feature-row td::before {
    content: attr(data-ct-plan);
    font-size: 0.875rem;
    font-weight: 700;
    color: var(--text);
    text-align: left;
  }

  .ct-feature-row td:last-child {
    border-bottom: none;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .ct-section {
    padding-inline: 1rem;
  }

  .ct-diff-control {
    width: 100%;
    justify-content: space-between;
    box-sizing: border-box;
  }

  .ct-table thead tr {
    grid-template-columns: 1fr;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .ct-switch,
  .ct-switch-thumb,
  .ct-plan-cta,
  .ct-feature-row {
    transition: none;
  }
}
```

## Comparison Table Controller (`frontend/assets/js/comparison-table.js`)

```javascript
/**
 * Sticky Feature Comparison Matrix Controller.
 * Manages the accessible "Show Differences Only" toggle, automatically hides
 * feature groups when all child rows are filtered out, and announces changes
 * to assistive technologies via an aria-live="polite" region.
 */
(() => {
  'use strict';

  function getCellSignature(cell) {
    if (cell.dataset.ctValue !== undefined) {
      return cell.dataset.ctValue.trim().toLowerCase();
    }
    return (cell.textContent || '').replace(/\s+/g, ' ').trim().toLowerCase();
  }

  function initComparisonMatrix(root) {
    if (root.dataset.ctInitialized === 'true') return;
    root.dataset.ctInitialized = 'true';

    const switchBtn = root.querySelector('[data-ct-diff-switch]');
    const diffLabel = root.querySelector('[data-ct-diff-label]');
    const featureRows = Array.from(root.querySelectorAll('[data-ct-feature-row]'));
    const groupRows = Array.from(root.querySelectorAll('[data-ct-group-row]'));
    const statusRegion = root.querySelector('[data-ct-status]');

    if (!switchBtn || !featureRows.length) return;

    // Pre-compute whether each feature row has differences across plan columns
    const rowMeta = featureRows.map((row) => {
      const cells = Array.from(row.querySelectorAll('td'));
      const values = new Set(cells.map(getCellSignature));
      return {
        row,
        groupId: row.dataset.ctGroup || '',
        hasDifference: values.size > 1
      };
    });

    function applyDiffFilter(diffOnly, announce = true) {
      switchBtn.setAttribute('aria-checked', String(diffOnly));
      root.setAttribute('data-ct-diff-only', String(diffOnly));

      let visibleCount = 0;

      rowMeta.forEach(({ row, hasDifference }) => {
        const shouldHide = diffOnly && !hasDifference;
        row.hidden = shouldHide;
        if (!shouldHide) visibleCount += 1;
      });

      // Hide group header rows if all rows in that group are hidden
      groupRows.forEach((groupRow) => {
        const groupId = groupRow.dataset.ctGroupRow || '';
        const hasVisibleChild = rowMeta.some(
          ({ row, groupId: rowGroup }) => rowGroup === groupId && !row.hidden
        );
        groupRow.hidden = !hasVisibleChild;
      });

      if (announce && statusRegion) {
        statusRegion.textContent = diffOnly
          ? `Showing ${visibleCount} features that differ across plans.`
          : `Showing all ${visibleCount} features.`;
      }

      root.dispatchEvent(
        new CustomEvent('ct:filter', {
          bubbles: true,
          detail: { diffOnly, visibleCount, totalCount: rowMeta.length }
        })
      );
    }

    const toggleDiff = () => {
      const isCurrentlyOn = switchBtn.getAttribute('aria-checked') === 'true';
      applyDiffFilter(!isCurrentlyOn, true);
    };

    switchBtn.addEventListener('click', toggleDiff);

    if (diffLabel) {
      diffLabel.addEventListener('click', toggleDiff);
    }

    applyDiffFilter(false, false);
  }

  function initComparisonTable() {
    document.querySelectorAll('[data-ct-root]').forEach(initComparisonMatrix);
  }

  window.initComparisonTable = initComparisonTable;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initComparisonTable);
  } else {
    initComparisonTable();
  }
})();
```

## Feature Comparison Matrix Partial (`frontend/partials/comparison-table.html`)

```html
<!--
  Configurable attribute on [data-ct-root]:
  - data-ct-enable-diff: "true" | "false" (controls the "Differences Only" toggle)
  Each <td> requires data-ct-plan="Plan Name" for the mobile card fallback and
  data-ct-value="..." for accurate differences-only comparison.
-->
<section
  id="compare"
  class="ct-section"
  aria-labelledby="ct-heading"
>
  <div class="ct-container">
    <div class="ct-matrix" data-ct-root data-ct-enable-diff="true">
      <header class="ct-header">
        <div class="ct-header-copy">
          <p class="ct-eyebrow">Side-by-Side Breakdown</p>
          <h2 id="ct-heading" class="ct-title">Compare Plan Capabilities</h2>
          <p class="ct-subtitle">
            Inspect every feature across tiers or toggle differences only to focus on what changes as you upgrade.
          </p>
        </div>

        <div class="ct-diff-control">
          <span class="ct-diff-label" data-ct-diff-label>Show differences only</span>
          <button
            type="button"
            class="ct-switch"
            role="switch"
            aria-checked="false"
            aria-label="Show differences only"
            data-ct-diff-switch
          >
            <span class="ct-switch-thumb" aria-hidden="true"></span>
          </button>
        </div>
      </header>

      <div class="ct-table-shell">
        <table class="ct-table" aria-describedby="ct-heading">
          <thead>
            <tr>
              <th scope="col">Features</th>
              <th scope="col">
                <span class="ct-plan-name">Starter</span>
                <span class="ct-plan-price">$19 / mo</span>
                <a href="#signup-starter" class="ct-plan-cta">Choose Starter</a>
              </th>
              <th scope="col" class="is-featured">
                <span class="ct-plan-badge">Recommended</span>
                <span class="ct-plan-name">Pro</span>
                <span class="ct-plan-price">$49 / mo</span>
                <a href="#signup-pro" class="ct-plan-cta">Choose Pro</a>
              </th>
              <th scope="col">
                <span class="ct-plan-name">Enterprise</span>
                <span class="ct-plan-price">$129 / mo</span>
                <a href="#contact-sales" class="ct-plan-cta">Contact Sales</a>
              </th>
            </tr>
          </thead>

          <tbody>
            <!-- Group 1: Core Platform -->
            <tr class="ct-group-row" data-ct-group-row="core">
              <th colspan="4" scope="colgroup">Core Platform</th>
            </tr>

            <tr class="ct-feature-row" data-ct-feature-row data-ct-group="core">
              <th scope="row">
                WCAG 2.1 AA Blueprints
                <span class="ct-feature-note">Accessible HTML5, CSS3 &amp; Vanilla JS modules</span>
              </th>
              <td data-ct-plan="Starter" data-ct-value="included">
                <span class="ct-status ct-status--yes">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                  <span class="ct-sr-only">Included</span>
                </span>
              </td>
              <td class="is-featured" data-ct-plan="Pro" data-ct-value="included">
                <span class="ct-status ct-status--yes">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                  <span class="ct-sr-only">Included</span>
                </span>
              </td>
              <td data-ct-plan="Enterprise" data-ct-value="included">
                <span class="ct-status ct-status--yes">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                  <span class="ct-sr-only">Included</span>
                </span>
              </td>
            </tr>

            <tr class="ct-feature-row" data-ct-feature-row data-ct-group="core">
              <th scope="row">
                Active Projects
                <span class="ct-feature-note">Concurrent workspaces &amp; deployments</span>
              </th>
              <td data-ct-plan="Starter" data-ct-value="up to 3">
                <span class="ct-status ct-status--partial">Up to 3</span>
              </td>
              <td class="is-featured" data-ct-plan="Pro" data-ct-value="unlimited">
                <span class="ct-status ct-status--partial">Unlimited</span>
              </td>
              <td data-ct-plan="Enterprise" data-ct-value="unlimited">
                <span class="ct-status ct-status--partial">Unlimited</span>
              </td>
            </tr>

            <tr class="ct-feature-row" data-ct-feature-row data-ct-group="core">
              <th scope="row">
                Full-Stack Backend Templates
                <span class="ct-feature-note">Node.js, PHP, Python &amp; SQL schemas</span>
              </th>
              <td data-ct-plan="Starter" data-ct-value="not-included">
                <span class="ct-status ct-status--no">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                  </svg>
                  <span class="ct-sr-only">Not included</span>
                </span>
              </td>
              <td class="is-featured" data-ct-plan="Pro" data-ct-value="included">
                <span class="ct-status ct-status--yes">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                  <span class="ct-sr-only">Included</span>
                </span>
              </td>
              <td data-ct-plan="Enterprise" data-ct-value="included">
                <span class="ct-status ct-status--yes">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                  <span class="ct-sr-only">Included</span>
                </span>
              </td>
            </tr>

            <!-- Group 2: Security & Support -->
            <tr class="ct-group-row" data-ct-group-row="security">
              <th colspan="4" scope="colgroup">Security &amp; Support</th>
            </tr>

            <tr class="ct-feature-row" data-ct-feature-row data-ct-group="security">
              <th scope="row">
                Private Blueprint Vault &amp; SSO
                <span class="ct-feature-note">SAML 2.0, RBAC &amp; audit logs</span>
              </th>
              <td data-ct-plan="Starter" data-ct-value="not-included">
                <span class="ct-status ct-status--no">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                  </svg>
                  <span class="ct-sr-only">Not included</span>
                </span>
              </td>
              <td class="is-featured" data-ct-plan="Pro" data-ct-value="add-on">
                <span class="ct-status ct-status--partial">Add-on</span>
              </td>
              <td data-ct-plan="Enterprise" data-ct-value="included">
                <span class="ct-status ct-status--yes">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                  <span class="ct-sr-only">Included</span>
                </span>
              </td>
            </tr>

            <tr class="ct-feature-row" data-ct-feature-row data-ct-group="security">
              <th scope="row">
                Support Response SLA
                <span class="ct-feature-note">Guaranteed engineering response window</span>
              </th>
              <td data-ct-plan="Starter" data-ct-value="community">
                <span class="ct-status ct-status--partial">Community</span>
              </td>
              <td class="is-featured" data-ct-plan="Pro" data-ct-value="24h email">
                <span class="ct-status ct-status--partial">24h Email</span>
              </td>
              <td data-ct-plan="Enterprise" data-ct-value="4h dedicated">
                <span class="ct-status ct-status--partial">4h Dedicated</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <span class="ct-sr-only" role="status" aria-live="polite" data-ct-status></span>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

* **`plans_array` Slot:** Update the `<thead>` plan columns (name, price, CTA) and mirror each plan's display name in the `data-ct-plan` attribute on every `<td>` so the `<= 768px` mobile card layout labels each row accurately.
* **`feature_groups` Slot:** Add `<tr class="ct-group-row" data-ct-group-row="group-slug">` headers (setting `colspan` to total columns) and tag child feature rows with matching `data-ct-group="group-slug"`.
* **`highlighted_plan_index` Slot:** Move the `is-featured` class and `<span class="ct-plan-badge">Recommended</span>` to whichever column (`<th>` and matching `<td>` cells) you want highlighted.
* **`sticky_top_offset` Slot:** Adjust `--ct-sticky-top` in `comparison-table.css` (default `4rem`) to match the scrolled height of your site's sticky header so column headers dock seamlessly underneath it.
* **`enable_diff_toggle` Slot:** Set `data-ct-enable-diff="false"` on `[data-ct-root]` to hide the "Show differences only" switch, or keep it `"true"` and ensure every `<td>` carries a consistent `data-ct-value` string.
* **Dynamic Injection Hook:** Call `window.initComparisonTable()` if the comparison matrix is injected asynchronously into the DOM.
