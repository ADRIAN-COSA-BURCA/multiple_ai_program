---
id: ui-lightbox-carousel
name: Touch-Swipeable Image Lightbox & Carousel
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [aspect_ratio, enable_lightbox, loop_slides, show_thumbnails]
tags: [carousel, lightbox, gallery, dialog, touch-swipe, accessibility, responsive]
priority: 72
---

# Touch-Swipeable Image Lightbox & Carousel

A production-grade, zero-dependency media gallery combining a CSS `scroll-snap` horizontal carousel with a native HTML5 `<dialog>` lightbox. It supports touch swipe gestures in both inline and lightbox views, full keyboard navigation (`ArrowLeft`, `ArrowRight`, `Home`, `End`, `Escape`), optional thumbnail strip and loop controls, `aria-live="polite"` slide announcements, automatic focus restoration, and 100% alignment with your Master CSS dark and light tokens.

## Lightbox & Carousel Styles (`frontend/assets/css/lightbox-carousel.css`)

```css
/* ==========================================================================
   Touch-Swipeable Image Lightbox & Carousel
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   ========================================================================== */

.lc-section {
  --lc-aspect-ratio: 16 / 9;
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.lc-container {
  width: 100%;
  max-width: 68rem;
  margin-inline: auto;
}

.lc-header {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1.75rem;
}

.lc-header-copy {
  max-width: 40rem;
}

.lc-title {
  margin: 0 0 0.5rem;
  font-size: clamp(1.625rem, 3.2vw, 2.375rem);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}

.lc-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

.lc-counter {
  font-size: 0.875rem;
  font-weight: 600;
  padding: 0.375rem 0.75rem;
  border-radius: 9999px;
  background-color: var(--surface);
  border: 1px solid var(--border);
  color: var(--text-muted);
  white-space: nowrap;
}

.lc-stage {
  position: relative;
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.lc-track {
  display: flex;
  overflow-x: auto;
  scroll-snap-type: x mandatory;
  scroll-behavior: smooth;
  scrollbar-width: none;
  -webkit-overflow-scrolling: touch;
}

.lc-track::-webkit-scrollbar {
  display: none;
}

.lc-slide {
  flex: 0 0 100%;
  width: 100%;
  scroll-snap-align: center;
  scroll-snap-stop: always;
  position: relative;
  margin: 0;
}

.lc-slide-trigger {
  position: relative;
  display: block;
  width: 100%;
  aspect-ratio: var(--lc-aspect-ratio);
  padding: 0;
  border: none;
  background-color: var(--surface);
  cursor: zoom-in;
  overflow: hidden;
}

.lc-carousel[data-lc-lightbox="false"] .lc-slide-trigger {
  cursor: default;
}

.lc-slide-trigger:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: -3px;
}

.lc-img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  background-color: var(--surface);
  transition: transform 320ms cubic-bezier(0.22, 1, 0.36, 1);
}

.lc-carousel[data-lc-lightbox="true"] .lc-slide-trigger:hover .lc-img {
  transform: scale(1.02);
}

.lc-zoom-badge {
  position: absolute;
  top: 1rem;
  right: 1rem;
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.375rem 0.75rem;
  border-radius: 9999px;
  background-color: rgba(11, 15, 25, 0.76);
  border: 1px solid rgba(255, 255, 255, 0.18);
  color: #f8fafc;
  font-size: 0.75rem;
  font-weight: 600;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  pointer-events: none;
}

.lc-carousel[data-lc-lightbox="false"] .lc-zoom-badge {
  display: none;
}

.lc-caption {
  padding: 1rem 1.5rem;
  background-color: var(--surface);
  border-top: 1px solid var(--border);
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--text-muted);
}

.lc-nav-btn {
  position: absolute;
  top: calc(50% - 1.5rem);
  transform: translateY(-50%);
  z-index: 2;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.75rem;
  height: 2.75rem;
  padding: 0;
  border-radius: 9999px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  background-color: rgba(11, 15, 25, 0.72);
  color: #f8fafc;
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  cursor: pointer;
  box-shadow: var(--shadow-md);
  transition: background-color 180ms ease, border-color 180ms ease, transform 180ms ease, opacity 180ms ease;
}

.lc-nav-btn--prev {
  left: 1rem;
}

.lc-nav-btn--next {
  right: 1rem;
}

.lc-nav-btn:hover:not(:disabled) {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
}

.lc-nav-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.lc-nav-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.lc-dots {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  margin-top: 1.125rem;
}

.lc-dot {
  width: 0.625rem;
  height: 0.625rem;
  padding: 0;
  border-radius: 9999px;
  border: 1px solid var(--border);
  background-color: var(--surface-hover);
  cursor: pointer;
  transition: width 220ms cubic-bezier(0.22, 1, 0.36, 1), background-color 180ms ease, border-color 180ms ease;
}

.lc-dot:hover {
  border-color: var(--border-focus);
}

.lc-dot:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.lc-dot[aria-current="true"] {
  width: 1.75rem;
  background-color: var(--primary);
  border-color: var(--primary);
}

.lc-thumbs {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(5.5rem, 7.5rem));
  justify-content: center;
  gap: 0.75rem;
  margin-top: 1.125rem;
}

.lc-carousel[data-lc-show-thumbs="false"] .lc-thumbs {
  display: none;
}

.lc-thumb {
  position: relative;
  aspect-ratio: 16 / 10;
  padding: 0;
  border-radius: 0.5rem;
  border: 2px solid transparent;
  background-color: var(--surface);
  overflow: hidden;
  cursor: pointer;
  opacity: 0.65;
  transition: opacity 180ms ease, border-color 180ms ease, transform 180ms ease;
}

.lc-thumb:hover {
  opacity: 0.92;
  transform: translateY(-2px);
}

.lc-thumb:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.lc-thumb[aria-current="true"] {
  opacity: 1;
  border-color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.lc-thumb img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.lc-dialog {
  box-sizing: border-box;
  margin: auto;
  padding: 0;
  width: min(72rem, calc(100vw - 2rem));
  max-width: calc(100vw - 2rem);
  max-height: calc(100dvh - 2rem);
  border-radius: 1rem;
  border: 1px solid var(--glass-border);
  background-color: var(--card-bg);
  color: var(--text);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  overflow: hidden;
  overscroll-behavior: contain;
  opacity: 0;
  transform: scale(0.97);
  transition:
    opacity 200ms ease,
    transform 220ms cubic-bezier(0.22, 1, 0.36, 1),
    overlay 220ms allow-discrete,
    display 220ms allow-discrete;
}

.lc-dialog[open] {
  display: flex;
  flex-direction: column;
  opacity: 1;
  transform: scale(1);
}

@starting-style {
  .lc-dialog[open] {
    opacity: 0;
    transform: scale(0.97);
  }
}

.lc-dialog::backdrop {
  background-color: rgba(2, 6, 23, 0.84);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}

.lc-dialog-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.875rem 1.25rem;
  background-color: var(--surface);
  border-bottom: 1px solid var(--border);
  flex-shrink: 0;
}

.lc-dialog-counter {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-muted);
}

.lc-dialog-close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.25rem;
  height: 2.25rem;
  padding: 0;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: transparent;
  color: var(--text-muted);
  cursor: pointer;
  transition: background-color 160ms ease, color 160ms ease;
}

.lc-dialog-close:hover {
  background-color: var(--surface-hover);
  color: var(--text);
}

.lc-dialog-close:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.lc-dialog-viewport {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1 1 auto;
  min-height: 16rem;
  background-color: var(--bg);
  touch-action: pan-y;
  user-select: none;
  overflow: hidden;
}

.lc-dialog-img {
  display: block;
  max-width: 100%;
  max-height: 70dvh;
  width: auto;
  height: auto;
  object-fit: contain;
}

.lc-dialog-viewport .lc-nav-btn {
  top: 50%;
}

.lc-dialog-caption {
  margin: 0;
  padding: 0.9375rem 1.25rem;
  background-color: var(--surface);
  border-top: 1px solid var(--border);
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--text-muted);
  text-align: center;
  flex-shrink: 0;
}

html.lc-scroll-lock {
  overflow: hidden;
  scrollbar-gutter: stable;
}

.lc-sr-only {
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
  .lc-nav-btn {
    width: 2.375rem;
    height: 2.375rem;
  }

  .lc-caption {
    padding: 0.875rem 1.125rem;
    font-size: 0.875rem;
  }
}

@media (max-width: 480px) {
  .lc-section {
    padding-inline: 1rem;
  }

  .lc-nav-btn--prev {
    left: 0.5rem;
  }

  .lc-nav-btn--next {
    right: 0.5rem;
  }

  .lc-thumbs {
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.5rem;
  }

  .lc-dialog {
    width: calc(100vw - 1rem);
    max-width: calc(100vw - 1rem);
    max-height: calc(100dvh - 1rem);
  }
}

@media (prefers-reduced-motion: reduce) {
  .lc-track {
    scroll-behavior: auto;
  }

  .lc-img,
  .lc-nav-btn,
  .lc-dot,
  .lc-thumb,
  .lc-dialog,
  .lc-dialog-close {
    transition: none;
  }

  .lc-carousel[data-lc-lightbox="true"] .lc-slide-trigger:hover .lc-img,
  .lc-thumb:hover {
    transform: none;
  }
}
```

## Lightbox & Carousel Controller (`frontend/assets/js/lightbox-carousel.js`)

```javascript
/**
 * Accessible Touch-Swipeable Carousel & Native <dialog> Lightbox Controller.
 * Syncs scroll-snap slides, pagination dots, thumbnails, keyboard navigation,
 * pointer swipe gestures inside the lightbox, and focus restoration.
 */
(() => {
  'use strict';

  function initCarouselInstance(root) {
    if (root.dataset.lcInitialized === 'true') return;
    root.dataset.lcInitialized = 'true';

    const track = root.querySelector('[data-lc-track]');
    const slides = Array.from(root.querySelectorAll('[data-lc-slide]'));
    const prevBtn = root.querySelector('[data-lc-prev]');
    const nextBtn = root.querySelector('[data-lc-next]');
    const dots = Array.from(root.querySelectorAll('[data-lc-dot]'));
    const thumbs = Array.from(root.querySelectorAll('[data-lc-thumb]'));
    const counterEl = root.querySelector('[data-lc-counter]');
    const statusEl = root.querySelector('[data-lc-status]');

    const dialog = root.querySelector('[data-lc-dialog]');
    const dialogImg = dialog ? dialog.querySelector('[data-lc-dialog-img]') : null;
    const dialogCaption = dialog ? dialog.querySelector('[data-lc-dialog-caption]') : null;
    const dialogCounter = dialog ? dialog.querySelector('[data-lc-dialog-counter]') : null;
    const dialogPrev = dialog ? dialog.querySelector('[data-lc-dialog-prev]') : null;
    const dialogNext = dialog ? dialog.querySelector('[data-lc-dialog-next]') : null;
    const dialogClose = dialog ? dialog.querySelector('[data-lc-dialog-close]') : null;
    const dialogViewport = dialog ? dialog.querySelector('[data-lc-dialog-viewport]') : null;

    if (!track || !slides.length) return;

    const enableLoop = root.dataset.lcLoop !== 'false';
    const enableLightbox = root.dataset.lcLightbox !== 'false';
    const total = slides.length;

    let currentIndex = 0;
    let lastTriggerEl = null;
    let scrollTimer = null;

    const slideData = slides.map((slide) => {
      const img = slide.querySelector('img');
      const caption = slide.querySelector('figcaption');
      return {
        src: img ? img.currentSrc || img.getAttribute('src') || '' : '',
        alt: img ? img.getAttribute('alt') || '' : '',
        caption: caption ? caption.textContent.trim() : ''
      };
    });

    function prefersReducedMotion() {
      return (
        typeof window.matchMedia === 'function' &&
        window.matchMedia('(prefers-reduced-motion: reduce)').matches
      );
    }

    function updateLightboxContent() {
      if (!dialog || !dialog.open) return;
      const item = slideData[currentIndex];
      if (!item) return;

      if (dialogImg) {
        dialogImg.src = item.src;
        dialogImg.alt = item.alt;
      }
      if (dialogCaption) {
        dialogCaption.textContent = item.caption || item.alt;
      }
      if (dialogCounter) {
        dialogCounter.textContent = `${currentIndex + 1} / ${total}`;
      }
      if (dialogPrev) {
        dialogPrev.disabled = !enableLoop && currentIndex === 0;
      }
      if (dialogNext) {
        dialogNext.disabled = !enableLoop && currentIndex === total - 1;
      }
    }

    function syncUI({ announce = true } = {}) {
      if (counterEl) {
        counterEl.textContent = `${currentIndex + 1} / ${total}`;
      }

      if (prevBtn) {
        prevBtn.disabled = !enableLoop && currentIndex === 0;
      }
      if (nextBtn) {
        nextBtn.disabled = !enableLoop && currentIndex === total - 1;
      }

      dots.forEach((dot, idx) => {
        dot.setAttribute('aria-current', idx === currentIndex ? 'true' : 'false');
      });

      thumbs.forEach((thumb, idx) => {
        thumb.setAttribute('aria-current', idx === currentIndex ? 'true' : 'false');
      });

      if (announce && statusEl) {
        const caption = slideData[currentIndex]?.caption || slideData[currentIndex]?.alt || '';
        statusEl.textContent = `Slide ${currentIndex + 1} of ${total}${caption ? `: ${caption}` : ''}`;
      }

      updateLightboxContent();
    }

    function goToSlide(index, { scrollTrack = true, announce = true } = {}) {
      let nextIndex = index;
      if (enableLoop) {
        nextIndex = ((index % total) + total) % total;
      } else {
        nextIndex = Math.max(0, Math.min(total - 1, index));
      }

      currentIndex = nextIndex;

      if (scrollTrack) {
        const targetSlide = slides[currentIndex];
        if (targetSlide) {
          track.scrollTo({
            left: targetSlide.offsetLeft,
            behavior: prefersReducedMotion() ? 'auto' : 'smooth'
          });
        }
      }

      syncUI({ announce });

      root.dispatchEvent(
        new CustomEvent('lc:change', {
          bubbles: true,
          detail: { index: currentIndex, total }
        })
      );
    }

    if (prevBtn) {
      prevBtn.addEventListener('click', () => goToSlide(currentIndex - 1));
    }
    if (nextBtn) {
      nextBtn.addEventListener('click', () => goToSlide(currentIndex + 1));
    }

    dots.forEach((dot, idx) => {
      dot.addEventListener('click', () => goToSlide(idx));
    });

    thumbs.forEach((thumb, idx) => {
      thumb.addEventListener('click', () => goToSlide(idx));
    });

    track.addEventListener(
      'scroll',
      () => {
        window.clearTimeout(scrollTimer);
        scrollTimer = window.setTimeout(() => {
          const trackWidth = track.clientWidth || 1;
          const snappedIndex = Math.round(track.scrollLeft / trackWidth);
          if (snappedIndex !== currentIndex && snappedIndex >= 0 && snappedIndex < total) {
            currentIndex = snappedIndex;
            syncUI({ announce: true });
          }
        }, 90);
      },
      { passive: true }
    );

    root.addEventListener('keydown', (event) => {
      if (dialog && dialog.open) return;
      if (event.key === 'ArrowRight') {
        event.preventDefault();
        goToSlide(currentIndex + 1);
      } else if (event.key === 'ArrowLeft') {
        event.preventDefault();
        goToSlide(currentIndex - 1);
      } else if (event.key === 'Home') {
        event.preventDefault();
        goToSlide(0);
      } else if (event.key === 'End') {
        event.preventDefault();
        goToSlide(total - 1);
      }
    });

    if (enableLightbox && dialog && typeof dialog.showModal === 'function') {
      const openLightbox = (index, triggerEl) => {
        currentIndex = index;
        lastTriggerEl = triggerEl || document.activeElement;
        dialog.showModal();
        document.documentElement.classList.add('lc-scroll-lock');
        updateLightboxContent();
        if (dialogClose) dialogClose.focus({ preventScroll: true });
      };

      const closeLightbox = () => {
        if (dialog.open) dialog.close();
      };

      slides.forEach((slide, idx) => {
        const trigger = slide.querySelector('[data-lc-open]');
        if (trigger) {
          trigger.addEventListener('click', () => openLightbox(idx, trigger));
        }
      });

      if (dialogPrev) {
        dialogPrev.addEventListener('click', () => goToSlide(currentIndex - 1));
      }
      if (dialogNext) {
        dialogNext.addEventListener('click', () => goToSlide(currentIndex + 1));
      }
      if (dialogClose) {
        dialogClose.addEventListener('click', closeLightbox);
      }

      dialog.addEventListener('click', (event) => {
        if (event.target === dialog) closeLightbox();
      });

      dialog.addEventListener('keydown', (event) => {
        if (event.key === 'ArrowRight') {
          event.preventDefault();
          goToSlide(currentIndex + 1);
        } else if (event.key === 'ArrowLeft') {
          event.preventDefault();
          goToSlide(currentIndex - 1);
        } else if (event.key === 'Home') {
          event.preventDefault();
          goToSlide(0);
        } else if (event.key === 'End') {
          event.preventDefault();
          goToSlide(total - 1);
        }
      });

      if (dialogViewport) {
        let pointerStartX = null;

        dialogViewport.addEventListener('pointerdown', (event) => {
          pointerStartX = event.clientX;
        });

        dialogViewport.addEventListener('pointerup', (event) => {
          if (pointerStartX === null) return;
          const deltaX = event.clientX - pointerStartX;
          pointerStartX = null;

          if (Math.abs(deltaX) >= 45) {
            if (deltaX < 0) {
              goToSlide(currentIndex + 1);
            } else {
              goToSlide(currentIndex - 1);
            }
          }
        });

        dialogViewport.addEventListener('pointercancel', () => {
          pointerStartX = null;
        });
      }

      dialog.addEventListener('close', () => {
        document.documentElement.classList.remove('lc-scroll-lock');
        if (lastTriggerEl instanceof HTMLElement && document.contains(lastTriggerEl)) {
          lastTriggerEl.focus({ preventScroll: true });
        }
      });
    }

    syncUI({ announce: false });
  }

  function initLightboxCarousel() {
    document.querySelectorAll('[data-lc-root]').forEach(initCarouselInstance);
  }

  window.initLightboxCarousel = initLightboxCarousel;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLightboxCarousel);
  } else {
    initLightboxCarousel();
  }
})();
```

## Lightbox & Carousel Markup Partial (`frontend/partials/lightbox-carousel.html`)

```html
<section
  id="gallery"
  class="lc-section"
  aria-labelledby="lc-heading"
>
  <div class="lc-container">
    <header class="lc-header">
      <div class="lc-header-copy">
        <h2 id="lc-heading" class="lc-title">Project Showcase</h2>
        <p class="lc-subtitle">
          Swipe, use arrow keys, or click any frame to inspect in full-screen lightbox view.
        </p>
      </div>
      <span class="lc-counter" data-lc-counter aria-hidden="true">1 / 4</span>
    </header>

    <div
      class="lc-carousel"
      role="region"
      aria-roledescription="carousel"
      aria-label="Project screenshots"
      data-lc-root
      data-lc-lightbox="true"
      data-lc-loop="true"
      data-lc-show-thumbs="true"
    >
      <div class="lc-stage">
        <div class="lc-track" data-lc-track tabindex="0">
          <figure class="lc-slide" role="group" aria-roledescription="slide" aria-label="1 of 4" data-lc-slide>
            <button type="button" class="lc-slide-trigger" data-lc-open aria-label="Expand slide 1 in lightbox">
              <img
                src="/assets/img/gallery-1.jpg"
                alt="Analytics dashboard overview in dark mode"
                class="lc-img"
                width="1280"
                height="720"
                loading="eager"
              />
              <span class="lc-zoom-badge" aria-hidden="true">Expand</span>
            </button>
            <figcaption class="lc-caption">
              Real-time analytics dashboard with dark and light token support.
            </figcaption>
          </figure>

          <figure class="lc-slide" role="group" aria-roledescription="slide" aria-label="2 of 4" data-lc-slide>
            <button type="button" class="lc-slide-trigger" data-lc-open aria-label="Expand slide 2 in lightbox">
              <img
                src="/assets/img/gallery-2.jpg"
                alt="Modular blueprint library catalog interface"
                class="lc-img"
                width="1280"
                height="720"
                loading="lazy"
              />
              <span class="lc-zoom-badge" aria-hidden="true">Expand</span>
            </button>
            <figcaption class="lc-caption">
              Filterable blueprint vault with instant client-side keyword search.
            </figcaption>
          </figure>

          <figure class="lc-slide" role="group" aria-roledescription="slide" aria-label="3 of 4" data-lc-slide>
            <button type="button" class="lc-slide-trigger" data-lc-open aria-label="Expand slide 3 in lightbox">
              <img
                src="/assets/img/gallery-3.jpg"
                alt="Responsive mobile drawer and navigation preview"
                class="lc-img"
                width="1280"
                height="720"
                loading="lazy"
              />
              <span class="lc-zoom-badge" aria-hidden="true">Expand</span>
            </button>
            <figcaption class="lc-caption">
              Accessible mobile drawer and fluid responsive grid across breakpoints.
            </figcaption>
          </figure>

          <figure class="lc-slide" role="group" aria-roledescription="slide" aria-label="4 of 4" data-lc-slide>
            <button type="button" class="lc-slide-trigger" data-lc-open aria-label="Expand slide 4 in lightbox">
              <img
                src="/assets/img/gallery-4.jpg"
                alt="Automated deployment pipeline and metrics view"
                class="lc-img"
                width="1280"
                height="720"
                loading="lazy"
              />
              <span class="lc-zoom-badge" aria-hidden="true">Expand</span>
            </button>
            <figcaption class="lc-caption">
              Zero-dependency static export optimized for fast first-contentful paint.
            </figcaption>
          </figure>
        </div>

        <button type="button" class="lc-nav-btn lc-nav-btn--prev" data-lc-prev aria-label="Previous slide">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <polyline points="15 18 9 12 15 6"></polyline>
          </svg>
        </button>

        <button type="button" class="lc-nav-btn lc-nav-btn--next" data-lc-next aria-label="Next slide">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <polyline points="9 18 15 12 9 6"></polyline>
          </svg>
        </button>
      </div>

      <div class="lc-dots" role="group" aria-label="Choose a slide">
        <button type="button" class="lc-dot" data-lc-dot aria-label="Go to slide 1" aria-current="true"></button>
        <button type="button" class="lc-dot" data-lc-dot aria-label="Go to slide 2" aria-current="false"></button>
        <button type="button" class="lc-dot" data-lc-dot aria-label="Go to slide 3" aria-current="false"></button>
        <button type="button" class="lc-dot" data-lc-dot aria-label="Go to slide 4" aria-current="false"></button>
      </div>

      <div class="lc-thumbs" role="group" aria-label="Slide thumbnails">
        <button type="button" class="lc-thumb" data-lc-thumb aria-label="Preview slide 1" aria-current="true">
          <img src="/assets/img/gallery-1.jpg" alt="" loading="lazy" />
        </button>
        <button type="button" class="lc-thumb" data-lc-thumb aria-label="Preview slide 2" aria-current="false">
          <img src="/assets/img/gallery-2.jpg" alt="" loading="lazy" />
        </button>
        <button type="button" class="lc-thumb" data-lc-thumb aria-label="Preview slide 3" aria-current="false">
          <img src="/assets/img/gallery-3.jpg" alt="" loading="lazy" />
        </button>
        <button type="button" class="lc-thumb" data-lc-thumb aria-label="Preview slide 4" aria-current="false">
          <img src="/assets/img/gallery-4.jpg" alt="" loading="lazy" />
        </button>
      </div>

      <span class="lc-sr-only" role="status" aria-live="polite" data-lc-status></span>

      <dialog class="lc-dialog" data-lc-dialog aria-label="Image lightbox viewer">
        <div class="lc-dialog-bar">
          <span class="lc-dialog-counter" data-lc-dialog-counter>1 / 4</span>
          <button type="button" class="lc-dialog-close" data-lc-dialog-close aria-label="Close lightbox">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <line x1="18" y1="6" x2="6" y2="18"></line>
              <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
          </button>
        </div>

        <div class="lc-dialog-viewport" data-lc-dialog-viewport>
          <img src="" alt="" class="lc-dialog-img" data-lc-dialog-img />

          <button type="button" class="lc-nav-btn lc-nav-btn--prev" data-lc-dialog-prev aria-label="Previous image">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="15 18 9 12 15 6"></polyline>
            </svg>
          </button>

          <button type="button" class="lc-nav-btn lc-nav-btn--next" data-lc-dialog-next aria-label="Next image">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polyline points="9 18 15 12 9 6"></polyline>
            </svg>
          </button>
        </div>

        <p class="lc-dialog-caption" data-lc-dialog-caption></p>
      </dialog>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

* **`aspect_ratio` Slot:** Override `--lc-aspect-ratio` on `.lc-section` (default `16 / 9`) to `4 / 3`, `1 / 1`, or `21 / 9` to match your photography or screenshot dimensions.
* **`enable_lightbox` Slot:** Set `data-lc-lightbox="false"` on `[data-lc-root]` if you want an inline-only carousel without click-to-expand modal behavior.
* **`loop_slides` Slot:** Set `data-lc-loop="false"` to stop at the first and last slides and automatically disable the Prev/Next buttons at the boundaries.
* **`show_thumbnails` Slot:** Set `data-lc-show-thumbs="false"` to hide the thumbnail strip and rely solely on pagination dots and arrow controls.
* **Image Assets & Slide Count:** Replace `/assets/img/gallery-*.jpg` with your actual media paths, keeping `loading="eager"` on the first slide and `loading="lazy"` on subsequent slides, and ensure the number of `.lc-dot` and `.lc-thumb` buttons matches the number of `.lc-slide` items.
* **Dynamic Injection Hook:** If the gallery partial is injected asynchronously into the DOM, call `window.initLightboxCarousel()` immediately after insertion.
