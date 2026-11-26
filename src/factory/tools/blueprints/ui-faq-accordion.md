---
id: ui-faq-accordion
name: Accessible FAQ Accordion
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [accordion_mode, default_open_index, section_heading, show_expand_all]
tags: [faq, accordion, disclosure, aria, accessibility, responsive, interactive]
priority: 75
---

# Accessible FAQ Accordion

A production-grade, zero-dependency FAQ Accordion engineered to the W3C WAI-ARIA Authoring Practices Guide. It supports both single-open (exclusive) and multi-open modes via data attributes, smooth CSS Grid `0fr` to `1fr` height transitions, full keyboard navigation (`Enter`, `Space`, `ArrowUp`, `ArrowDown`, `Home`, `End`), an optional "Expand All / Collapse All" control, and 100% alignment with your Master CSS dark and light tokens.

## FAQ Accordion Styles (`frontend/assets/css/faq-accordion.css`)

```css
/* ==========================================================================
   Accessible FAQ Accordion
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.faq-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.faq-container {
  width: 100%;
  max-width: 52rem;
  margin-inline: auto;
}

.faq-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1.25rem;
  margin-bottom: clamp(2rem, 3.5vw, 2.75rem);
}

.faq-header-copy {
  max-width: 36rem;
}

.faq-title {
  margin: 0 0 0.625rem;
  font-size: clamp(1.75rem, 3.2vw, 2.5rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.faq-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.faq-toggle-all {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.375rem;
  padding: 0.4375rem 0.9375rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.faq-toggle-all:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  color: var(--text);
}

.faq-toggle-all:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.faq-toggle-all[hidden] {
  display: none;
}

.faq-list {
  display: flex;
  flex-direction: column;
  gap: 0.875rem;
}

.faq-item {
  border-radius: 1rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-sm);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  overflow: hidden;
  transition: border-color 200ms ease, box-shadow 200ms ease;
}

.faq-item.is-open {
  border-color: color-mix(in srgb, var(--primary) 55%, var(--border));
  box-shadow: var(--shadow-md);
}

.faq-heading {
  margin: 0;
  font-size: inherit;
}

.faq-trigger {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.25rem 1.5rem;
  border: none;
  background-color: transparent;
  color: var(--text);
  font-family: inherit;
  font-size: 1.0625rem;
  font-weight: 600;
  line-height: 1.45;
  text-align: left;
  cursor: pointer;
  transition: background-color 160ms ease, color 160ms ease;
}

.faq-trigger:hover {
  background-color: var(--surface-hover);
}

.faq-trigger:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -2px;
  border-radius: 0.875rem;
}

.faq-question {
  flex: 1 1 auto;
  min-width: 0;
}

.faq-icon-wrap {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2rem;
  height: 2rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-muted);
  flex-shrink: 0;
  transition:
    background-color 200ms ease,
    border-color 200ms ease,
    color 200ms ease,
    transform 240ms cubic-bezier(0.22, 1, 0.36, 1);
}

.faq-trigger[aria-expanded="true"] .faq-icon-wrap {
  background-color: color-mix(in srgb, var(--primary) 16%, transparent);
  border-color: color-mix(in srgb, var(--primary) 50%, transparent);
  color: var(--primary);
  transform: rotate(180deg);
}

.faq-chevron {
  width: 1.125rem;
  height: 1.125rem;
  display: block;
}

.faq-panel {
  display: grid;
  grid-template-rows: 0fr;
  opacity: 0;
  transition:
    grid-template-rows 260ms cubic-bezier(0.22, 1, 0.36, 1),
    opacity 200ms ease;
}

.faq-item.is-open .faq-panel {
  grid-template-rows: 1fr;
  opacity: 1;
}

.faq-panel-inner {
  overflow: hidden;
}

.faq-answer {
  padding: 0 1.5rem 1.375rem;
  color: var(--text-muted);
  font-size: 0.9375rem;
  line-height: 1.65;
}

.faq-answer > :first-child {
  margin-top: 0;
}

.faq-answer > :last-child {
  margin-bottom: 0;
}

.faq-answer a {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.faq-answer a:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.125rem;
}

.faq-sr-only {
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
  .faq-trigger {
    padding: 1.125rem 1.25rem;
    font-size: 1rem;
  }

  .faq-answer {
    padding: 0 1.25rem 1.25rem;
  }
}

@media (max-width: 480px) {
  .faq-section {
    padding-inline: 1rem;
  }

  .faq-header {
    align-items: flex-start;
  }

  .faq-toggle-all {
    width: 100%;
  }

  .faq-trigger {
    padding: 1rem 1.125rem;
    font-size: 0.9375rem;
  }

  .faq-answer {
    padding: 0 1.125rem 1.125rem;
    font-size: 0.9rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .faq-item,
  .faq-trigger,
  .faq-icon-wrap,
  .faq-panel,
  .faq-toggle-all {
    transition: none;
  }
}
```

## FAQ Accordion Controller (`frontend/assets/js/faq-accordion.js`)

```javascript
/**
 * Accessible FAQ Accordion Controller.
 * Supports single-open ("single") and multi-open ("multi") modes,
 * WAI-ARIA keyboard navigation (ArrowUp, ArrowDown, Home, End),
 * inert hidden panels, and an optional Expand All / Collapse All toggle.
 */
(() => {
  'use strict';

  function initAccordionInstance(root) {
    if (root.dataset.faqInitialized === 'true') return;
    root.dataset.faqInitialized = 'true';

    const mode = root.dataset.faqMode === 'multi' ? 'multi' : 'single';
    const items = Array.from(root.querySelectorAll('[data-faq-item]'));
    const toggleAllBtn = root.querySelector('[data-faq-toggle-all]');
    const statusRegion = root.querySelector('[data-faq-status]');

    if (!items.length) return;

    const pairs = items
      .map((item) => {
        const trigger = item.querySelector('[data-faq-trigger]');
        const panel = item.querySelector('[data-faq-panel]');
        return trigger && panel ? { item, trigger, panel } : null;
      })
      .filter(Boolean);

    if (!pairs.length) return;

    function setItemState(pair, isOpen) {
      pair.item.classList.toggle('is-open', isOpen);
      pair.trigger.setAttribute('aria-expanded', String(isOpen));
      pair.panel.setAttribute('aria-hidden', String(!isOpen));

      if ('inert' in pair.panel) {
        pair.panel.inert = !isOpen;
      }
    }

    function syncToggleAllButton() {
      if (!toggleAllBtn) return;

      if (mode === 'single') {
        toggleAllBtn.hidden = true;
        return;
      }

      toggleAllBtn.hidden = false;
      const allOpen = pairs.every(
        (pair) => pair.trigger.getAttribute('aria-expanded') === 'true'
      );
      toggleAllBtn.setAttribute('aria-pressed', String(allOpen));
      toggleAllBtn.textContent = allOpen ? 'Collapse All' : 'Expand All';
    }

    function togglePair(targetPair) {
      const currentlyOpen =
        targetPair.trigger.getAttribute('aria-expanded') === 'true';
      const nextOpen = !currentlyOpen;

      if (mode === 'single' && nextOpen) {
        pairs.forEach((pair) => {
          if (pair !== targetPair) {
            setItemState(pair, false);
          }
        });
      }

      setItemState(targetPair, nextOpen);
      syncToggleAllButton();

      root.dispatchEvent(
        new CustomEvent('faq:toggle', {
          bubbles: true,
          detail: {
            id: targetPair.panel.id,
            expanded: nextOpen,
            mode
          }
        })
      );
    }

    pairs.forEach((pair, index) => {
      pair.trigger.addEventListener('click', () => togglePair(pair));

      pair.trigger.addEventListener('keydown', (event) => {
        let targetIndex = -1;

        if (event.key === 'ArrowDown') {
          targetIndex = (index + 1) % pairs.length;
        } else if (event.key === 'ArrowUp') {
          targetIndex = (index - 1 + pairs.length) % pairs.length;
        } else if (event.key === 'Home') {
          targetIndex = 0;
        } else if (event.key === 'End') {
          targetIndex = pairs.length - 1;
        }

        if (targetIndex !== -1) {
          event.preventDefault();
          pairs[targetIndex].trigger.focus();
        }
      });
    });

    if (toggleAllBtn) {
      toggleAllBtn.addEventListener('click', () => {
        const allOpen = pairs.every(
          (pair) => pair.trigger.getAttribute('aria-expanded') === 'true'
        );
        const nextState = !allOpen;

        pairs.forEach((pair) => setItemState(pair, nextState));
        syncToggleAllButton();

        if (statusRegion) {
          statusRegion.textContent = nextState
            ? 'All FAQ items expanded.'
            : 'All FAQ items collapsed.';
        }
      });
    }

    const defaultIndexRaw = root.dataset.faqDefaultOpen;
    const defaultIndex =
      defaultIndexRaw !== undefined && defaultIndexRaw !== ''
        ? Number.parseInt(defaultIndexRaw, 10)
        : -1;

    pairs.forEach((pair, idx) => {
      const hasDefaultIndex = Number.isInteger(defaultIndex) && defaultIndex >= 0;
      const shouldOpen = hasDefaultIndex
        ? idx === defaultIndex
        : pair.trigger.getAttribute('aria-expanded') === 'true';

      setItemState(pair, shouldOpen);
    });

    syncToggleAllButton();
  }

  function initFaqAccordion() {
    document.querySelectorAll('[data-faq-root]').forEach(initAccordionInstance);
  }

  window.initFaqAccordion = initFaqAccordion;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initFaqAccordion);
  } else {
    initFaqAccordion();
  }
})();
```

## FAQ Accordion Markup Partial (`frontend/partials/faq-accordion.html`)

```html
<section
  id="faq"
  class="faq-section"
  data-faq-root
  data-faq-mode="single"
  data-faq-default-open="0"
  aria-labelledby="faq-heading"
>
  <div class="faq-container">
    <header class="faq-header">
      <div class="faq-header-copy">
        <h2 id="faq-heading" class="faq-title">Frequently Asked Questions</h2>
        <p class="faq-subtitle">
          Clear answers about architecture, customization, and accessibility support.
        </p>
      </div>

      <button
        type="button"
        class="faq-toggle-all"
        data-faq-toggle-all
        aria-pressed="false"
        hidden
      >
        Expand All
      </button>
    </header>

    <div class="faq-list">
      <article class="faq-item is-open" data-faq-item>
        <h3 class="faq-heading">
          <button
            type="button"
            id="faq-btn-1"
            class="faq-trigger"
            data-faq-trigger
            aria-expanded="true"
            aria-controls="faq-panel-1"
          >
            <span class="faq-question">Does this component require any external libraries or frameworks?</span>
            <span class="faq-icon-wrap" aria-hidden="true">
              <svg class="faq-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </span>
          </button>
        </h3>
        <div
          id="faq-panel-1"
          class="faq-panel"
          role="region"
          aria-labelledby="faq-btn-1"
          aria-hidden="false"
          data-faq-panel
        >
          <div class="faq-panel-inner">
            <div class="faq-answer">
              <p>
                No. It is built entirely with semantic HTML5, modern CSS3 Grid transitions,
                and Vanilla ES6 JavaScript. You can drop it into static sites or server-rendered
                templates without a build step.
              </p>
            </div>
          </div>
        </div>
      </article>

      <article class="faq-item" data-faq-item>
        <h3 class="faq-heading">
          <button
            type="button"
            id="faq-btn-2"
            class="faq-trigger"
            data-faq-trigger
            aria-expanded="false"
            aria-controls="faq-panel-2"
          >
            <span class="faq-question">Can I switch between single-open and multi-open behavior?</span>
            <span class="faq-icon-wrap" aria-hidden="true">
              <svg class="faq-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </span>
          </button>
        </h3>
        <div
          id="faq-panel-2"
          class="faq-panel"
          role="region"
          aria-labelledby="faq-btn-2"
          aria-hidden="true"
          data-faq-panel
        >
          <div class="faq-panel-inner">
            <div class="faq-answer">
              <p>
                Yes. Change <code>data-faq-mode</code> on the section container from
                <code>"single"</code> to <code>"multi"</code>. In multi-open mode, the
                Expand All / Collapse All button activates automatically.
              </p>
            </div>
          </div>
        </div>
      </article>

      <article class="faq-item" data-faq-item>
        <h3 class="faq-heading">
          <button
            type="button"
            id="faq-btn-3"
            class="faq-trigger"
            data-faq-trigger
            aria-expanded="false"
            aria-controls="faq-panel-3"
          >
            <span class="faq-question">How does it stay consistent with both dark and light themes?</span>
            <span class="faq-icon-wrap" aria-hidden="true">
              <svg class="faq-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </span>
          </button>
        </h3>
        <div
          id="faq-panel-3"
          class="faq-panel"
          role="region"
          aria-labelledby="faq-btn-3"
          aria-hidden="true"
          data-faq-panel
        >
          <div class="faq-panel-inner">
            <div class="faq-answer">
              <p>
                Every surface, border, text color, and focus ring inherits directly from your
                Master CSS <code>:root</code> custom properties, so toggling dark or light mode
                updates the entire accordion automatically.
              </p>
            </div>
          </div>
        </div>
      </article>

      <article class="faq-item" data-faq-item>
        <h3 class="faq-heading">
          <button
            type="button"
            id="faq-btn-4"
            class="faq-trigger"
            data-faq-trigger
            aria-expanded="false"
            aria-controls="faq-panel-4"
          >
            <span class="faq-question">Is keyboard navigation supported for screen readers?</span>
            <span class="faq-icon-wrap" aria-hidden="true">
              <svg class="faq-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="6 9 12 15 18 9"></polyline>
              </svg>
            </span>
          </button>
        </h3>
        <div
          id="faq-panel-4"
          class="faq-panel"
          role="region"
          aria-labelledby="faq-btn-4"
          aria-hidden="true"
          data-faq-panel
        >
          <div class="faq-panel-inner">
            <div class="faq-answer">
              <p>
                Yes. Users can toggle items with <code>Enter</code> or <code>Space</code>,
                move between headings using <code>ArrowUp</code>, <code>ArrowDown</code>,
                <code>Home</code>, and <code>End</code>, and collapsed panels are marked
                <code>inert</code> so focus never lands on hidden links.
              </p>
            </div>
          </div>
        </div>
      </article>
    </div>

    <span class="faq-sr-only" role="status" aria-live="polite" data-faq-status></span>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`accordion_mode` Slot:** Set `data-faq-mode` on `<section data-faq-root>` to `"single"` (only one panel open at a time) or `"multi"` (multiple panels can remain open simultaneously).
- **`default_open_index` Slot:** Set `data-faq-default-open` to a zero-based index (e.g., `"0"` to open the first item on load) or remove the attribute to start with all items collapsed.
- **`section_heading` Slot:** Update the `#faq-heading` title and `.faq-subtitle` copy, and ensure each added `<article class="faq-item">` has unique matching `id` / `aria-controls` / `aria-labelledby` pairs.
- **`show_expand_all` Slot:** The `[data-faq-toggle-all]` button automatically reveals itself when `data-faq-mode="multi"` is active; remove the button element if you do not want a bulk toggle in multi-open mode.
- **Dynamic Injection & Events:** If FAQ items are rendered asynchronously, call `window.initFaqAccordion()` after insertion, and listen for the `faq:toggle` custom event (`event.detail`) for analytics tracking.
