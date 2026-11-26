---
id: ui-logo-marquee
name: Infinite Logo & Testimonial Marquee
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [scroll_speed_seconds, scroll_direction, marquee_variant, pause_on_hover]
tags: [marquee, ticker, logos, testimonials, social-proof, accessibility, responsive]
priority: 70
---

# Infinite Logo & Testimonial Marquee

A production-grade, zero-dependency infinite horizontal marquee for partner logos and customer testimonials. It uses pure CSS `@keyframes` with theme-agnostic `mask-image` edge fades, automatically clones the track in JavaScript with `aria-hidden="true"` and `inert` so screen readers and keyboard users never encounter duplicates, includes a WCAG 2.1 AA (2.2.2) Pause/Play toggle, and degrades cleanly to a static wrapped layout under `prefers-reduced-motion: reduce`.

## Marquee & Testimonial Ticker Styles (`frontend/assets/css/logo-marquee.css`)

```css
/* ==========================================================================
   Infinite Logo & Testimonial Marquee
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.lm-section {
  --lm-duration: 32s;
  --lm-gap: 1.5rem;
  position: relative;
  width: 100%;
  padding-block: clamp(3rem, 6vw, 5.5rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.lm-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
}

.lm-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 2rem;
}

.lm-header-copy {
  max-width: 40rem;
}

.lm-eyebrow {
  margin: 0 0 0.375rem;
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
}

.lm-title {
  margin: 0;
  font-size: clamp(1.5rem, 3vw, 2.125rem);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.lm-control-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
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
  box-shadow: var(--shadow-sm);
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.lm-control-btn:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  color: var(--text);
}

.lm-control-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.lm-control-icon {
  width: 0.9375rem;
  height: 0.9375rem;
  flex-shrink: 0;
  display: block;
}

.lm-viewport {
  position: relative;
  width: 100%;
  overflow: hidden;
  padding-block: 0.5rem;
  -webkit-mask-image: linear-gradient(
    90deg,
    transparent 0%,
    #000000 8%,
    #000000 92%,
    transparent 100%
  );
  mask-image: linear-gradient(
    90deg,
    transparent 0%,
    #000000 8%,
    #000000 92%,
    transparent 100%
  );
}

.lm-track {
  display: flex;
  width: max-content;
  gap: var(--lm-gap);
  will-change: transform;
  animation: lm-scroll-left var(--lm-duration) linear infinite;
}

.lm-marquee[data-lm-direction="right"] .lm-track {
  animation-name: lm-scroll-right;
}

.lm-marquee[data-lm-pause-hover="true"] .lm-viewport:hover .lm-track,
.lm-viewport:focus-within .lm-track,
.lm-marquee.is-paused .lm-track {
  animation-play-state: paused;
}

.lm-group {
  display: flex;
  align-items: stretch;
  gap: var(--lm-gap);
  list-style: none;
  margin: 0;
  padding: 0;
  flex-shrink: 0;
}

.lm-logo-item {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.625rem;
  min-width: 11.5rem;
  padding: 0.9375rem 1.5rem;
  border-radius: 0.875rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  color: var(--text-muted);
  font-size: 1rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  white-space: nowrap;
  transition:
    color 180ms ease,
    border-color 180ms ease,
    background-color 180ms ease,
    transform 180ms ease;
}

.lm-logo-item:hover {
  color: var(--text);
  border-color: var(--border-focus);
  background-color: var(--surface-hover);
  transform: translateY(-2px);
}

.lm-logo-mark {
  width: 1.5rem;
  height: 1.5rem;
  color: var(--primary);
  flex-shrink: 0;
}

.lm-marquee[data-lm-variant="testimonials"] {
  margin-top: 1.5rem;
}

.lm-quote-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.125rem;
  width: 21.5rem;
  padding: 1.5rem;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-md);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  box-sizing: border-box;
  transition: border-color 180ms ease, box-shadow 180ms ease;
}

.lm-quote-card:hover {
  border-color: var(--border-focus);
  box-shadow: var(--shadow-lg);
}

.lm-quote-text {
  margin: 0;
  font-size: 0.9375rem;
  line-height: 1.6;
  color: var(--text);
}

.lm-quote-author {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding-top: 0.875rem;
  border-top: 1px solid var(--border);
}

.lm-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: 9999px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  color: #ffffff;
  font-size: 0.8125rem;
  font-weight: 700;
  flex-shrink: 0;
}

.lm-author-name {
  display: block;
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--text);
  line-height: 1.3;
}

.lm-author-role {
  display: block;
  font-size: 0.75rem;
  color: var(--text-subtle);
  line-height: 1.3;
}

.lm-sr-only {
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

@keyframes lm-scroll-left {
  from {
    transform: translate3d(0, 0, 0);
  }
  to {
    transform: translate3d(calc(-50% - (var(--lm-gap) / 2)), 0, 0);
  }
}

@keyframes lm-scroll-right {
  from {
    transform: translate3d(calc(-50% - (var(--lm-gap) / 2)), 0, 0);
  }
  to {
    transform: translate3d(0, 0, 0);
  }
}

@media (max-width: 768px) {
  .lm-section {
    --lm-gap: 1rem;
  }

  .lm-quote-card {
    width: 18.5rem;
    padding: 1.25rem;
  }
}

@media (max-width: 480px) {
  .lm-section {
    padding-inline: 1rem;
  }

  .lm-header {
    align-items: flex-start;
  }

  .lm-control-btn {
    width: 100%;
  }

  .lm-viewport {
    -webkit-mask-image: linear-gradient(
      90deg,
      transparent 0%,
      #000000 4%,
      #000000 96%,
      transparent 100%
    );
    mask-image: linear-gradient(
      90deg,
      transparent 0%,
      #000000 4%,
      #000000 96%,
      transparent 100%
    );
  }

  .lm-logo-item {
    min-width: 9.5rem;
    padding: 0.75rem 1.125rem;
    font-size: 0.9375rem;
  }

  .lm-quote-card {
    width: 16.5rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .lm-control-btn {
    display: none;
  }

  .lm-viewport {
    -webkit-mask-image: none;
    mask-image: none;
    overflow: visible;
  }

  .lm-track {
    width: 100%;
    animation: none;
    transform: none;
  }

  .lm-group {
    flex-wrap: wrap;
    justify-content: center;
    width: 100%;
  }

  .lm-group[data-lm-clone="true"] {
    display: none;
  }

  .lm-quote-card {
    width: min(21.5rem, 100%);
    flex: 1 1 17rem;
  }

  .lm-logo-item,
  .lm-quote-card,
  .lm-control-btn {
    transition: none;
  }

  .lm-logo-item:hover {
    transform: none;
  }
}
```

## Marquee Pause/Play & Clone Controller (`frontend/assets/js/logo-marquee.js`)

```javascript
/**
 * Accessible Infinite Marquee Controller.
 * Automatically clones the primary item group with aria-hidden="true" and inert
 * for seamless CSS looping, applies per-instance speed settings, and manages
 * the WCAG 2.2.2 Pause/Play toggle button.
 */
(() => {
  'use strict';

  function initMarqueeInstance(section) {
    if (section.dataset.lmInitialized === 'true') return;
    section.dataset.lmInitialized = 'true';

    const marquees = Array.from(section.querySelectorAll('[data-lm-marquee]'));
    const toggleBtn = section.querySelector('[data-lm-toggle]');
    const toggleLabel = section.querySelector('[data-lm-toggle-label]');
    const iconPause = section.querySelector('[data-lm-icon-pause]');
    const iconPlay = section.querySelector('[data-lm-icon-play]');
    const statusRegion = section.querySelector('[data-lm-status]');

    if (!marquees.length) return;

    marquees.forEach((marquee) => {
      const speedSec = Number.parseFloat(marquee.dataset.lmSpeed || '');
      if (Number.isFinite(speedSec) && speedSec > 0) {
        marquee.style.setProperty('--lm-duration', `${speedSec}s`);
      }

      const track = marquee.querySelector('[data-lm-track]');
      const primaryGroup = marquee.querySelector('[data-lm-group]');
      if (!track || !primaryGroup) return;

      const existingClone = track.querySelector('[data-lm-clone="true"]');
      if (!existingClone) {
        const clone = primaryGroup.cloneNode(true);
        clone.removeAttribute('data-lm-group');
        clone.setAttribute('data-lm-clone', 'true');
        clone.setAttribute('aria-hidden', 'true');
        if ('inert' in clone) {
          clone.inert = true;
        }
        track.appendChild(clone);
      }
    });

    let isPaused = false;

    function applyPausedState(paused, announce = true) {
      isPaused = paused;
      marquees.forEach((marquee) => {
        marquee.classList.toggle('is-paused', isPaused);
      });

      if (toggleBtn) {
        toggleBtn.setAttribute('aria-pressed', String(isPaused));
        toggleBtn.setAttribute(
          'aria-label',
          isPaused ? 'Resume scrolling marquee' : 'Pause scrolling marquee'
        );
      }

      if (toggleLabel) {
        toggleLabel.textContent = isPaused ? 'Play' : 'Pause';
      }

      if (iconPause) iconPause.hidden = isPaused;
      if (iconPlay) iconPlay.hidden = !isPaused;

      if (announce && statusRegion) {
        statusRegion.textContent = isPaused
          ? 'Scrolling marquee paused.'
          : 'Scrolling marquee resumed.';
      }

      section.dispatchEvent(
        new CustomEvent('lm:toggle', {
          bubbles: true,
          detail: { paused: isPaused }
        })
      );
    }

    if (toggleBtn) {
      toggleBtn.addEventListener('click', () => {
        applyPausedState(!isPaused, true);
      });
    }

    applyPausedState(false, false);
  }

  function initLogoMarquee() {
    document.querySelectorAll('[data-lm-section]').forEach(initMarqueeInstance);
  }

  window.initLogoMarquee = initLogoMarquee;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLogoMarquee);
  } else {
    initLogoMarquee();
  }
})();
```

## Logo & Testimonial Marquee Markup Partial (`frontend/partials/logo-marquee.html`)

```html
<section
  id="social-proof"
  class="lm-section"
  data-lm-section
  aria-labelledby="lm-heading"
>
  <div class="lm-container">
    <header class="lm-header">
      <div class="lm-header-copy">
        <p class="lm-eyebrow">Trusted Worldwide</p>
        <h2 id="lm-heading" class="lm-title">Built for Teams That Ship Fast</h2>
      </div>

      <button
        type="button"
        class="lm-control-btn"
        data-lm-toggle
        aria-pressed="false"
        aria-label="Pause scrolling marquee"
      >
        <svg class="lm-control-icon" data-lm-icon-pause viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="6" y="4" width="4" height="16"></rect>
          <rect x="14" y="4" width="4" height="16"></rect>
        </svg>
        <svg class="lm-control-icon" data-lm-icon-play viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" hidden>
          <polygon points="5 3 19 12 5 21 5 3"></polygon>
        </svg>
        <span data-lm-toggle-label>Pause</span>
      </button>
    </header>

    <div
      class="lm-marquee"
      data-lm-marquee
      data-lm-variant="logos"
      data-lm-direction="left"
      data-lm-speed="28"
      data-lm-pause-hover="true"
    >
      <div class="lm-viewport">
        <div class="lm-track" data-lm-track>
          <ul class="lm-group" data-lm-group aria-label="Partner organizations">
            <li class="lm-logo-item">
              <svg class="lm-logo-mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>
                <polyline points="2 17 12 22 22 17"></polyline>
                <polyline points="2 12 12 17 22 12"></polyline>
              </svg>
              <span>VertexLabs</span>
            </li>
            <li class="lm-logo-item">
              <svg class="lm-logo-mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <circle cx="12" cy="12" r="9"></circle>
                <path d="M12 3a14.5 14.5 0 0 0 0 18"></path>
                <path d="M12 3a14.5 14.5 0 0 1 0 18"></path>
              </svg>
              <span>OrbitCloud</span>
            </li>
            <li class="lm-logo-item">
              <svg class="lm-logo-mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <rect x="3" y="3" width="18" height="18" rx="4"></rect>
                <path d="M9 12h6"></path>
                <path d="M12 9v6"></path>
              </svg>
              <span>PulseGrid</span>
            </li>
            <li class="lm-logo-item">
              <svg class="lm-logo-mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M12 2L2 22h20L12 2z"></path>
              </svg>
              <span>ApexCore</span>
            </li>
            <li class="lm-logo-item">
              <svg class="lm-logo-mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>
              </svg>
              <span>KineticAI</span>
            </li>
            <li class="lm-logo-item">
              <svg class="lm-logo-mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
              </svg>
              <span>AegisOps</span>
            </li>
          </ul>
        </div>
      </div>
    </div>

    <div
      class="lm-marquee"
      data-lm-marquee
      data-lm-variant="testimonials"
      data-lm-direction="right"
      data-lm-speed="42"
      data-lm-pause-hover="true"
    >
      <div class="lm-viewport">
        <div class="lm-track" data-lm-track>
          <ul class="lm-group" data-lm-group aria-label="Customer testimonials">
            <li class="lm-quote-card">
              <p class="lm-quote-text">
                "Switching to pre-verified UI blueprints cut our frontend delivery time in half while keeping accessibility rock solid."
              </p>
              <div class="lm-quote-author">
                <span class="lm-avatar" aria-hidden="true">EL</span>
                <div>
                  <span class="lm-author-name">Elena Lin</span>
                  <span class="lm-author-role">VP of Engineering, VertexLabs</span>
                </div>
              </div>
            </li>
            <li class="lm-quote-card">
              <p class="lm-quote-text">
                "Dark and light mode tokens work seamlessly across every section without a single line of extra CSS override."
              </p>
              <div class="lm-quote-author">
                <span class="lm-avatar" aria-hidden="true">MR</span>
                <div>
                  <span class="lm-author-name">Marcus Reid</span>
                  <span class="lm-author-role">Design Systems Lead, OrbitCloud</span>
                </div>
              </div>
            </li>
            <li class="lm-quote-card">
              <p class="lm-quote-text">
                "Zero external dependencies meant our Lighthouse performance score stayed at 100 straight out of the box."
              </p>
              <div class="lm-quote-author">
                <span class="lm-avatar" aria-hidden="true">SP</span>
                <div>
                  <span class="lm-author-name">Sonia Patel</span>
                  <span class="lm-author-role">Principal Architect, KineticAI</span>
                </div>
              </div>
            </li>
            <li class="lm-quote-card">
              <p class="lm-quote-text">
                "Our team dropped these static modules directly into PHP and Node templates with zero friction."
              </p>
              <div class="lm-quote-author">
                <span class="lm-avatar" aria-hidden="true">DK</span>
                <div>
                  <span class="lm-author-name">David Kim</span>
                  <span class="lm-author-role">CTO, AegisOps</span>
                </div>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </div>

    <span class="lm-sr-only" role="status" aria-live="polite" data-lm-status></span>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`scroll_speed_seconds` Slot:** Set `data-lm-speed` on each `[data-lm-marquee]` (in seconds, e.g., `"24"` for faster logos or `"48"` for slower readable testimonials).
- **`scroll_direction` Slot:** Set `data-lm-direction` to `"left"` or `"right"` to create opposing counter-scrolling rows.
- **`marquee_variant` Slot:** Keep both rows for a combined social-proof band, or remove either the `data-lm-variant="logos"` or `data-lm-variant="testimonials"` block to use one standalone.
- **`pause_on_hover` Slot:** Set `data-lm-pause-hover="false"` if you want the ticker to pause only via keyboard focus or the manual Pause/Play button.
- **Single-List Authoring:** Only edit the single `<ul class="lm-group" data-lm-group>` list; `logo-marquee.js` automatically generates the `aria-hidden="true"` + `inert` clone at runtime for seamless looping.
- **Dynamic Injection Hook:** If the marquee partial is loaded asynchronously into the DOM, call `window.initLogoMarquee()` immediately after insertion.
