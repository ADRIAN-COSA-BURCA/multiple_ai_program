---
id: ui-location-hours
name: Live Business Hours, Contact & Privacy-First Map Card
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg, --card-bg, --surface, --surface-hover, --glass-border, --border, --border-focus, --primary, --primary-hover, --accent, --text, --text-muted, --text-subtle, --shadow-sm, --shadow-md, --shadow-lg]
adaptable_slots: [business_timezone, weekly_schedule, address_text, phone_number, map_embed_url, enable_map_facade]
tags: [location, hours, open-now, map, copy-to-clipboard, local-business, accessibility, responsive]
priority: 71
---

# Live Business Hours, Contact & Privacy-First Map Card

A production-grade, zero-dependency location and opening-hours component built with semantic HTML5, CSS3, and Vanilla ES6 JavaScript. It evaluates opening hours against the venue's real-time local timezone via `Intl.DateTimeFormat`, highlights today's schedule automatically, provides one-click clipboard copy actions for address and phone numbers, and ships with a privacy-first interactive map facade that prevents third-party embeds from loading before user consent or click.

## Location & Hours Styles (`frontend/assets/css/location-hours.css`)

```css
/* ==========================================================================
   Live Business Hours, Contact & Privacy-First Map Card
   Consumes Master CSS :root tokens (compatible with dark and light themes).
   Semantic open/closed colors meet WCAG 2.1 AA (>= 4.5:1) in both themes.
   ========================================================================== */

:root {
  --lh-open-text: #6ee7b7;
  --lh-open-bg: rgba(16, 185, 129, 0.14);
  --lh-open-border: rgba(16, 185, 129, 0.42);
  --lh-open-dot: #10b981;
  --lh-closed-text: #fca5a5;
  --lh-closed-bg: rgba(239, 68, 68, 0.14);
  --lh-closed-border: rgba(239, 68, 68, 0.42);
  --lh-closed-dot: #ef4444;
  --lh-ease: cubic-bezier(0.22, 1, 0.36, 1);
}

[data-theme="light"] {
  --lh-open-text: #047857;
  --lh-open-bg: rgba(5, 150, 105, 0.1);
  --lh-open-border: rgba(5, 150, 105, 0.35);
  --lh-open-dot: #059669;
  --lh-closed-text: #b91c1c;
  --lh-closed-bg: rgba(220, 38, 38, 0.08);
  --lh-closed-border: rgba(220, 38, 38, 0.35);
  --lh-closed-dot: #dc2626;
}

.lh-section {
  position: relative;
  width: 100%;
  padding-block: clamp(3.5rem, 6vw, 6rem);
  padding-inline: 1.5rem;
  box-sizing: border-box;
  background-color: var(--bg);
  color: var(--text);
  overflow-x: clip;
}

.lh-container {
  width: 100%;
  max-width: 75rem;
  margin-inline: auto;
}

/* Section Header */
.lh-header {
  max-width: 44rem;
  margin-bottom: 2rem;
}

.lh-eyebrow {
  margin: 0 0 0.5rem;
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent);
}

.lh-title {
  margin: 0 0 0.625rem;
  font-size: clamp(1.75rem, 3.2vw, 2.5rem);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.02em;
  color: var(--text);
}

.lh-subtitle {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--text-muted);
}

/* Two-Column Layout Grid */
.lh-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: 1.75rem;
  align-items: stretch;
}

/* Glassmorphism Info Card */
.lh-card {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  padding: clamp(1.375rem, 3vw, 2rem);
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}

/* Live Open / Closed Status Pill */
.lh-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.625rem;
  align-self: flex-start;
  padding: 0.4375rem 0.9375rem;
  border-radius: 9999px;
  border: 1px solid var(--border);
  background-color: var(--surface);
  color: var(--text-muted);
  font-size: 0.875rem;
  font-weight: 700;
  line-height: 1.3;
}

.lh-status-pill.is-open {
  background-color: var(--lh-open-bg);
  border-color: var(--lh-open-border);
  color: var(--lh-open-text);
}

.lh-status-pill.is-closed {
  background-color: var(--lh-closed-bg);
  border-color: var(--lh-closed-border);
  color: var(--lh-closed-text);
}

.lh-status-dot {
  width: 0.5625rem;
  height: 0.5625rem;
  border-radius: 9999px;
  background-color: var(--text-subtle);
  flex-shrink: 0;
}

.lh-status-pill.is-open .lh-status-dot {
  background-color: var(--lh-open-dot);
  box-shadow: 0 0 10px var(--lh-open-dot);
}

.lh-status-pill.is-closed .lh-status-dot {
  background-color: var(--lh-closed-dot);
}

/* Contact Details & Copy Actions */
.lh-contact-list {
  display: flex;
  flex-direction: column;
  gap: 0.875rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.lh-contact-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.875rem;
  padding: 0.875rem 1rem;
  border-radius: 0.75rem;
  background-color: var(--surface);
  border: 1px solid var(--border);
}

.lh-contact-info {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  min-width: 0;
}

.lh-contact-icon {
  width: 1.125rem;
  height: 1.125rem;
  margin-top: 0.1875rem;
  color: var(--accent);
  flex-shrink: 0;
}

.lh-contact-label {
  display: block;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--text-subtle);
  margin-bottom: 0.125rem;
}

.lh-contact-value {
  display: block;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.45;
  color: var(--text);
  text-decoration: none;
  word-break: break-word;
}

a.lh-contact-value:hover {
  color: var(--accent);
  text-decoration: underline;
  text-underline-offset: 2px;
}

a.lh-contact-value:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
  border-radius: 0.25rem;
}

.lh-copy-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.375rem;
  min-height: 2.125rem;
  padding: 0.3125rem 0.75rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  background-color: var(--bg);
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.8125rem;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
}

.lh-copy-btn:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
  color: var(--text);
}

.lh-copy-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.lh-copy-btn.is-copied {
  border-color: var(--lh-open-border);
  background-color: var(--lh-open-bg);
  color: var(--lh-open-text);
}

/* Weekly Schedule Table */
.lh-hours-heading {
  margin: 0 0 0.75rem;
  font-size: 0.875rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-subtle);
}

.lh-hours-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.lh-hours-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.5625rem 0.75rem;
  border-radius: 0.5rem;
  font-size: 0.9375rem;
  color: var(--text-muted);
}

.lh-hours-row.is-today {
  background-color: color-mix(in srgb, var(--primary) 14%, var(--surface));
  border: 1px solid color-mix(in srgb, var(--primary) 42%, transparent);
  color: var(--text);
  font-weight: 700;
}

.lh-day-name {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.lh-today-tag {
  display: none;
  padding: 0.125rem 0.5rem;
  border-radius: 9999px;
  background-color: var(--primary);
  color: #ffffff;
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}

.lh-hours-row.is-today .lh-today-tag {
  display: inline-flex;
}

.lh-day-time {
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

/* Privacy-First Responsive Map Container */
.lh-map-card {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 24rem;
  border-radius: 1.25rem;
  background-color: var(--card-bg);
  border: 1px solid var(--glass-border);
  box-shadow: var(--shadow-lg);
  overflow: hidden;
}

.lh-map-facade {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 1rem;
  padding: 2rem 1.5rem;
  background:
    radial-gradient(circle at 50% 35%, color-mix(in srgb, var(--primary) 16%, transparent), transparent 65%),
    repeating-linear-gradient(
      0deg,
      transparent 0,
      transparent 2.5rem,
      color-mix(in srgb, var(--border) 45%, transparent) 2.5rem,
      color-mix(in srgb, var(--border) 45%, transparent) calc(2.5rem + 1px)
    ),
    repeating-linear-gradient(
      90deg,
      transparent 0,
      transparent 2.5rem,
      color-mix(in srgb, var(--border) 45%, transparent) 2.5rem,
      color-mix(in srgb, var(--border) 45%, transparent) calc(2.5rem + 1px)
    ),
    var(--surface);
}

.lh-map-pin {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 3.5rem;
  height: 3.5rem;
  border-radius: 9999px;
  background-color: color-mix(in srgb, var(--primary) 18%, var(--card-bg));
  border: 1px solid color-mix(in srgb, var(--primary) 50%, transparent);
  color: var(--primary);
  box-shadow: var(--shadow-md);
}

.lh-map-facade-title {
  margin: 0;
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--text);
}

.lh-map-facade-text {
  margin: 0;
  max-width: 30ch;
  font-size: 0.875rem;
  line-height: 1.55;
  color: var(--text-muted);
}

.lh-map-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.75rem;
  margin-top: 0.25rem;
}

.lh-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-height: 2.5rem;
  padding: 0.5rem 1.125rem;
  border-radius: 0.5rem;
  border: 1px solid var(--border);
  font-family: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 160ms ease, border-color 160ms ease, transform 140ms ease;
}

.lh-btn:focus-visible {
  outline: 2px solid var(--border-focus);
  outline-offset: 2px;
}

.lh-btn--primary {
  background-color: var(--primary);
  border-color: var(--primary);
  color: #ffffff;
  box-shadow: var(--shadow-sm);
}

.lh-btn--primary:hover {
  background-color: var(--primary-hover);
  border-color: var(--primary-hover);
  transform: translateY(-1px);
}

.lh-btn--secondary {
  background-color: var(--card-bg);
  color: var(--text);
}

.lh-btn--secondary:hover {
  background-color: var(--surface-hover);
  border-color: var(--border-focus);
}

.lh-map-frame {
  width: 100%;
  height: 100%;
  min-height: 24rem;
  border: 0;
  display: block;
}

.lh-sr-only {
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

/* Tablet Breakpoint (<= 768px) */
@media (max-width: 768px) {
  .lh-grid {
    grid-template-columns: 1fr;
  }

  .lh-map-card,
  .lh-map-frame {
    min-height: 20rem;
  }
}

/* Mobile Breakpoint (<= 480px) */
@media (max-width: 480px) {
  .lh-section {
    padding-inline: 1rem;
  }

  .lh-card {
    padding: 1.25rem;
  }

  .lh-contact-item {
    flex-direction: column;
    align-items: flex-start;
  }

  .lh-copy-btn {
    width: 100%;
  }

  .lh-map-actions {
    width: 100%;
    flex-direction: column;
  }

  .lh-btn {
    width: 100%;
  }
}

/* Reduced Motion Support */
@media (prefers-reduced-motion: reduce) {
  .lh-copy-btn,
  .lh-btn {
    transition: none;
  }

  .lh-btn--primary:hover {
    transform: none;
  }
}
```

## Live Status, Copy & Map Facade Controller (`frontend/assets/js/location-hours.js`)

```javascript
/**
 * Live Business Hours, Clipboard Copy & Privacy-First Map Facade Controller.
 * Evaluates opening status in the venue's configured IANA timezone,
 * highlights today's row, handles accessible clipboard copy with fallback,
 * and defers third-party map iframe loading until user interaction.
 */
(() => {
  'use strict';

  const DAY_SHORT = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const WEEKDAY_MAP = {
    Sun: 0,
    Mon: 1,
    Tue: 2,
    Wed: 3,
    Thu: 4,
    Fri: 5,
    Sat: 6
  };

  function parseTimeToMinutes(timeStr) {
    if (!timeStr) return null;
    const parts = timeStr.trim().split(':');
    if (parts.length !== 2) return null;
    const hours = Number.parseInt(parts[0], 10);
    const minutes = Number.parseInt(parts[1], 10);
    if (!Number.isInteger(hours) || !Number.isInteger(minutes)) return null;
    return hours * 60 + minutes;
  }

  function getVenueClock(timeZone) {
    const now = new Date();
    try {
      const formatter = new Intl.DateTimeFormat('en-GB', {
        timeZone,
        weekday: 'short',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23'
      });
      const parts = formatter.formatToParts(now);
      const weekdayPart = parts.find((p) => p.type === 'weekday')?.value || 'Mon';
      const hourPart = Number.parseInt(
        parts.find((p) => p.type === 'hour')?.value || '0',
        10
      );
      const minutePart = Number.parseInt(
        parts.find((p) => p.type === 'minute')?.value || '0',
        10
      );
      return {
        dayIndex: WEEKDAY_MAP[weekdayPart] ?? now.getDay(),
        minutesNow: (hourPart % 24) * 60 + minutePart
      };
    } catch {
      return {
        dayIndex: now.getDay(),
        minutesNow: now.getHours() * 60 + now.getMinutes()
      };
    }
  }

  async function copyText(value) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(value);
      return true;
    }

    const helper = document.createElement('textarea');
    helper.value = value;
    helper.setAttribute('readonly', '');
    helper.style.position = 'fixed';
    helper.style.left = '-9999px';
    document.body.appendChild(helper);
    helper.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(helper);
    return ok;
  }

  function initLocationInstance(root) {
    if (root.dataset.lhInitialized === 'true') return;
    root.dataset.lhInitialized = 'true';

    const timeZone = (root.dataset.lhTimezone || 'Europe/London').trim();
    const statusPill = root.querySelector('[data-lh-status-pill]');
    const statusText = root.querySelector('[data-lh-status-text]');
    const rows = Array.from(root.querySelectorAll('[data-lh-day]'));
    const copyBtns = Array.from(root.querySelectorAll('[data-lh-copy]'));
    const liveRegion = root.querySelector('[data-lh-live]');
    const mapCard = root.querySelector('[data-lh-map], .lh-map-card');

    // 1. Parse weekly schedule & compute live open/closed status
    const schedule = new Map();
    rows.forEach((row) => {
      const dayIdx = Number.parseInt(row.dataset.lhDay || '', 10);
      if (!Number.isInteger(dayIdx) || dayIdx < 0 || dayIdx > 6) return;
      const isClosed = row.dataset.lhClosed === 'true';
      const openStr = row.dataset.lhOpen || '';
      const closeStr = row.dataset.lhClose || '';
      schedule.set(dayIdx, {
        row,
        isClosed,
        openStr,
        closeStr,
        openMin: isClosed ? null : parseTimeToMinutes(openStr),
        closeMin: isClosed ? null : parseTimeToMinutes(closeStr)
      });
    });

    function evaluateOpenStatus() {
      const { dayIndex, minutesNow } = getVenueClock(timeZone);

      rows.forEach((row) => row.classList.remove('is-today'));
      const today = schedule.get(dayIndex);
      if (today) {
        today.row.classList.add('is-today');
      }

      let isOpenNow = false;
      let label = 'Hours unavailable';

      // Check if currently inside today's opening window
      if (today && !today.isClosed && today.openMin !== null && today.closeMin !== null) {
        const isOvernight = today.closeMin <= today.openMin;
        if (!isOvernight && minutesNow >= today.openMin && minutesNow < today.closeMin) {
          isOpenNow = true;
          label = `Open Now \u2022 Closes at ${today.closeStr}`;
        } else if (isOvernight && minutesNow >= today.openMin) {
          isOpenNow = true;
          label = `Open Now \u2022 Closes at ${today.closeStr}`;
        }
      }

      // Check if still open from yesterday's overnight shift
      if (!isOpenNow) {
        const yesterday = schedule.get((dayIndex + 6) % 7);
        if (
          yesterday &&
          !yesterday.isClosed &&
          yesterday.openMin !== null &&
          yesterday.closeMin !== null &&
          yesterday.closeMin <= yesterday.openMin &&
          minutesNow < yesterday.closeMin
        ) {
          isOpenNow = true;
          label = `Open Now \u2022 Closes at ${yesterday.closeStr}`;
        }
      }

      // If closed, locate the next opening time
      if (!isOpenNow) {
        if (today && !today.isClosed && today.openMin !== null && minutesNow < today.openMin) {
          label = `Closed \u2022 Opens today at ${today.openStr}`;
        } else {
          let nextFound = false;
          for (let offset = 1; offset <= 7; offset += 1) {
            const nextDayIdx = (dayIndex + offset) % 7;
            const entry = schedule.get(nextDayIdx);
            if (entry && !entry.isClosed && entry.openMin !== null) {
              const dayLabel = offset === 1 ? 'tomorrow' : DAY_SHORT[nextDayIdx];
              label = `Closed \u2022 Opens ${dayLabel} at ${entry.openStr}`;
              nextFound = true;
              break;
            }
          }
          if (!nextFound) {
            label = 'Temporarily Closed';
          }
        }
      }

      if (statusPill && statusText) {
        statusPill.classList.toggle('is-open', isOpenNow);
        statusPill.classList.toggle('is-closed', !isOpenNow);
        statusText.textContent = label;
      }
    }

    evaluateOpenStatus();
    window.setInterval(evaluateOpenStatus, 60000);

    // 2. Click-to-copy contact actions
    copyBtns.forEach((btn) => {
      const defaultLabel = btn.textContent.trim();
      let resetTimer = null;

      btn.addEventListener('click', async () => {
        const value = btn.dataset.lhCopy || '';
        const fieldName = btn.dataset.lhCopyLabel || 'Value';
        if (!value) return;

        try {
          const copied = await copyText(value);
          if (!copied) return;

          btn.classList.add('is-copied');
          btn.textContent = 'Copied!';
          if (liveRegion) {
            liveRegion.textContent = `${fieldName} copied to clipboard.`;
          }

          window.clearTimeout(resetTimer);
          resetTimer = window.setTimeout(() => {
            btn.classList.remove('is-copied');
            btn.textContent = defaultLabel;
          }, 1800);
        } catch {
          if (liveRegion) {
            liveRegion.textContent = `Unable to copy ${fieldName.toLowerCase()}.`;
          }
        }
      });
    });

    // 3. Privacy-first map facade loader (auto-falls back to Google Maps embed from displayed address)
    if (mapCard) {
      const explicitUrl = (mapCard.dataset.lhMapSrc || '').trim();
      const addrNode =
        mapCard.querySelector('.lh-map-address, .lh-map-facade-title') ||
        root.querySelector('[data-lh-copy-label="Address"]') ||
        root.querySelector('.lh-contact-value');
      const fallbackAddress = (
        mapCard.dataset.lhMapAddress ||
        (addrNode && (addrNode.dataset?.lhCopy || addrNode.textContent)) ||
        ''
      ).trim();
      const isValidEmbed =
        explicitUrl &&
        /^https?:\/\//i.test(explicitUrl) &&
        !explicitUrl.includes('{{') &&
        !explicitUrl.includes('example.com');
      const embedUrl = isValidEmbed
        ? explicitUrl
        : fallbackAddress
          ? `https://maps.google.com/maps?q=${encodeURIComponent(fallbackAddress)}&t=&z=15&ie=UTF8&iwloc=&output=embed`
          : '';

      // Also repair Open Directions link if href is '#' or placeholder
      const dirLink = mapCard.querySelector('a.lh-btn');
      if (dirLink && fallbackAddress) {
        const href = (dirLink.getAttribute('href') || '').trim();
        if (!href || href === '#' || href.includes('{{')) {
          dirLink.setAttribute(
            'href',
            `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(fallbackAddress)}`
          );
          dirLink.setAttribute('target', '_blank');
          dirLink.setAttribute('rel', 'noopener noreferrer');
        }
      }

      const useFacade = mapCard.dataset.lhMapFacade !== 'false';
      const loadBtn = mapCard.querySelector('[data-lh-load-map]');

      const mountIframe = () => {
        if (!embedUrl || mapCard.dataset.lhMapLoaded === 'true') return;
        mapCard.dataset.lhMapLoaded = 'true';

        const iframe = document.createElement('iframe');
        iframe.className = 'lh-map-frame';
        iframe.src = embedUrl;
        iframe.title = mapCard.dataset.lhMapTitle || `Interactive map for ${fallbackAddress || 'location'}`;
        iframe.loading = 'lazy';
        iframe.referrerPolicy = 'no-referrer-when-downgrade';
        iframe.allowFullscreen = true;

        mapCard.innerHTML = '';
        mapCard.appendChild(iframe);

        if (liveRegion) {
          liveRegion.textContent = 'Interactive map loaded.';
        }
      };

      if (!useFacade) {
        mountIframe();
      } else if (loadBtn) {
        loadBtn.addEventListener('click', mountIframe);
      }
    }
  }

  function initLocationHours() {
    document.querySelectorAll('[data-lh-root]').forEach(initLocationInstance);
  }

  window.initLocationHours = initLocationHours;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLocationHours);
  } else {
    initLocationHours();
  }
})();
```

## Location & Hours Markup Partial (`frontend/partials/location-hours.html`)

```html
<!--
  Configurable attributes:
  - data-lh-timezone: IANA timezone string (e.g., "Europe/London", "America/New_York")
  - data-lh-day: 0 (Sun) through 6 (Sat)
  - data-lh-open / data-lh-close: 24-hour "HH:MM" strings, or data-lh-closed="true"
  - data-lh-map-facade: "true" (privacy-first click-to-load) | "false" (immediate iframe)
-->
<section
  id="location"
  class="lh-section"
  aria-labelledby="lh-heading"
>
  <div class="lh-container">
    <header class="lh-header">
      <p class="lh-eyebrow">Visit Us</p>
      <h2 id="lh-heading" class="lh-title">Location &amp; Opening Hours</h2>
      <p class="lh-subtitle">
        Drop in during opening hours or reach our team directly using the contact details below.
      </p>
    </header>

    <div
      class="lh-grid"
      data-lh-root
      data-lh-timezone="Europe/London"
    >
      <!-- Left Column: Live Status, Contact & Weekly Schedule -->
      <div class="lh-card">
        <div class="lh-status-pill" data-lh-status-pill>
          <span class="lh-status-dot" aria-hidden="true"></span>
          <span data-lh-status-text>Checking live hours...</span>
        </div>

        <ul class="lh-contact-list" aria-label="Contact details">
          <li class="lh-contact-item">
            <div class="lh-contact-info">
              <svg class="lh-contact-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
                <circle cx="12" cy="10" r="3"></circle>
              </svg>
              <div>
                <span class="lh-contact-label">Address</span>
                <span class="lh-contact-value">42 Clerkenwell Road, London EC1M 5PS</span>
              </div>
            </div>
            <button
              type="button"
              class="lh-copy-btn"
              data-lh-copy="42 Clerkenwell Road, London EC1M 5PS"
              data-lh-copy-label="Address"
              aria-label="Copy street address"
            >
              Copy
            </button>
          </li>

          <li class="lh-contact-item">
            <div class="lh-contact-info">
              <svg class="lh-contact-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"></path>
              </svg>
              <div>
                <span class="lh-contact-label">Phone</span>
                <a href="tel:+442079460192" class="lh-contact-value">+44 20 7946 0192</a>
              </div>
            </div>
            <button
              type="button"
              class="lh-copy-btn"
              data-lh-copy="+44 20 7946 0192"
              data-lh-copy-label="Phone number"
              aria-label="Copy phone number"
            >
              Copy
            </button>
          </li>
        </ul>

        <div>
          <h3 class="lh-hours-heading">Weekly Hours (UK Time)</h3>
          <ul class="lh-hours-list" aria-label="Weekly opening hours">
            <li class="lh-hours-row" data-lh-day="1" data-lh-open="09:00" data-lh-close="18:00">
              <span class="lh-day-name">Monday <span class="lh-today-tag">Today</span></span>
              <span class="lh-day-time">09:00 &ndash; 18:00</span>
            </li>
            <li class="lh-hours-row" data-lh-day="2" data-lh-open="09:00" data-lh-close="18:00">
              <span class="lh-day-name">Tuesday <span class="lh-today-tag">Today</span></span>
              <span class="lh-day-time">09:00 &ndash; 18:00</span>
            </li>
            <li class="lh-hours-row" data-lh-day="3" data-lh-open="09:00" data-lh-close="18:00">
              <span class="lh-day-name">Wednesday <span class="lh-today-tag">Today</span></span>
              <span class="lh-day-time">09:00 &ndash; 18:00</span>
            </li>
            <li class="lh-hours-row" data-lh-day="4" data-lh-open="09:00" data-lh-close="20:00">
              <span class="lh-day-name">Thursday <span class="lh-today-tag">Today</span></span>
              <span class="lh-day-time">09:00 &ndash; 20:00</span>
            </li>
            <li class="lh-hours-row" data-lh-day="5" data-lh-open="09:00" data-lh-close="18:00">
              <span class="lh-day-name">Friday <span class="lh-today-tag">Today</span></span>
              <span class="lh-day-time">09:00 &ndash; 18:00</span>
            </li>
            <li class="lh-hours-row" data-lh-day="6" data-lh-open="10:00" data-lh-close="16:00">
              <span class="lh-day-name">Saturday <span class="lh-today-tag">Today</span></span>
              <span class="lh-day-time">10:00 &ndash; 16:00</span>
            </li>
            <li class="lh-hours-row" data-lh-day="0" data-lh-closed="true">
              <span class="lh-day-name">Sunday <span class="lh-today-tag">Today</span></span>
              <span class="lh-day-time">Closed</span>
            </li>
          </ul>
        </div>

        <span class="lh-sr-only" role="status" aria-live="polite" data-lh-live></span>
      </div>

      <!-- Right Column: Privacy-First Interactive Map Container -->
      <div
        class="lh-map-card"
        data-lh-map
        data-lh-map-facade="true"
        data-lh-map-title="Map showing 42 Clerkenwell Road, London"
        data-lh-map-src="https://www.openstreetmap.org/export/embed.html?bbox=-0.1065%2C51.5205%2C-0.0985%2C51.5245&layer=mapnik&marker=51.5225%2C-0.1025"
      >
        <div class="lh-map-facade">
          <span class="lh-map-pin" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"></path>
              <circle cx="12" cy="10" r="3"></circle>
            </svg>
          </span>
          <h3 class="lh-map-facade-title">42 Clerkenwell Road, London</h3>
          <p class="lh-map-facade-text">
            To protect your privacy, the interactive map only loads external map tiles when you click below.
          </p>
          <div class="lh-map-actions">
            <button type="button" class="lh-btn lh-btn--primary" data-lh-load-map>
              Load Interactive Map
            </button>
            <a
              href="https://www.openstreetmap.org/?mlat=51.5225&mlon=-0.1025#map=16/51.5225/-0.1025"
              class="lh-btn lh-btn--secondary"
              target="_blank"
              rel="noopener noreferrer"
            >
              Open Directions
            </a>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>
```

## Integration & Adaptation Checklist

- **`business_timezone` Slot:** Set `data-lh-timezone` on `[data-lh-root]` to any valid IANA timezone (e.g., `"Europe/London"`, `"America/New_York"`, `"Asia/Tokyo"`) so live status always reflects the venue's local clock.
- **`weekly_schedule` Slot:** Update `data-lh-open` and `data-lh-close` (24-hour `"HH:MM"` format) or set `data-lh-closed="true"` on each `<li data-lh-day="0..6">`; overnight closing times (e.g., `18:00` to `02:00`) are supported automatically.
- **`address_text` & `phone_number` Slots:** Update both the visible `.lh-contact-value` text and the matching `data-lh-copy` attribute on each `.lh-copy-btn` button.
- **`map_embed_url` & `enable_map_facade` Slots:** Replace `data-lh-map-src` with your OpenStreetMap or Google Maps embed URL and update the external "Open Directions" link; set `data-lh-map-facade="false"` only if you want the iframe to load immediately without a privacy click-gate.
- **Dynamic Injection Hook:** If the location partial is injected asynchronously into the DOM, call `window.initLocationHours()` immediately after insertion.
