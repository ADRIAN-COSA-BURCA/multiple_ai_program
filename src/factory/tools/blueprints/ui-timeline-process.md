---
id: ui-timeline-process
name: Dual-Mode Process & Experience Timeline
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [layout_mode, section_heading, steps_count, connector_style]
tags: [timeline, process, steps, how-it-works, history, reveal, intersection-observer, responsive]
priority: 76
---

# Dual-Mode Process & Experience Timeline

A production-grade, zero-dependency timeline and step-process component built with semantic `<ol>` HTML5 markup, CSS3, and Vanilla ES6 JavaScript. Controlled by a single `data-tp-layout` attribute, it renders either a horizontal 3–4 step "How It Works" flow (which collapses cleanly to vertical on tablets and phones) or a vertical company-history / experience timeline with staggered `IntersectionObserver` reveals and an instant `prefers-reduced-motion` fallback.

## Timeline & Process Styles (`frontend/assets/css/timeline-process.css`)

```css
/* ==========================================================================
   Dual-Mode Process & Experience Timeline
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.tp-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.tp-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
}

.tp-header {
  max-width: 44rem;
  margin-bottom: clamp(2.25rem, 4vw, 3.25rem);
}

.tp-eyebrow {
  margin: 0 0 0.5rem;
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
}

.tp-title {
  margin: 0 0 0.75rem;
  font-size: clamp(1.75rem, 3.2vw, 2.5rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.tp-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.tp-list {
  list-style: none;
  margin: 0;
  padding: 0;
  position: relative;
}

.tp-timeline[data-tp-layout="horizontal"] .tp-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: 1.5rem;
  align-items: stretch;
}

.tp-timeline[data-tp-layout="horizontal"] .tp-item {
  position: relative;
  display: flex;
  flex-direction: column;
}

.tp-timeline[data-tp-layout="horizontal"] .tp-item:not(:last-child)::after {
  content: "";
  position: absolute;
  top: 1.375rem;
  left: 3.25rem;
  right: -1.5rem;
  height: 2px;
  background: linear-gradient(90deg, var(--primary), var(--accent));
  opacity: 0.55;
  pointer-events: none;
}

.tp-timeline[data-tp-layout="horizontal"][data-tp-connector="dashed"] .tp-item:not(:last-child)::after {
  background: none;
  border-top: 2px dashed var(--border);
  opacity: 1;
}

.tp-timeline[data-tp-layout="horizontal"] .tp-node {
  margin-bottom: 1.25rem;
}

.tp-timeline[data-tp-layout="vertical"] {
  max-width: 54rem;
}

.tp-timeline[data-tp-layout="vertical"] .tp-list {
  display: flex;
  flex-direction: column;
  gap: 1.75rem;
}

.tp-timeline[data-tp-layout="vertical"] .tp-item {
  position: relative;
  display: grid;
  grid-template-columns: 3rem minmax(0, 1fr);
  gap: 1.25rem;
  align-items: start;
}

.tp-timeline[data-tp-layout="vertical"] .tp-item:not(:last-child)::after {
  content: "";
  position: absolute;
  top: 3rem;
  bottom: -1.75rem;
  left: calc(1.375rem - 1px);
  width: 2px;
  background: linear-gradient(180deg, var(--primary), var(--accent));
  opacity: 0.55;
  pointer-events: none;
}

.tp-timeline[data-tp-layout="vertical"][data-tp-connector="dashed"] .tp-item:not(:last-child)::after {
  background: none;
  border-left: 2px dashed var(--border);
  opacity: 1;
}

.tp-node {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 2px solid var(--primary);
  color: var(--text);
  font-size: 0.9375rem;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  box-shadow:
    var(--shadow-sm),
    0 0 0 4px color-mix(in srgb, var(--primary) 16%, transparent);
  flex-shrink: 0;
}

.tp-card {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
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

.tp-card:hover {
  transform: translateY(-3px);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-lg);
}

.tp-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.625rem;
}

.tp-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.1875rem 0.625rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--accent) 16%, transparent);
  border: 1px solid color-mix(in srgb, var(--accent) 42%, transparent);
  color: var(--accent);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}

.tp-period {
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--text-subtle);
}

.tp-card-title {
  margin: 0 0 0.5rem;
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.35;
  color: var(--text);
}

.tp-card-desc {
  margin: 0;
  font-size: 0.9375rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.js-tp-ready .tp-item {
  opacity: 0;
  transform: translateY(18px);
  transition:
    opacity 460ms cubic-bezier(0.22, 1, 0.36, 1),
    transform 480ms cubic-bezier(0.22, 1, 0.36, 1);
  transition-delay: var(--tp-delay, 0ms);
}

.js-tp-ready .tp-item.is-visible {
  opacity: 1;
  transform: translateY(0);
}

@media (max-width: 768px) {
  .tp-timeline[data-tp-layout="horizontal"] .tp-list {
    display: flex;
    flex-direction: column;
    gap: 1.5rem;
  }

  .tp-timeline[data-tp-layout="horizontal"] .tp-item {
    display: grid;
    grid-template-columns: 2.75rem minmax(0, 1fr);
    gap: 1rem;
    align-items: start;
  }

  .tp-timeline[data-tp-layout="horizontal"] .tp-node {
    margin-bottom: 0;
  }

  .tp-timeline[data-tp-layout="horizontal"] .tp-item:not(:last-child)::after {
    top: 2.875rem;
    bottom: -1.5rem;
    left: calc(1.375rem - 1px);
    right: auto;
    width: 2px;
    height: auto;
    background: linear-gradient(180deg, var(--primary), var(--accent));
  }

  .tp-timeline[data-tp-layout="horizontal"][data-tp-connector="dashed"] .tp-item:not(:last-child)::after {
    background: none;
    border-top: none;
    border-left: 2px dashed var(--border);
  }
}

@media (max-width: 480px) {
  .tp-section {
    padding-inline: 1rem;
  }

  .tp-timeline[data-tp-layout="vertical"] .tp-item,
  .tp-timeline[data-tp-layout="horizontal"] .tp-item {
    grid-template-columns: 2.375rem minmax(0, 1fr);
    gap: 0.875rem;
  }

  .tp-node {
    width: 2.375rem;
    height: 2.375rem;
    font-size: 0.875rem;
  }

  .tp-timeline[data-tp-layout="vertical"] .tp-item:not(:last-child)::after,
  .tp-timeline[data-tp-layout="horizontal"] .tp-item:not(:last-child)::after {
    top: 2.5rem;
    left: calc(1.1875rem - 1px);
  }

  .tp-card {
    padding: 1.25rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .js-tp-ready .tp-item {
    opacity: 1;
    transform: none;
    transition: none;
  }

  .tp-card {
    transition: none;
  }

  .tp-card:hover {
    transform: none;
  }
}
```

## Timeline Scroll Reveal Controller (`frontend/assets/js/timeline-process.js`)

```javascript
/**
 * Dual-Mode Timeline & Process Scroll Reveal Controller.
 * Uses a single IntersectionObserver per timeline with staggered entry delays,
 * unobserves items once revealed, and respects prefers-reduced-motion.
 */
(() => {
  'use strict';

  function prefersReducedMotion() {
    return (
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function initTimelineInstance(root) {
    if (root.dataset.tpInitialized === 'true') return;
    root.dataset.tpInitialized = 'true';

    const items = Array.from(root.querySelectorAll('[data-tp-item]'));
    if (!items.length) return;

    const stepDelay = Number.parseInt(root.dataset.tpStagger || '90', 10);
    const safeDelay = Number.isFinite(stepDelay) && stepDelay >= 0 ? stepDelay : 90;

    if (prefersReducedMotion() || typeof window.IntersectionObserver !== 'function') {
      items.forEach((item) => item.classList.add('is-visible'));
      return;
    }

    root.classList.add('js-tp-ready');

    items.forEach((item, index) => {
      item.style.setProperty('--tp-delay', `${index * safeDelay}ms`);
    });

    const observer = new window.IntersectionObserver(
      (entries, obs) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('is-visible');
          obs.unobserve(entry.target);
        });
      },
      {
        threshold: 0.15,
        rootMargin: '0px 0px -40px 0px'
      }
    );

    items.forEach((item) => observer.observe(item));
  }

  function initTimelineProcess() {
    document.querySelectorAll('[data-tp-root]').forEach(initTimelineInstance);
  }

  window.initTimelineProcess = initTimelineProcess;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initTimelineProcess);
  } else {
    initTimelineProcess();
  }
})();
```

## Dual-Mode Timeline & Process Markup Partial (`frontend/partials/timeline-process.html`)

```html
<section
  id="process"
  class="tp-section"
  aria-labelledby="tp-heading"
>
  <div class="tp-container">
    <header class="tp-header">
      <p class="tp-eyebrow">Workflow</p>
      <h2 id="tp-heading" class="tp-title">How It Works</h2>
      <p class="tp-subtitle">
        From initial blueprint selection to production deployment in four predictable steps.
      </p>
    </header>

    <div
      class="tp-timeline"
      data-tp-root
      data-tp-layout="horizontal"
      data-tp-connector="gradient"
      data-tp-stagger="90"
    >
      <ol class="tp-list">
        <li class="tp-item" data-tp-item>
          <span class="tp-node" aria-hidden="true">01</span>
          <article class="tp-card">
            <div class="tp-meta">
              <span class="tp-badge">Discover</span>
              <span class="tp-period">Step 1</span>
            </div>
            <h3 class="tp-card-title">Select Blueprints</h3>
            <p class="tp-card-desc">
              Pick verified frontend and full-stack modules from the vault based on your project requirements.
            </p>
          </article>
        </li>

        <li class="tp-item" data-tp-item>
          <span class="tp-node" aria-hidden="true">02</span>
          <article class="tp-card">
            <div class="tp-meta">
              <span class="tp-badge">Customize</span>
              <span class="tp-period">Step 2</span>
            </div>
            <h3 class="tp-card-title">Bind Design Tokens</h3>
            <p class="tp-card-desc">
              Map your brand palette, typography, and adaptable slots once through centralized CSS custom properties.
            </p>
          </article>
        </li>

        <li class="tp-item" data-tp-item>
          <span class="tp-node" aria-hidden="true">03</span>
          <article class="tp-card">
            <div class="tp-meta">
              <span class="tp-badge">Verify</span>
              <span class="tp-period">Step 3</span>
            </div>
            <h3 class="tp-card-title">Audit Accessibility</h3>
            <p class="tp-card-desc">
              Validate keyboard navigation, contrast ratios, and responsive breakpoints across mobile and desktop.
            </p>
          </article>
        </li>

        <li class="tp-item" data-tp-item>
          <span class="tp-node" aria-hidden="true">04</span>
          <article class="tp-card">
            <div class="tp-meta">
              <span class="tp-badge">Ship</span>
              <span class="tp-period">Step 4</span>
            </div>
            <h3 class="tp-card-title">Deploy Anywhere</h3>
            <p class="tp-card-desc">
              Export clean static assets or wire into PHP, Node.js, or Python templates with zero framework lock-in.
            </p>
          </article>
        </li>
      </ol>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`layout_mode` Slot:** Set `data-tp-layout` on `[data-tp-root]` to `"horizontal"` for a 3–4 step process strip or `"vertical"` for a chronological company history, roadmap, or resume experience timeline.
- **`section_heading` Slot:** Update `.tp-eyebrow`, `#tp-heading`, and `.tp-subtitle` to fit your domain (e.g., "Our Journey" or "Onboarding Process").
- **`steps_count` Slot:** Add or remove `<li class="tp-item" data-tp-item>` entries inside `<ol class="tp-list">`; horizontal mode uses `repeat(auto-fit, minmax(14rem, 1fr))` and works best with 3 or 4 steps, while vertical mode scales cleanly to any number of milestones.
- **`connector_style` Slot:** Switch `data-tp-connector` between `"gradient"` (primary-to-accent rail) and `"dashed"` (subtle muted dashed line).
- **Dynamic Injection Hook:** If timeline items are rendered asynchronously into the DOM, call `window.initTimelineProcess()` immediately after insertion to attach the `IntersectionObserver`.
