---
id: ui-scroll-utilities
name: Scroll Utilities Pack (Reading Bar, Back-to-Top & Reveal Engine)
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [enable_progress_bar, enable_back_to_top, btt_threshold_px, reveal_threshold, reveal_duration_ms]
tags: [scroll, reading-progress, back-to-top, scroll-reveal, intersection-observer, utility, accessibility, responsive]
priority: 72
---

# Scroll Utilities Pack (Reading Bar, Back-to-Top & Reveal Engine)

A lightweight, zero-dependency scroll utility suite built with HTML5, CSS3, and Vanilla ES6 JavaScript. It combines three opt-in utilities into a single cohesive module: a GPU-composited top reading progress bar, an accessible floating Back-to-Top button, and a progressive-enhancement `[data-reveal]` scroll animation engine powered by a single `IntersectionObserver`.

## Scroll Utilities Styles (`frontend/assets/css/scroll-utilities.css`)

```css
/* ==========================================================================
   Scroll Utilities Pack: Reading Progress Bar, Back-to-Top & Scroll Reveal
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

:root {
  --su-progress-height: 3px;
  --su-reveal-duration: 520ms;
  --su-reveal-distance: 20px;
  --su-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --su-z-progress: 950;
  --su-z-btt: 920;
}

.su-progress {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: var(--su-z-progress);
  height: var(--su-progress-height);
  pointer-events: none;
  background-color: transparent;
}

.su-progress[hidden] {
  display: none;
}

.su-progress-fill {
  display: block;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, var(--primary), var(--accent));
  transform-origin: left center;
  transform: scaleX(0);
  will-change: transform;
}

.su-btt {
  position: fixed;
  right: 1.5rem;
  bottom: 1.5rem;
  z-index: var(--su-z-btt);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.875rem;
  height: 2.875rem;
  padding: 0;
  border-radius: 9999px;
  border: 1px solid var(--glass-border);
  background-color: var(--card-bg);
  color: var(--text);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  cursor: pointer;
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transform: translateY(12px) scale(0.94);
  transition:
    opacity 220ms ease,
    visibility 220ms ease,
    transform 240ms var(--su-ease),
    background-color 180ms ease,
    border-color 180ms ease,
    color 180ms ease,
    box-shadow 180ms ease;
}

.su-btt.is-visible {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
  transform: translateY(0) scale(1);
}

.su-btt:hover {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  transform: translateY(-2px) scale(1);
  box-shadow: var(--shadow-lg);
}

.su-btt:active {
  transform: translateY(0) scale(0.96);
}

.su-btt:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 3px;
}

.su-btt[hidden] {
  display: none;
}

.su-btt-icon {
  width: 1.25rem;
  height: 1.25rem;
  display: block;
}

html.js-su-reveal-ready [data-reveal] {
  opacity: 0;
  will-change: opacity, transform;
  transition:
    opacity var(--su-item-duration, var(--su-reveal-duration)) var(--su-ease),
    transform var(--su-item-duration, var(--su-reveal-duration)) var(--su-ease);
  transition-delay: var(--su-item-delay, 0ms);
}

html.js-su-reveal-ready [data-reveal="fade-up"] {
  transform: translateY(var(--su-reveal-distance));
}

html.js-su-reveal-ready [data-reveal="fade-in"] {
  transform: none;
}

html.js-su-reveal-ready [data-reveal="slide-left"] {
  transform: translateX(var(--su-reveal-distance));
}

html.js-su-reveal-ready [data-reveal="slide-right"] {
  transform: translateX(calc(var(--su-reveal-distance) * -1));
}

html.js-su-reveal-ready [data-reveal].is-revealed {
  opacity: 1;
  transform: translate3d(0, 0, 0);
  will-change: auto;
}

@media (max-width: 768px) {
  .su-btt {
    right: 1.125rem;
    bottom: 1.25rem;
  }
}

@media (max-width: 480px) {
  .su-btt {
    right: 1rem;
    bottom: 1rem;
    width: 2.625rem;
    height: 2.625rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .su-btt {
    transition: none;
    transform: none;
  }

  .su-btt:hover,
  .su-btt:active {
    transform: none;
  }

  html.js-su-reveal-ready [data-reveal] {
    opacity: 1;
    transform: none;
    transition: none;
    will-change: auto;
  }
}
```

## Scroll Utilities Controller (`frontend/assets/js/scroll-utilities.js`)

```javascript
/**
 * Scroll Utilities Pack Controller.
 * Coordinates:
 *   1. GPU-composited top reading progress bar (requestAnimationFrame throttled)
 *   2. Accessible Back-to-Top floating button with configurable scroll threshold
 *   3. Reusable [data-reveal] IntersectionObserver engine with zero-JS fallback
 */
(() => {
  'use strict';

  const docEl = document.documentElement;
  let scrollListenerBound = false;
  let rafScheduled = false;
  let revealObserver = null;

  function prefersReducedMotion() {
    return (
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    );
  }

  function updateScrollDrivenUI() {
    rafScheduled = false;

    const scrollTop = window.scrollY || docEl.scrollTop || 0;
    const maxScroll = Math.max(docEl.scrollHeight - window.innerHeight, 0);
    const ratio = maxScroll > 0 ? Math.min(Math.max(scrollTop / maxScroll, 0), 1) : 0;

    const progressFill = document.querySelector('[data-su-progress-fill]');
    if (progressFill instanceof HTMLElement) {
      progressFill.style.transform = `scaleX(${ratio.toFixed(4)})`;
    }

    const bttBtn = document.querySelector('[data-su-btt]');
    if (bttBtn instanceof HTMLElement && !bttBtn.hidden) {
      const thresholdRaw = Number.parseInt(bttBtn.dataset.bttThreshold || '400', 10);
      const threshold =
        Number.isFinite(thresholdRaw) && thresholdRaw >= 0 ? thresholdRaw : 400;
      const shouldShow = scrollTop > threshold;

      bttBtn.classList.toggle('is-visible', shouldShow);
      bttBtn.setAttribute('aria-hidden', String(!shouldShow));
      bttBtn.tabIndex = shouldShow ? 0 : -1;
    }
  }

  function scheduleScrollUpdate() {
    if (rafScheduled) return;
    rafScheduled = true;
    window.requestAnimationFrame(updateScrollDrivenUI);
  }

  function initBackToTop() {
    const bttBtn = document.querySelector('[data-su-btt]');
    if (!bttBtn || bttBtn.dataset.suInitialized === 'true') return;
    bttBtn.dataset.suInitialized = 'true';

    bttBtn.addEventListener('click', () => {
      window.scrollTo({
        top: 0,
        behavior: prefersReducedMotion() ? 'auto' : 'smooth'
      });
    });
  }

  function initScrollReveals() {
    const targets = Array.from(document.querySelectorAll('[data-reveal]'));
    if (!targets.length) return;

    if (prefersReducedMotion() || typeof window.IntersectionObserver !== 'function') {
      targets.forEach((el) => el.classList.add('is-revealed'));
      return;
    }

    docEl.classList.add('js-su-reveal-ready');

    const rootThresholdRaw = Number.parseFloat(
      docEl.dataset.suRevealThreshold || '0.15'
    );
    const threshold =
      Number.isFinite(rootThresholdRaw) && rootThresholdRaw >= 0 && rootThresholdRaw <= 1
        ? rootThresholdRaw
        : 0.15;

    if (!revealObserver) {
      revealObserver = new window.IntersectionObserver(
        (entries, obs) => {
          entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            entry.target.classList.add('is-revealed');
            obs.unobserve(entry.target);
          });
        },
        {
          threshold,
          rootMargin: '0px 0px -36px 0px'
        }
      );
    }

    targets.forEach((el) => {
      if (el.dataset.suRevealBound === 'true') return;
      el.dataset.suRevealBound = 'true';

      const delayMs = Number.parseInt(el.dataset.revealDelay || '', 10);
      if (Number.isFinite(delayMs) && delayMs >= 0) {
        el.style.setProperty('--su-item-delay', `${delayMs}ms`);
      }

      const durationMs = Number.parseInt(el.dataset.revealDuration || '', 10);
      if (Number.isFinite(durationMs) && durationMs > 0) {
        el.style.setProperty('--su-item-duration', `${durationMs}ms`);
      }

      revealObserver.observe(el);
    });
  }

  function initScrollUtilities() {
    initBackToTop();
    initScrollReveals();

    if (!scrollListenerBound) {
      scrollListenerBound = true;
      window.addEventListener('scroll', scheduleScrollUpdate, { passive: true });
      window.addEventListener('resize', scheduleScrollUpdate, { passive: true });
    }

    updateScrollDrivenUI();
  }

  window.initScrollUtilities = initScrollUtilities;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initScrollUtilities);
  } else {
    initScrollUtilities();
  }
})();
```

## Scroll Utilities Markup Partial (`frontend/partials/scroll-utilities.html`)

```html
<div class="su-progress" data-su-progress aria-hidden="true">
  <span class="su-progress-fill" data-su-progress-fill></span>
</div>

<button
  type="button"
  class="su-btt"
  data-su-btt
  data-btt-threshold="400"
  aria-label="Back to top"
  aria-hidden="true"
  tabindex="-1"
>
  <svg
    class="su-btt-icon"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="2.2"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <polyline points="18 15 12 9 6 15"></polyline>
  </svg>
</button>
```

## Integration & Adaptation Checklist

- **`enable_progress_bar` Slot:** Keep `<div class="su-progress">` in `scroll-utilities.html` for long-form articles, docs, and landing pages, or remove it (or add `hidden`) on short single-screen pages.
- **`enable_back_to_top` & `btt_threshold_px` Slots:** Adjust `data-btt-threshold` on `<button data-su-btt>` (default `"400"` pixels) to control when the floating button appears; remove the button if your layout does not require it.
- **`reveal_threshold` & `reveal_duration_ms` Slots:** Override `--su-reveal-duration` in CSS (default `520ms`) or set `data-su-reveal-threshold="0.2"` on `<html>` to tune when `[data-reveal]` elements animate in.
- **Applying Scroll Reveals to Any Section:** Add `data-reveal="fade-up"`, `data-reveal="fade-in"`, `data-reveal="slide-left"`, or `data-reveal="slide-right"` to any existing card or section, with optional `data-reveal-delay="120"` and `data-reveal-duration="600"` attributes.
- **Dynamic Injection Hook:** If new sections containing `[data-reveal]` attributes are appended asynchronously, call `window.initScrollUtilities()` immediately after DOM insertion to register them with the observer.
