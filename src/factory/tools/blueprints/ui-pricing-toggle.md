---
id: ui-pricing-toggle
name: Pricing Table with Monthly/Annual Toggle
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [currency_symbol, discount_badge_text, default_billing_period, highlighted_tier_index]
tags: [pricing, pricing-table, billing-toggle, switch, saas, accessibility, responsive]
priority: 78
---

# Pricing Table with Monthly/Annual Toggle

A production-grade, zero-dependency SaaS pricing section built with pure HTML5, CSS3, and Vanilla ES6 JavaScript. It pairs an accessible `role="switch"` billing toggle (`aria-checked` + `aria-live="polite"` announcements) with a responsive 3-tier glassmorphism card grid that updates prices and billing notes instantaneously without DOM re-rendering.

## Pricing Table & Toggle Styles (`frontend/assets/css/pricing-toggle.css`)

```css
/* ==========================================================================
   Pricing Table with Monthly/Annual Toggle
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.pt-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.pt-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
}

.pt-header {
  text-align: center;
  max-width: 42rem;
  margin: 0 auto clamp(2.5rem, 4vw, 3.5rem);
}

.pt-title {
  margin: 0 0 0.75rem;
  font-size: clamp(1.75rem, 3.4vw, 2.625rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.pt-subtitle {
  margin: 0 0 2rem;
  font-size: 1.0625rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.pt-toggle-wrap {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 0.875rem;
  padding: 0.5rem 1rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}

.pt-period-label {
  font-size: 0.9375rem;
  font-weight: 600;
  color: var(--text-muted);
  cursor: pointer;
  user-select: none;
  transition: color 180ms ease;
}

.pt-period-label.is-active {
  color: var(--text);
}

.pt-switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 3.25rem;
  height: 1.875rem;
  padding: 0.1875rem;
  border-radius: 9999px;
  border: 1px solid var(--border);
  background-color: var(--surface-hover);
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 200ms ease, border-color 200ms ease;
}

.pt-switch:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pt-switch[aria-checked="true"] {
  background-color: var(--primary);
  border-color: var(--primary);
}

.pt-switch-thumb {
  width: 1.375rem;
  height: 1.375rem;
  border-radius: 9999px;
  background-color: #ffffff;
  box-shadow: var(--shadow-sm);
  transform: translateX(0);
  transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1);
}

.pt-switch[aria-checked="true"] .pt-switch-thumb {
  transform: translateX(1.375rem);
}

.pt-save-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.25rem 0.625rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 16%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 45%, transparent);
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.pt-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.5rem;
  align-items: stretch;
}

.pt-card {
  position: relative;
  display: flex;
  flex-direction: column;
  padding: 2rem;
  border-radius: 1.25rem;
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

.pt-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
}

.pt-card--featured {
  border-color: var(--primary);
  box-shadow:
    var(--shadow-lg),
    0 0 0 1px color-mix(in srgb, var(--primary) 35%, transparent);
  background:
    radial-gradient(circle at top right, color-mix(in srgb, var(--primary) 16%, transparent), transparent 58%),
    var(--card-bg);
}

.pt-popular-pill {
  position: absolute;
  top: -0.8125rem;
  right: 1.5rem;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  background-color: var(--primary);
  color: #ffffff;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  box-shadow: var(--shadow-sm);
}

.pt-tier-name {
  margin: 0 0 0.5rem;
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text);
}

.pt-tier-desc {
  margin: 0 0 1.5rem;
  font-size: 0.9375rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.pt-price-row {
  display: flex;
  align-items: baseline;
  gap: 0.25rem;
  margin-bottom: 0.375rem;
}

.pt-currency {
  font-size: 1.375rem;
  font-weight: 700;
  color: var(--text-muted);
}

.pt-amount {
  font-size: clamp(2.25rem, 3.6vw, 3rem);
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  color: var(--text);
}

.pt-unit {
  font-size: 0.9375rem;
  color: var(--text-subtle);
}

.pt-billing-note {
  margin: 0 0 1.75rem;
  min-height: 1.35em;
  font-size: 0.8125rem;
  color: var(--text-subtle);
}

.pt-cta {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 2.875rem;
  padding: 0.75rem 1.25rem;
  margin-bottom: 1.75rem;
  border-radius: 0.625rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  box-sizing: border-box;
  transition: background-color 180ms ease, border-color 180ms ease, transform 160ms ease;
}

.pt-cta:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  transform: translateY(-1px);
}

.pt-cta:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.pt-card--featured .pt-cta {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.pt-card--featured .pt-cta:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
}

.pt-features {
  list-style: none;
  margin: 0;
  padding: 1.5rem 0 0;
  border-top: 1px solid var(--border);
  display: grid;
  gap: 0.75rem;
  flex: 1 1 auto;
}

.pt-feature-item {
  display: flex;
  align-items: flex-start;
  gap: 0.625rem;
  font-size: 0.9375rem;
  line-height: 1.45;
  color: var(--text-muted);
}

.pt-feature-icon {
  width: 1.125rem;
  height: 1.125rem;
  margin-top: 0.125rem;
  flex-shrink: 0;
  color: var(--accent);
}

.pt-sr-only {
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
  .pt-grid {
    grid-template-columns: 1fr;
    max-width: 30rem;
    margin-inline: auto;
  }
}

@media (max-width: 480px) {
  .pt-section {
    padding-inline: 1rem;
  }

  .pt-card {
    padding: 1.5rem;
  }

  .pt-toggle-wrap {
    border-radius: 1rem;
    padding: 0.625rem 0.875rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .pt-switch,
  .pt-switch-thumb,
  .pt-card,
  .pt-cta {
    transition: none;
  }

  .pt-card:hover,
  .pt-cta:hover {
    transform: none;
  }
}
```

## Billing Toggle Controller (`frontend/assets/js/pricing-toggle.js`)

```javascript
/**
 * Accessible Monthly / Annual Pricing Toggle Controller.
 * Swaps prices and billing notes via data attributes without DOM re-rendering.
 */
(() => {
  'use strict';

  function initPricingSection(root) {
    if (root.dataset.ptInitialized === 'true') return;
    root.dataset.ptInitialized = 'true';

    const switchBtn = root.querySelector('[data-pt-switch]');
    const monthlyLabel = root.querySelector('[data-pt-label="monthly"]');
    const annualLabel = root.querySelector('[data-pt-label="annual"]');
    const statusRegion = root.querySelector('[data-pt-status]');
    const priceEls = root.querySelectorAll('[data-pt-price]');
    const noteEls = root.querySelectorAll('[data-pt-note]');

    if (!switchBtn) return;

    function applyPeriod(period, announce = true) {
      const isAnnual = period === 'annual';

      switchBtn.setAttribute('aria-checked', String(isAnnual));
      root.setAttribute('data-pt-period', isAnnual ? 'annual' : 'monthly');

      if (monthlyLabel) monthlyLabel.classList.toggle('is-active', !isAnnual);
      if (annualLabel) annualLabel.classList.toggle('is-active', isAnnual);

      priceEls.forEach((el) => {
        const nextVal = isAnnual ? el.dataset.annual : el.dataset.monthly;
        if (typeof nextVal === 'string') {
          el.textContent = nextVal;
        }
      });

      noteEls.forEach((el) => {
        const nextNote = isAnnual ? el.dataset.noteAnnual : el.dataset.noteMonthly;
        if (typeof nextNote === 'string') {
          el.textContent = nextNote;
        }
      });

      if (announce && statusRegion) {
        statusRegion.textContent = isAnnual
          ? 'Showing annual billing prices.'
          : 'Showing monthly billing prices.';
      }

      root.dispatchEvent(
        new CustomEvent('pt:change', {
          bubbles: true,
          detail: { period: isAnnual ? 'annual' : 'monthly' }
        })
      );
    }

    switchBtn.addEventListener('click', () => {
      const isCurrentlyAnnual = switchBtn.getAttribute('aria-checked') === 'true';
      applyPeriod(isCurrentlyAnnual ? 'monthly' : 'annual', true);
    });

    if (monthlyLabel) {
      monthlyLabel.addEventListener('click', () => applyPeriod('monthly', true));
    }

    if (annualLabel) {
      annualLabel.addEventListener('click', () => applyPeriod('annual', true));
    }

    const defaultPeriod = root.getAttribute('data-pt-default') === 'annual' ? 'annual' : 'monthly';
    applyPeriod(defaultPeriod, false);
  }

  function initPricingToggle() {
    document.querySelectorAll('[data-pt-root]').forEach(initPricingSection);
  }

  window.initPricingToggle = initPricingToggle;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initPricingToggle);
  } else {
    initPricingToggle();
  }
})();
```

## Pricing Table Markup Partial (`frontend/partials/pricing-toggle.html`)

```html
<section
  id="pricing"
  class="pt-section"
  data-pt-root
  data-pt-default="annual"
  aria-labelledby="pt-heading"
>
  <div class="pt-container">
    <header class="pt-header">
      <h2 id="pt-heading" class="pt-title">Simple, Transparent Pricing</h2>
      <p class="pt-subtitle">
        Start free and scale as your team grows. Switch between monthly and annual billing anytime.
      </p>

      <div class="pt-toggle-wrap">
        <span class="pt-period-label" data-pt-label="monthly">Monthly</span>

        <button
          type="button"
          class="pt-switch"
          role="switch"
          aria-checked="true"
          aria-label="Toggle annual billing"
          data-pt-switch
        >
          <span class="pt-switch-thumb" aria-hidden="true"></span>
        </button>

        <span class="pt-period-label is-active" data-pt-label="annual">Annual</span>
        <span class="pt-save-badge">Save 20%</span>
      </div>

      <span class="pt-sr-only" role="status" aria-live="polite" data-pt-status></span>
    </header>

    <div class="pt-grid">
      <article class="pt-card">
        <h3 class="pt-tier-name">Starter</h3>
        <p class="pt-tier-desc">Essential tools for solo builders and small static sites.</p>

        <div class="pt-price-row">
          <span class="pt-currency">$</span>
          <span class="pt-amount" data-pt-price data-monthly="19" data-annual="15">15</span>
          <span class="pt-unit">/mo</span>
        </div>
        <p
          class="pt-billing-note"
          data-pt-note
          data-note-monthly="Billed monthly"
          data-note-annual="Billed $180 annually"
        >Billed $180 annually</p>

        <a href="#signup-starter" class="pt-cta">Start with Starter</a>

        <ul class="pt-features">
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Up to 3 active projects</span>
          </li>
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Core static UI blueprints</span>
          </li>
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Community support</span>
          </li>
        </ul>
      </article>

      <article class="pt-card pt-card--featured">
        <span class="pt-popular-pill">Most Popular</span>
        <h3 class="pt-tier-name">Pro</h3>
        <p class="pt-tier-desc">Full-stack automation and custom themes for growing teams.</p>

        <div class="pt-price-row">
          <span class="pt-currency">$</span>
          <span class="pt-amount" data-pt-price data-monthly="49" data-annual="39">39</span>
          <span class="pt-unit">/mo</span>
        </div>
        <p
          class="pt-billing-note"
          data-pt-note
          data-note-monthly="Billed monthly"
          data-note-annual="Billed $468 annually"
        >Billed $468 annually</p>

        <a href="#signup-pro" class="pt-cta">Get Started with Pro</a>

        <ul class="pt-features">
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Unlimited projects &amp; exports</span>
          </li>
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Full-stack API &amp; database blueprints</span>
          </li>
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Priority email &amp; chat support</span>
          </li>
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Custom design token presets</span>
          </li>
        </ul>
      </article>

      <article class="pt-card">
        <h3 class="pt-tier-name">Enterprise</h3>
        <p class="pt-tier-desc">Dedicated infrastructure, RBAC compliance, and SLA guarantees.</p>

        <div class="pt-price-row">
          <span class="pt-currency">$</span>
          <span class="pt-amount" data-pt-price data-monthly="129" data-annual="99">99</span>
          <span class="pt-unit">/mo</span>
        </div>
        <p
          class="pt-billing-note"
          data-pt-note
          data-note-monthly="Billed monthly"
          data-note-annual="Billed $1,188 annually"
        >Billed $1,188 annually</p>

        <a href="#contact-sales" class="pt-cta">Contact Sales</a>

        <ul class="pt-features">
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Everything in Pro</span>
          </li>
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Private blueprint vault &amp; SSO</span>
          </li>
          <li class="pt-feature-item">
            <svg class="pt-feature-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="20 6 9 17 4 12"></polyline>
            </svg>
            <span>Dedicated solution architect</span>
          </li>
        </ul>
      </article>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`currency_symbol` Slot:** Replace `$` inside `.pt-currency` and the `data-note-annual` text with your target currency (e.g., `£`, `€`, `¥`).
- **`discount_badge_text` Slot:** Update the text inside `.pt-save-badge` (default `Save 20%`) to match your actual annual discount percentage.
- **`default_billing_period` Slot:** Set `data-pt-default` on `<section class="pt-section" data-pt-root>` to `"annual"` or `"monthly"` to control the initial state on page load.
- **`highlighted_tier_index` Slot:** Move the `pt-card--featured` class and `<span class="pt-popular-pill">Most Popular</span>` element to whichever `<article class="pt-card">` you want to emphasize.
- **Dynamic Injection Hook:** If the pricing partial is injected asynchronously into the DOM, call `window.initPricingToggle()` immediately after insertion. Listen for the `pt:change` custom event (`event.detail.period`) if checkout links need to append `?billing=annual`.
