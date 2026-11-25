---
id: ui-bento-hero-pack
name: Split/Glow Hero & Asymmetric Bento Grid
category: frontend_ui
tier: static
stack: [html5, css3]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [hero_variant, hero_headline, hero_cta_primary, bento_card_spans]
tags: [hero, bento-grid, landing-page, layout, css-grid, glassmorphism, responsive]
priority: 80
---

# Split/Glow Hero & Asymmetric Bento Grid

A production-grade, zero-dependency Hero Section Pack and Asymmetric Bento Grid built with pure HTML5 and CSS3. Includes two drop-in hero layouts (**Centered Ambient Glow** and **Split Copy/Media**) with fluid `clamp()` typography, paired with a 12-column CSS Grid Bento showcase where cards declare asymmetric spans via `data-bh-span` attributes and collapse cleanly across tablet and mobile viewports.

## Hero & Bento Grid Styles (`frontend/assets/css/bento-hero-pack.css`)

```css
/* ==========================================================================
   Split/Glow Hero & Asymmetric Bento Grid
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.bh-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 7vw, 6.5rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  overflow-x: clip;
  background-color: var(--bg);
  color: var(--text);
}

.bh-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
  position: relative;
  z-index: 1;
}

/* Ambient Hero Glow Backdrop */
.bh-hero-glow {
  position: absolute;
  inset: -12% 10% auto 10%;
  height: 26rem;
  pointer-events: none;
  z-index: 0;
  background:
    radial-gradient(ellipse 55% 60% at 35% 40%, color-mix(in srgb, var(--primary) 26%, transparent), transparent 70%),
    radial-gradient(ellipse 45% 55% at 70% 45%, color-mix(in srgb, var(--accent) 22%, transparent), transparent 72%);
  filter: blur(48px);
}

/* Hero Layouts: Centered Glow & Split */
.bh-hero-inner {
  display: grid;
  gap: clamp(2rem, 4vw, 3.5rem);
  align-items: center;
}

.bh-hero[data-bh-variant="centered"] .bh-hero-inner {
  grid-template-columns: 1fr;
  text-align: center;
  justify-items: center;
}

.bh-hero[data-bh-variant="split"] .bh-hero-inner {
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  text-align: left;
}

.bh-hero-copy {
  max-width: 44rem;
}

.bh-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.375rem 0.875rem;
  margin-bottom: 1.25rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--glass-border);
  color: var(--accent);
  font-size: 0.8125rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  box-shadow: var(--shadow-sm);
}

.bh-eyebrow-dot {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 9999px;
  background-color: var(--accent);
  box-shadow: 0 0 10px var(--accent);
}

.bh-headline {
  margin: 0 0 1.25rem;
  font-size: clamp(2.125rem, 4.8vw, 3.75rem);
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.025em;
  color: var(--text);
}

.bh-headline-accent {
  background: linear-gradient(120deg, var(--primary), var(--accent));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.bh-subcopy {
  margin: 0 0 2rem;
  font-size: clamp(1rem, 1.5vw, 1.1875rem);
  line-height: 1.65;
  color: var(--text-muted);
  max-width: 38rem;
}

.bh-hero[data-bh-variant="centered"] .bh-subcopy {
  margin-inline: auto;
}

/* Hero CTA Row */
.bh-cta-group {
  display: flex;
  flex-wrap: wrap;
  gap: 0.875rem;
  align-items: center;
}

.bh-hero[data-bh-variant="centered"] .bh-cta-group {
  justify-content: center;
}

.bh-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.875rem;
  padding: 0.75rem 1.5rem;
  border-radius: 0.625rem;
  border: 1px solid transparent;
  font-family: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color 180ms ease,
    border-color 180ms ease,
    transform 180ms cubic-bezier(0.22, 1, 0.36, 1),
    box-shadow 180ms ease;
}

.bh-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.bh-btn--primary {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-md);
}

.bh-btn--primary:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}

.bh-btn--secondary {
  background-color: var(--surface);
  border-color: var(--border);
  color: var(--text);
}

.bh-btn--secondary:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  transform: translateY(-2px);
}

/* Split Hero Visual Frame */
.bh-hero-media {
  position: relative;
  border-radius: 1.25rem;
  padding: 1.5rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

.bh-media-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.bh-metric-tile {
  padding: 1rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
}

.bh-metric-value {
  display: block;
  font-size: clamp(1.375rem, 2.2vw, 1.75rem);
  font-weight: 800;
  color: var(--text);
  line-height: 1.2;
}

.bh-metric-label {
  display: block;
  margin-top: 0.25rem;
  font-size: 0.8125rem;
  color: var(--text-subtle);
}

/* Section Header for Bento Grid */
.bh-section-header {
  max-width: 40rem;
  margin-bottom: clamp(2rem, 4vw, 3rem);
}

.bh-section-title {
  margin: 0 0 0.75rem;
  font-size: clamp(1.625rem, 3vw, 2.375rem);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.bh-section-desc {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

/* Asymmetric 12-Column Bento Grid */
.bh-bento-grid {
  display: grid;
  grid-template-columns: repeat(12, minmax(0, 1fr));
  grid-auto-rows: minmax(11.5rem, auto);
  grid-auto-flow: dense;
  gap: 1.25rem;
}

.bh-card {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.25rem;
  padding: 1.5rem;
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  overflow: hidden;
  transition:
    transform 220ms cubic-bezier(0.22, 1, 0.36, 1),
    border-color 220ms ease,
    box-shadow 220ms ease;
}

.bh-card:hover {
  transform: translateY(-4px);
  border-color: var(--border-focus);
  box-shadow: var(--shadow-lg);
}

.bh-card--featured {
  background:
    radial-gradient(circle at top right, color-mix(in srgb, var(--primary) 18%, transparent), transparent 60%),
    var(--card-bg);
}

/* Bento Span Utilities (Desktop 12-Col) */
.bh-card[data-bh-span="2x2"] {
  grid-column: span 6;
  grid-row: span 2;
}

.bh-card[data-bh-span="2x1"] {
  grid-column: span 6;
  grid-row: span 1;
}

.bh-card[data-bh-span="1x2"] {
  grid-column: span 4;
  grid-row: span 2;
}

.bh-card[data-bh-span="1x1"],
.bh-card:not([data-bh-span]) {
  grid-column: span 4;
  grid-row: span 1;
}

.bh-card[data-bh-span="full"] {
  grid-column: span 12;
  grid-row: span 1;
}

.bh-card-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--accent);
  flex-shrink: 0;
}

.bh-card-title {
  margin: 0 0 0.5rem;
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.3;
  color: var(--text);
}

.bh-card-text {
  margin: 0;
  font-size: 0.9375rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.bh-card-meta {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  font-size: 0.8125rem;
  font-weight: 600;
  color: var(--primary);
  text-decoration: none;
}

.bh-card-meta:hover {
  color: var(--primary-hover);
  text-decoration: underline;
}

.bh-card-meta:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

/* Tablet Breakpoint (<= 768px) */
@media (max-width: 768px) {
  .bh-hero[data-bh-variant="split"] .bh-hero-inner {
    grid-template-columns: 1fr;
  }

  .bh-bento-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-auto-rows: auto;
  }

  .bh-card[data-bh-span="2x2"],
  .bh-card[data-bh-span="2x1"],
  .bh-card[data-bh-span="full"] {
    grid-column: span 2;
    grid-row: span 1;
  }

  .bh-card[data-bh-span="1x2"],
  .bh-card[data-bh-span="1x1"],
  .bh-card:not([data-bh-span]) {
    grid-column: span 1;
    grid-row: span 1;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .bh-section {
    padding-inline: 1rem;
  }

  .bh-cta-group {
    flex-direction: column;
    align-items: stretch;
  }

  .bh-btn {
    width: 100%;
  }

  .bh-bento-grid {
    grid-template-columns: 1fr;
  }

  .bh-card[data-bh-span] {
    grid-column: span 1;
    grid-row: span 1;
  }

  .bh-media-metrics {
    grid-template-columns: 1fr;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .bh-btn,
  .bh-card {
    transition: none;
  }

  .bh-btn:hover,
  .bh-card:hover {
    transform: none;
  }
}
```

## Split & Glow Hero Markup Partial (`frontend/partials/hero-section.html`)

```html
<!-- Switch data-bh-variant between "split" and "centered" -->
<section
  class="bh-section bh-hero"
  data-bh-variant="split"
  aria-labelledby="bh-hero-heading"
>
  <div class="bh-hero-glow" aria-hidden="true"></div>

  <div class="bh-container bh-hero-inner">
    <div class="bh-hero-copy">
      <div class="bh-eyebrow">
        <span class="bh-eyebrow-dot" aria-hidden="true"></span>
        <span>Zero-Dependency Architecture</span>
      </div>

      <h1 id="bh-hero-heading" class="bh-headline">
        Ship Modern Interfaces at
        <span class="bh-headline-accent">Production Speed</span>
      </h1>

      <p class="bh-subcopy">
        Composable HTML5, CSS3, and Vanilla JavaScript blueprints engineered for
        accessibility, instant theme switching, and clean responsive scaling across every device.
      </p>

      <div class="bh-cta-group">
        <a href="#features" class="bh-btn bh-btn--primary">Get Started</a>
        <a href="#documentation" class="bh-btn bh-btn--secondary">View Blueprints</a>
      </div>
    </div>

    <div class="bh-hero-media" aria-label="Platform performance highlights">
      <div class="bh-media-metrics">
        <div class="bh-metric-tile">
          <span class="bh-metric-value">100%</span>
          <span class="bh-metric-label">WCAG 2.1 AA Ready</span>
        </div>
        <div class="bh-metric-tile">
          <span class="bh-metric-value">0 KB</span>
          <span class="bh-metric-label">External Dependencies</span>
        </div>
        <div class="bh-metric-tile">
          <span class="bh-metric-value">&lt; 16ms</span>
          <span class="bh-metric-label">First Paint Hydration</span>
        </div>
        <div class="bh-metric-tile">
          <span class="bh-metric-value">3-State</span>
          <span class="bh-metric-label">Dark / Light / System</span>
        </div>
      </div>
    </div>
  </div>
</section>
```

## Asymmetric Bento Grid Markup Partial (`frontend/partials/bento-grid.html`)

```html
<section
  id="features"
  class="bh-section"
  aria-labelledby="bh-bento-heading"
>
  <div class="bh-container">
    <header class="bh-section-header">
      <h2 id="bh-bento-heading" class="bh-section-title">
        Engineered for Clarity and Scale
      </h2>
      <p class="bh-section-desc">
        Asymmetric grid cards adapt cleanly from a 12-column desktop showcase to a
        2-column tablet layout and a single-column mobile stack.
      </p>
    </header>

    <div class="bh-bento-grid">
      <article class="bh-card bh-card--featured" data-bh-span="2x2">
        <div>
          <div class="bh-card-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon>
            </svg>
          </div>
          <h3 class="bh-card-title">Token-Driven Visual Cohesion</h3>
          <p class="bh-card-text">
            Every surface, border, shadow, and accent inherits directly from your Master CSS
            custom properties, ensuring dark and light modes stay consistent without duplicate stylesheets.
          </p>
        </div>
        <a href="#tokens" class="bh-card-meta">Explore token map &rarr;</a>
      </article>

      <article class="bh-card" data-bh-span="2x1">
        <div>
          <div class="bh-card-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="2" y="3" width="20" height="14" rx="2"></rect>
              <line x1="8" y1="21" x2="16" y2="21"></line>
              <line x1="12" y1="17" x2="12" y2="21"></line>
            </svg>
          </div>
          <h3 class="bh-card-title">Fluid Responsive Breakpoints</h3>
          <p class="bh-card-text">
            Fluid typography and dense CSS Grid packing prevent horizontal overflow across
            desktop, tablet, and compact mobile screens.
          </p>
        </div>
      </article>

      <article class="bh-card" data-bh-span="2x1">
        <div>
          <div class="bh-card-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
            </svg>
          </div>
          <h3 class="bh-card-title">Accessible by Default</h3>
          <p class="bh-card-text">
            Built with semantic landmarks, high-contrast focus rings, and automatic
            reduced-motion fallbacks for assistive technologies.
          </p>
        </div>
      </article>

      <article class="bh-card" data-bh-span="1x1">
        <div>
          <h3 class="bh-card-title">Zero Framework Lock-In</h3>
          <p class="bh-card-text">
            Drop into static HTML, PHP, Node.js, or Python templates without a build step.
          </p>
        </div>
      </article>

      <article class="bh-card" data-bh-span="1x1">
        <div>
          <h3 class="bh-card-title">Glassmorphism Depth</h3>
          <p class="bh-card-text">
            Translucent surfaces with backdrop blur and subtle hover elevation.
          </p>
        </div>
      </article>

      <article class="bh-card" data-bh-span="1x1">
        <div>
          <h3 class="bh-card-title">Fast Token Adaptation</h3>
          <p class="bh-card-text">
            Swap brand colors and card spans in seconds via HTML data attributes.
          </p>
        </div>
      </article>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

* **`hero_variant` Slot:** Switch `data-bh-variant` on `<section class="bh-section bh-hero">` between `"split"` (2-column copy + media) and `"centered"` (centered ambient glow). Remove `.bh-hero-media` if you want a pure typography centered hero.
* **`hero_headline` Slot:** Replace the text inside `.bh-headline` and wrap key emphasis words in `<span class="bh-headline-accent">` to apply the primary-to-accent gradient.
* **`hero_cta_primary` Slot:** Update the `href` and label on `.bh-btn--primary` and `.bh-btn--secondary`, or wire `.bh-btn` with `data-md-open="your-modal-id"` to launch a modal from `ui-modal-drawer`.
* **`bento_card_spans` Slot:** Control desktop card proportions by setting `data-bh-span` on each `<article class="bh-card">` to `"2x2"`, `"2x1"`, `"1x2"`, `"1x1"`, or `"full"`. Ensure row spans sum cleanly to 12 columns on desktop.
* **Custom Media Inside Hero:** Replace `.bh-media-metrics` inside `.bh-hero-media` with an `<img>` (`width`, `height`, `alt`, `loading="eager"`) or an interactive preview widget without changing the outer frame styles.
