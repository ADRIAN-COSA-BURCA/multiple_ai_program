---
id: ui-stats-counter
name: Animated KPI & Social-Proof Stats Counter
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [layout_variant, animation_duration_ms, locale, metrics_count]
tags: [stats, counter, kpi, metrics, social-proof, intersection-observer, accessibility, responsive]
priority: 74
---

# Animated KPI & Social-Proof Stats Counter

A production-grade, zero-dependency KPI and social-proof metrics strip built with semantic HTML5, CSS3, and Vanilla ES6 JavaScript. Final metric values are rendered in the HTML by default for SEO, zero-JS resilience, and instant `prefers-reduced-motion: reduce` fallback. When motion is permitted, a single `IntersectionObserver` triggers a smooth one-time `requestAnimationFrame` count-up using `Intl.NumberFormat` and `tabular-nums` so digits never jitter horizontally.

## Stats Counter Styles (`frontend/assets/css/stats-counter.css`)

```css
/* ==========================================================================
   Animated KPI & Social-Proof Stats Counter
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.sc-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3rem, 6vw, 5.5rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.sc-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
}

.sc-header {
  text-align: center;
  max-width: 42rem;
  margin: 0 auto clamp(2rem, 4vw, 3rem);
}

.sc-eyebrow {
  margin: 0 0 0.5rem;
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
}

.sc-title {
  margin: 0 0 0.625rem;
  font-size: clamp(1.625rem, 3vw, 2.375rem);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.sc-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.sc-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1.25rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.sc-stats[data-sc-variant="glass-cards"] .sc-item,
.sc-stats:not([data-sc-variant]) .sc-item {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.5rem;
  padding: 1.75rem 1.5rem;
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

.sc-stats[data-sc-variant="glass-cards"] .sc-item:hover,
.sc-stats:not([data-sc-variant]) .sc-item:hover {
  transform: translateY(-3px);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-lg);
}

.sc-stats[data-sc-variant="divider-strip"] .sc-grid {
  gap: 0;
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  overflow: hidden;
}

.sc-stats[data-sc-variant="divider-strip"] .sc-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 0.375rem;
  padding: 2rem 1.5rem;
  position: relative;
}

.sc-stats[data-sc-variant="divider-strip"] .sc-item:not(:last-child) {
  border-right: 1px solid var(--border);
}

.sc-icon-wrap {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.375rem;
  height: 2.375rem;
  margin-bottom: 0.375rem;
  border-radius: 0.625rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--accent);
}

.sc-value {
  margin: 0;
  font-size: clamp(2rem, 3.6vw, 2.875rem);
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.03em;
  font-variant-numeric: tabular-nums;
  background: linear-gradient(120deg, var(--text) 30%, var(--accent));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.sc-label {
  margin: 0;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.35;
  color: var(--text);
}

.sc-detail {
  margin: 0;
  font-size: 0.8125rem;
  line-height: 1.5;
  color: var(--text-subtle);
}

@media (max-width: 768px) {
  .sc-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .sc-stats[data-sc-variant="divider-strip"] .sc-item:not(:last-child) {
    border-right: none;
  }

  .sc-stats[data-sc-variant="divider-strip"] .sc-item:nth-child(odd) {
    border-right: 1px solid var(--border);
  }

  .sc-stats[data-sc-variant="divider-strip"] .sc-item:nth-child(-n + 2) {
    border-bottom: 1px solid var(--border);
  }
}

@media (max-width: 480px) {
  .sc-section {
    padding-inline: 1rem;
  }

  .sc-grid {
    grid-template-columns: 1fr;
  }

  .sc-stats[data-sc-variant="glass-cards"] .sc-item,
  .sc-stats:not([data-sc-variant]) .sc-item {
    padding: 1.375rem 1.25rem;
  }

  .sc-stats[data-sc-variant="divider-strip"] .sc-item {
    padding: 1.5rem 1.25rem;
    border-right: none !important;
    border-bottom: 1px solid var(--border);
  }

  .sc-stats[data-sc-variant="divider-strip"] .sc-item:last-child {
    border-bottom: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sc-stats[data-sc-variant="glass-cards"] .sc-item,
  .sc-stats:not([data-sc-variant]) .sc-item {
    transition: none;
  }

  .sc-stats[data-sc-variant="glass-cards"] .sc-item:hover,
  .sc-stats:not([data-sc-variant]) .sc-item:hover {
    transform: none;
  }
}
```

## Stats Counter Controller (`frontend/assets/js/stats-counter.js`)

```javascript
/**
 * Accessible Animated KPI & Social-Proof Stats Counter.
 * Triggers a single ease-out cubic animation when scrolled into view,
 * formats values with Intl.NumberFormat, and falls back instantly
 * under prefers-reduced-motion: reduce.
 */
(() => {
  'use strict';

  function prefersReducedMotion() {
    return (
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function easeOutCubic(progress) {
    return 1 - Math.pow(1 - progress, 3);
  }

  function formatMetricValue(value, { decimals, locale, prefix, suffix }) {
    let formatted;
    try {
      formatted = new Intl.NumberFormat(locale, {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
      }).format(value);
    } catch {
      formatted = value.toFixed(decimals);
    }
    return `${prefix}${formatted}${suffix}`;
  }

  function animateCounter(el, { duration, locale }) {
    const target = Number.parseFloat(el.dataset.scTarget || '');
    if (!Number.isFinite(target)) return;

    const decimalsRaw = Number.parseInt(el.dataset.scDecimals || '0', 10);
    const decimals = Number.isInteger(decimalsRaw) && decimalsRaw >= 0 ? decimalsRaw : 0;
    const prefix = el.dataset.scPrefix || '';
    const suffix = el.dataset.scSuffix || '';
    const formatOpts = { decimals, locale, prefix, suffix };

    const finalText = formatMetricValue(target, formatOpts);

    if (prefersReducedMotion() || duration <= 0) {
      el.textContent = finalText;
      return;
    }

    const startTime = window.performance.now();

    function tick(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const currentVal = target * easeOutCubic(progress);

      if (progress < 1) {
        el.textContent = formatMetricValue(currentVal, formatOpts);
        window.requestAnimationFrame(tick);
      } else {
        el.textContent = finalText;
      }
    }

    el.textContent = formatMetricValue(0, formatOpts);
    window.requestAnimationFrame(tick);
  }

  function initStatsInstance(root) {
    if (root.dataset.scInitialized === 'true') return;
    root.dataset.scInitialized = 'true';

    const counters = Array.from(root.querySelectorAll('[data-sc-target]'));
    if (!counters.length) return;

    const durationRaw = Number.parseInt(root.dataset.scDuration || '1400', 10);
    const duration =
      Number.isFinite(durationRaw) && durationRaw >= 0 ? durationRaw : 1400;
    const locale = (root.dataset.scLocale || 'en-US').trim() || 'en-US';

    const runAll = () => {
      counters.forEach((el) => animateCounter(el, { duration, locale }));
      root.dispatchEvent(new CustomEvent('sc:complete', { bubbles: true }));
    };

    if (prefersReducedMotion() || typeof window.IntersectionObserver !== 'function') {
      runAll();
      return;
    }

    const observer = new window.IntersectionObserver(
      (entries, obs) => {
        const isVisible = entries.some((entry) => entry.isIntersecting);
        if (!isVisible) return;
        obs.disconnect();
        runAll();
      },
      {
        threshold: 0.2,
        rootMargin: '0px 0px -32px 0px'
      }
    );

    observer.observe(root);
  }

  function initStatsCounter() {
    document.querySelectorAll('[data-sc-root]').forEach(initStatsInstance);
  }

  window.initStatsCounter = initStatsCounter;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initStatsCounter);
  } else {
    initStatsCounter();
  }
})();
```

## Stats Counter Markup Partial (`frontend/partials/stats-counter.html`)

```html
<section
  id="metrics"
  class="sc-section"
  aria-labelledby="sc-heading"
>
  <div class="sc-container">
    <header class="sc-header">
      <p class="sc-eyebrow">Proven Impact</p>
      <h2 id="sc-heading" class="sc-title">Trusted at Production Scale</h2>
      <p class="sc-subtitle">
        Measured performance across thousands of static and full-stack deployments.
      </p>
    </header>

    <div
      class="sc-stats"
      data-sc-root
      data-sc-variant="glass-cards"
      data-sc-duration="1400"
      data-sc-locale="en-US"
    >
      <ul class="sc-grid" aria-label="Key performance metrics">
        <li class="sc-item">
          <span class="sc-icon-wrap" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"></path>
              <circle cx="9" cy="7" r="4"></circle>
              <path d="M22 21v-2a4 4 0 0 0-3-3.87"></path>
              <path d="M16 3.13a4 4 0 0 1 0 7.75"></path>
            </svg>
          </span>
          <p
            class="sc-value"
            data-sc-target="10000"
            data-sc-decimals="0"
            data-sc-prefix=""
            data-sc-suffix="+"
          >10,000+</p>
          <p class="sc-label">Active Developers</p>
          <p class="sc-detail">Building with modular blueprints worldwide</p>
        </li>

        <li class="sc-item">
          <span class="sc-icon-wrap" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
            </svg>
          </span>
          <p
            class="sc-value"
            data-sc-target="99.9"
            data-sc-decimals="1"
            data-sc-prefix=""
            data-sc-suffix="%"
          >99.9%</p>
          <p class="sc-label">Uptime Reliability</p>
          <p class="sc-detail">Verified across edge-hosted static sites</p>
        </li>

        <li class="sc-item">
          <span class="sc-icon-wrap" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
            </svg>
          </span>
          <p
            class="sc-value"
            data-sc-target="4.9"
            data-sc-decimals="1"
            data-sc-prefix=""
            data-sc-suffix="/5"
          >4.9/5</p>
          <p class="sc-label">Average Rating</p>
          <p class="sc-detail">From verified engineering teams</p>
        </li>

        <li class="sc-item">
          <span class="sc-icon-wrap" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>
            </svg>
          </span>
          <p
            class="sc-value"
            data-sc-target="65"
            data-sc-decimals="0"
            data-sc-prefix=""
            data-sc-suffix="%"
          >65%</p>
          <p class="sc-label">Faster Delivery</p>
          <p class="sc-detail">Lower token usage versus greenfield builds</p>
        </li>
      </ul>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`layout_variant` Slot:** Set `data-sc-variant` on `[data-sc-root]` to `"glass-cards"` for individual elevated cards or `"divider-strip"` for a single unified glass bar with hairline dividers.
- **`animation_duration_ms` Slot:** Adjust `data-sc-duration` (default `"1400"`) to control count-up speed; set to `"0"` to disable counting animations globally while retaining `Intl.NumberFormat` formatting.
- **`locale` Slot:** Change `data-sc-locale` (e.g., `"en-GB"`, `"de-DE"`, `"fr-FR"`) to match regional thousands and decimal separators automatically.
- **`metrics_count` Slot:** Update each `<p class="sc-value">` with `data-sc-target`, `data-sc-decimals`, `data-sc-prefix` (e.g., `"$"` or `"£"`), and `data-sc-suffix` (e.g., `"+"`, `"%"`, `"/5"`), and keep the final formatted value inside the tag for SEO and no-JS fallback. If using 3 metrics instead of 4, update `.sc-grid` on desktop to `repeat(3, minmax(0, 1fr))`.
- **Dynamic Injection Hook:** If the stats partial is injected asynchronously into the DOM, call `window.initStatsCounter()` immediately after insertion to attach the `IntersectionObserver`.
