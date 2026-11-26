"""Pre-seeded, production-grade builtin vault packs for zero-token injection.

Includes:
1. Master Universal Multi-Device Design System & WCAG 2.1 AA Component Suite.
2. Zero-Dependency Vanilla ES6 API & Toast Client.
3. Clean Architecture FastAPI Async SQLite Repository.
"""

from __future__ import annotations

from pathlib import Path

from factory.tools.vault_parser import parse_blueprint_markdown

MASTER_CSS_CONTENT = r'''/* ==================================================
   ROOT VARIABLES
   ================================================== */

:root {
    /* Backgrounds */
    --bg:              #0b0f19;
    --card-bg:         rgba(20, 26, 46, 0.72);
    --surface:         #1e293b;
    --surface-hover:   #263347;

    /* Borders */
    --glass-border:    rgba(255, 255, 255, 0.12);
    --border:          rgba(255, 255, 255, 0.12);
    --border-focus:    #a78bfa;

    /* Brand */
    --primary:         #8b5cf6;
    --primary-hover:   #a78bfa;
    --primary-glow:    rgba(139, 92, 246, 0.35);
    --primary-dark:    #7c3aed;
    --accent:          #06b6d4;
    --accent-hover:    #22d3ee;

    /* Text (WCAG 2.1 AA High-Contrast Ratios on #0b0f19 / #1e293b) */
    --text:            #f8fafc;
    --text-muted:      #cbd5e1;
    --text-subtle:     #94a3b8;

    /* Semantic */
    --danger:          #ef4444;
    --danger-soft:     rgba(239, 68, 68, 0.16);
    --error:           #ef4444;
    --success:         #10b981;
    --success-soft:    rgba(16, 185, 129, 0.16);
    --warning:         #f59e0b;
    --warning-soft:    rgba(245, 158, 11, 0.16);
    --info:            #38bdf8;
    --info-soft:       rgba(56, 189, 248, 0.16);

    /* Radii */
    --radius-xs:       4px;
    --radius-sm:       8px;
    --radius-md:       12px;
    --radius-lg:       16px;
    --radius-xl:       24px;
    --radius-pill:     999px;

    /* Shadows */
    --shadow-sm:       0 2px 8px rgba(0, 0, 0, 0.25);
    --shadow-md:       0 8px 32px rgba(0, 0, 0, 0.35);
    --shadow-lg:       0 20px 60px rgba(0, 0, 0, 0.50);
    --shadow-glow:     0 0 24px rgba(139, 92, 246, 0.25);

    /* Motion */
    --transition:      all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    --transition-fast: all 0.15s ease;

    /* Native System Font Stacks (Zero External CDN Requests) */
    --font-sans:       system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    --font-display:    system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    --font-mono:       ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
}

/* =========================================================================
   1. GLOBAL RESET, BASE & WCAG 2.1 AA FOCUS MANAGEMENT
   ========================================================================= */
*, *::before, *::after {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

html {
    scroll-behavior: smooth;
    -webkit-font-smoothing: antialiased;
}

body {
    background: radial-gradient(ellipse at top right, #1e1b4b 0%, var(--bg) 55%),
                radial-gradient(ellipse at bottom left, #0f172a 0%, var(--bg) 60%);
    background-attachment: fixed;
    color: var(--text);
    font-family: var(--font-sans);
    font-size: 1rem;
    line-height: 1.6;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
}

main {
    flex: 1;
}

/* WCAG 2.1 AA Skip Link */
.skip-link {
    position: fixed;
    top: -100px;
    left: 1rem;
    z-index: 9999;
    background: #7c3aed;
    color: #ffffff;
    font-weight: 700;
    padding: 0.75rem 1.25rem;
    border-radius: var(--radius-sm);
    box-shadow: var(--shadow-lg);
    text-decoration: none;
    transition: top 0.2s ease;
}

.skip-link:focus {
    top: 1rem;
    outline: 3px solid #ffffff;
    outline-offset: 2px;
}

/* WCAG 2.1 AA Keyboard Focus Ring */
a:focus-visible,
button:focus-visible,
input:focus-visible,
select:focus-visible,
textarea:focus-visible,
[tabindex]:focus-visible {
    outline: 3px solid var(--border-focus) !important;
    outline-offset: 2px !important;
}

a {
    color: var(--primary-hover);
    text-decoration: none;
    transition: var(--transition-fast);
}

a:hover {
    color: #c4b5fd;
    text-decoration: underline;
}

img, video, canvas {
    max-width: 100%;
    display: block;
}

ul, ol { list-style: none; }

/* ==================================================
   HIDDEN HELPERS & SPACING
   ================================================== */
.hidden { display: none !important; }
.text-center { text-align: center; }
.mb-1 { margin-bottom: 1rem; }
.mb-2 { margin-bottom: 2rem; }
.mt-2 { margin-top: 2rem; }

/* ==================================================
   TYPOGRAPHY
   ================================================== */
h1, h2, h3, h4, h5, h6 {
    font-family: var(--font-display);
    color: var(--text);
    line-height: 1.25;
    letter-spacing: -0.02em;
}

h1 { font-size: clamp(1.75rem, 4vw, 2.65rem); font-weight: 800; }
h2 { font-size: clamp(1.35rem, 3vw, 1.9rem);  font-weight: 700; }
h3 { font-size: clamp(1.08rem, 2vw, 1.35rem); font-weight: 600; }
h4 { font-size: 1.05rem; font-weight: 600; }

p     { color: var(--text); }
small { font-size: 0.82rem; color: var(--text-muted); }

/* ==================================================
   GRID SYSTEM
   ================================================== */
.grid { display: grid; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; }
.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2rem; }

/* ==================================================
   NAVBAR
   ================================================== */
.navbar {
    position: sticky;
    top: 0;
    z-index: 1000;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1.1rem 5%;
    background: rgba(11,15,25,.85);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--glass-border);
}

.brand {
    font-size: 1.6rem;
    font-weight: 700;
    background: linear-gradient(135deg, var(--accent), var(--primary));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.nav-links {
    display: flex;
    align-items: center;
    gap: 1.25rem;
}

.nav-links a {
    text-decoration: none;
    color: var(--text-muted);
    transition: var(--transition);
    font-size: .95rem;
    font-weight: 500;
}

.nav-links a:hover,
.nav-links a.active {
    color: var(--text);
    text-shadow: 0 0 12px rgba(6,182,212,.4);
}

.nav-toggle {
    display: none;
    background: none;
    border: none;
    color: white;
    font-size: 1.5rem;
    cursor: pointer;
}

/* ==================================================
   HERO SECTION
   ================================================== */
.hero {
    position: relative;
    text-align: center;
    padding: 6rem 1rem 4rem;
    background: linear-gradient(180deg, rgba(11,15,25,0.55), rgba(11,15,25,0.92));
}

.hero h1 {
    margin-bottom: 1.5rem;
    background: linear-gradient(135deg, #ffffff, #d1d5db);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero p {
    max-width: 700px;
    margin: 0 auto 2rem;
    font-size: 1.15rem;
}

.hero-buttons {
    display: flex;
    justify-content: center;
    gap: 1rem;
    flex-wrap: wrap;
}

/* ==================================================
   BUTTONS
   ================================================== */
.btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: .5rem;
    padding: .85rem 1.7rem;
    border: none;
    cursor: pointer;
    text-decoration: none;
    border-radius: 50px;
    font-size: .95rem;
    font-weight: 600;
    transition: var(--transition);
}

.btn-primary {
    background: linear-gradient(135deg, var(--primary), #7c3aed);
    color: white;
    box-shadow: 0 4px 20px rgba(139,92,246,.35);
}
.btn-primary:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(139,92,246,.5);
}

.btn-secondary {
    background: rgba(255,255,255,.05);
    color: var(--text);
    border: 1px solid var(--glass-border);
}
.btn-secondary:hover {
    background: rgba(255,255,255,.1);
    transform: translateY(-2px);
}

.btn-accent {
    background: linear-gradient(135deg, var(--accent), #0891b2);
    color: white;
    box-shadow: 0 4px 20px rgba(6,182,212,.35);
}
.btn-accent:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(6,182,212,.5);
}

.btn-warning {
    background: linear-gradient(135deg, var(--warning), #d97706);
    color: white;
    box-shadow: 0 4px 20px rgba(245,158,11,.35);
}
.btn-warning:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(245,158,11,.5);
}

.btn-success {
    background: linear-gradient(135deg, var(--success), #059669);
    color: white;
    box-shadow: 0 4px 20px rgba(16,185,129,.35);
}
.btn-success:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(16,185,129,.5);
}

.btn-danger {
    background: linear-gradient(135deg, var(--error), #dc2626);
    color: white;
    box-shadow: 0 4px 20px rgba(239,68,68,.35);
}
.btn-danger:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(239,68,68,.5);
}

/* ==================================================
   SECTION TITLES & COUNTERS
   ================================================== */
.section-title { text-align: center; margin-bottom: 3rem; }
.section-title h2 { margin-bottom: .75rem; }
.section-title p { max-width: 650px; margin: 0 auto; }

.counter {
    font-weight: 800;
    font-family: var(--font-sans);
    color: var(--accent);
    transition: all .3s ease;
}

/* ==================================================
   CARDS & STAT CARDS
   ================================================== */
.card {
    background: var(--card-bg);
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-lg);
    padding: 2rem;
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    box-shadow: var(--shadow-lg);
    transition: var(--transition);
}
.card:hover {
    transform: translateY(-4px);
    border-color: rgba(6,182,212,.35);
}
.card > * + * { margin-top: 1rem; }

.stat-card-yellow,
.stats-grid > .stat-card:nth-child(1) {
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.20), rgba(36, 26, 10, 0.85));
    border-color: rgba(245, 158, 11, 0.55);
}
.stat-card-yellow .stat-number,
.stats-grid > .stat-card:nth-child(1) .stat-number {
    color: #f59e0b;
    text-shadow: 0 0 16px rgba(245, 158, 11, 0.35);
}

.stat-card-green,
.stats-grid > .stat-card:nth-child(2) {
    background: linear-gradient(135deg, rgba(34, 197, 94, 0.22), rgba(10, 36, 18, 0.85));
    border-color: rgba(34, 197, 94, 0.55);
}
.stat-card-green .stat-number,
.stats-grid > .stat-card:nth-child(2) .stat-number {
    color: #22c55e;
    text-shadow: 0 0 16px rgba(34, 197, 94, 0.40);
}

.stat-card-blue,
.stats-grid > .stat-card:nth-child(3) {
    background: linear-gradient(135deg, rgba(14, 165, 233, 0.20), rgba(10, 24, 48, 0.85));
    border-color: rgba(14, 165, 233, 0.55);
}
.stat-card-blue .stat-number,
.stats-grid > .stat-card:nth-child(3) .stat-number {
    color: #0ea5e9;
    text-shadow: 0 0 16px rgba(14, 165, 233, 0.40);
}

.stat-card-purple,
.stats-grid > .stat-card:nth-child(4) {
    background: linear-gradient(135deg, rgba(139, 92, 246, 0.20), rgba(28, 14, 46, 0.85));
    border-color: rgba(139, 92, 246, 0.55);
}
.stat-card-purple .stat-number,
.stats-grid > .stat-card:nth-child(4) .stat-number {
    color: #a78bfa;
    text-shadow: 0 0 16px rgba(139, 92, 246, 0.35);
}

.activity-card {
    background: var(--card-bg);
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-lg);
    padding: 1.5rem;
    backdrop-filter: blur(8px);
    transition: var(--transition);
    display: flex;
    flex-direction: column;
}
.activity-card:hover {
    transform: translateY(-5px);
    border-color: rgba(6,182,212,.3);
}

.stats-grid { display: grid; margin-bottom: 2rem; }
.stat-card {
    background: var(--card-bg);
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-lg);
    padding: 1.75rem;
    text-align: center;
    backdrop-filter: blur(8px);
    transition: var(--transition);
}
.stat-card:hover { transform: translateY(-4px); }
.stat-number {
    font-size: 2.5rem;
    font-weight: 800;
    font-family: var(--font-sans);
    color: var(--accent);
    margin-bottom: .5rem;
}
.stat-label { color: var(--text-muted); font-size: .9rem; }

/* ==================================================
   LAYOUT CONTAINERS & HEADER
   ================================================== */
.container,
.page-wrapper,
.admin-wrapper-view {
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 1.5rem;
}
.section { padding: 2.5rem 0; }

.header {
    background: rgba(11, 15, 25, 0.90);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border-bottom: 1px solid var(--glass-border);
    padding: 0.95rem 0;
    position: sticky;
    top: 0;
    z-index: 100;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.3);
}

.header-inner {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
}

.brand-logo {
    font-size: 1.45rem;
    font-weight: 800;
    color: #ffffff;
    text-decoration: none;
    letter-spacing: -0.5px;
}
.brand-logo span { color: var(--primary); }

.header .nav {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    flex-wrap: wrap;
}

.header .nav a {
    color: var(--text-muted);
    text-decoration: none;
    padding: 0.45rem 0.95rem;
    border-radius: var(--radius-sm);
    font-size: 0.9rem;
    font-weight: 600;
    transition: var(--transition);
    position: relative;
}

.header .nav a:hover,
.header .nav a[aria-current="page"] {
    color: #ffffff;
    background: rgba(139, 92, 246, 0.14);
    text-decoration: none;
}

/* ==================================================
   BADGES & FILTERS
   ================================================== */
.badge {
    display: inline-block;
    padding: .35rem .75rem;
    border-radius: 20px;
    font-size: .8rem;
    font-weight: 600;
    text-transform: uppercase;
}
.badge-active,
.badge-completed {
    background: rgba(16, 185, 129, 0.2);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.4);
}
.badge-pending {
    background: rgba(245, 158, 11, 0.2);
    color: #fcd34d;
    border: 1px solid rgba(245, 158, 11, 0.4);
}
.badge-suspended {
    background: rgba(239, 68, 68, 0.2);
    color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.4);
}

.filter-chip {
    padding: .5rem 1rem;
    border-radius: 999px;
    border: 1px solid var(--glass-border);
    background: rgba(255,255,255,.04);
    color: var(--text);
    cursor: pointer;
    transition: all .3s ease;
}
.filter-chip:hover,
.filter-chip.active {
    background: var(--accent);
    color: #fff;
}

/* ==================================================
   FORMS & INPUTS
   ================================================== */
.form-group {
    margin-bottom: 1.25rem;
}
.form-group label {
    display: block;
    margin-bottom: .5rem;
    color: var(--text-muted);
    font-size: .9rem;
    font-weight: 600;
}
.form-control {
    width: 100%;
    border-radius: var(--radius-sm);
    border: 1px solid var(--glass-border);
    background: rgba(255,255,255,.05);
    color: white;
    padding: .85rem 1rem;
    font-size: .95rem;
    transition: var(--transition);
}
.form-control:focus {
    outline: none;
    border-color: var(--primary);
    box-shadow: 0 0 12px rgba(139,92,246,.25);
}
.form-control::placeholder { color: var(--text-muted); }
textarea.form-control { resize: vertical; min-height: 120px; }
select.form-control option { background: #0b0f19; color: white; }

/* ==================================================
   TABLES & RESPONSIVE DATA TABLE
   ================================================== */
.table-responsive { width: 100%; overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 1rem; text-align: left; border-bottom: 1px solid var(--glass-border); }
th { color: var(--text-muted); font-weight: 600; }
tbody tr:hover { background: rgba(255,255,255,.03); }

/* ==================================================
   ALERTS
   ================================================== */
.alert-success,
.alert-error,
.alert-info {
    padding: 1rem;
    border-radius: var(--radius-md);
    margin-bottom: 1rem;
    border: 1px solid transparent;
}
.alert-success { background: rgba(16,185,129,.15); border-color: var(--success); color: #a7f3d0; }
.alert-error { background: rgba(239,68,68,.15); border-color: var(--error); color: #fca5a5; }
.alert-info { background: rgba(6,182,212,.15); border-color: var(--accent); color: #a5f3fc; }

/* ==================================================
   PROGRESS BARS
   ================================================== */
.progress-bar {
    width: 100%;
    height: 14px;
    border-radius: 50px;
    overflow: hidden;
    background: rgba(255,255,255,.08);
}
.progress-fill {
    height: 100%;
    width: 0;
    border-radius: 50px;
    background: linear-gradient(90deg, var(--accent), var(--primary));
    transition: width .8s ease;
}

/* ==================================================
   MODAL WINDOWS & BACKDROP
   ================================================== */
.modal {
    position: fixed;
    inset: 0;
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 9999;
    opacity: 0;
    visibility: hidden;
    transition: opacity .3s ease, visibility .3s ease;
}
.modal.active { opacity: 1; visibility: visible; }
.modal-overlay {
    position: absolute;
    inset: 0;
    background: rgba(0,0,0,.75);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
}
.modal-content {
    position: relative;
    width: 90%;
    max-width: 720px;
    background: var(--card-bg);
    border: 1px solid var(--glass-border);
    border-radius: var(--radius-lg);
    padding: 2rem;
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    box-shadow: 0 20px 60px rgba(0,0,0,.45);
    transform: translateY(25px) scale(.95);
    transition: all .35s ease;
    max-height: 90vh;
    overflow-y: auto;
}
.modal.active .modal-content {
    transform: translateY(0) scale(1);
}
.modal-close {
    position: absolute;
    top: 15px;
    right: 20px;
    border: none;
    background: transparent;
    color: white;
    font-size: 2rem;
    line-height: 1;
    cursor: pointer;
    transition: .3s ease;
}
.modal-close:hover { color: var(--accent); transform: rotate(90deg); }

/* ==================================================
   FOOTER
   ================================================== */
.footer {
    margin-top: 5rem;
    padding: 2rem 5%;
    background: rgba(11,15,25,.75);
    border-top: 1px solid var(--glass-border);
    backdrop-filter: blur(10px);
}
.footer-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 2rem;
    flex-wrap: wrap;
}

/* ==================================================
   MULTI-DEVICE RESPONSIVE BREAKPOINTS (Zero Horizontal Scroll)
   ================================================== */
.grid {
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr));
    gap: 1.5rem;
}
.activity-grid {
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr));
    gap: 1.5rem;
}
.stats-grid {
    grid-template-columns: repeat(4, 1fr);
    gap: 1.25rem;
}

/* TABLETS & SMALL LAPTOPS (<= 1024px) */
@media (max-width: 1024px) {
    .container { padding: 1.75rem 4%; }
    .stats-grid { grid-template-columns: repeat(2, 1fr); gap: 1rem; }
    .grid-3, .grid-2 { grid-template-columns: 1fr; gap: 1.25rem; }

    /* Vertical Stacked Card Tables (Zero Horizontal Overflow) */
    .table-responsive { overflow-x: hidden !important; width: 100% !important; }
    table, .data-table, table tbody, .data-table tbody {
        display: block !important;
        width: 100% !important;
        min-width: 0 !important;
    }
    table thead, .data-table thead { display: none !important; }
    table tbody tr, .data-table tbody tr {
        display: flex !important;
        flex-direction: column !important;
        gap: 0.65rem !important;
        width: 100% !important;
        padding: 1.15rem !important;
        margin-bottom: 1rem !important;
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid var(--glass-border) !important;
        border-radius: var(--radius-md) !important;
    }
    table tbody td, .data-table tbody td {
        display: flex !important;
        flex-direction: column !important;
        align-items: flex-start !important;
        width: 100% !important;
        padding: 0 0 0.65rem 0 !important;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06) !important;
    }
    table tbody td:last-child, .data-table tbody td:last-child {
        border-bottom: none !important;
        padding-bottom: 0 !important;
    }
    table tbody td[data-label]::before,
    .data-table tbody td[data-label]::before {
        content: attr(data-label);
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        color: var(--accent);
    }
}

/* TABLETS & MOBILE PHONES (<= 768px) */
@media (max-width: 768px) {
    .container { padding: 1.25rem 1rem; }
    .nav-toggle { display: inline-flex; }
    .nav-links {
        display: none;
        width: 100%;
        flex-direction: column;
        align-items: stretch;
        gap: 0.35rem;
        margin-top: 0.85rem;
        border-top: 1px solid var(--glass-border);
    }
    .nav-links.mobile-menu-open { display: flex !important; }
    .hero { padding: 3.5rem 1rem 2.75rem; }
    .hero-buttons { flex-direction: column; width: 100%; max-width: 340px; margin: 0 auto; }
    .hero-buttons .btn { width: 100%; }
    .stats-grid { grid-template-columns: repeat(2, 1fr); gap: 0.85rem; }
    .card { padding: 1.25rem; }
    .footer-content { flex-direction: column; align-items: flex-start; gap: 1.5rem; }
}

/* SMALL MOBILE (<= 480px) */
@media (max-width: 480px) {
    .container { padding: 1rem 0.85rem; }
    .stats-grid { grid-template-columns: 1fr; gap: 0.75rem; }
    .stat-card { padding: 1.15rem 1rem; }
    .card { padding: 1rem; }
    .btn { width: 100%; }
}
'''

BUILTIN_VAULT_PACKS: list[dict] = [
    {
        "name": "Master Universal Multi-Device Design System & WCAG 2.1 AA Suite",
        "slug": "master-universal-design-system",
        "category": "frontend_ui",
        "language": "css",
        "tags": [
            "css", "design-tokens", "responsive", "multi-device", "darkmode",
            "wcag-aa", "glassmorphism", "cards", "navbar", "modal", "tables", "buttons"
        ],
        "description": "Comprehensive production-grade CSS design system. Guaranteed 100% responsiveness on mobile, tablet, and PC. Native font stacks (0 external CDNs), high-contrast WCAG 2.1 AA ratios, card-tables that eliminate horizontal scroll, glassmorphic navbar, animated stat cards, accessible modals, and form controls.",
        "interface_contract": (
            "Frontend already has 'frontend/css/styles.css' loaded with the Master Design System:\n"
            "- Grid & Layout: <div class='container'>, <div class='grid'>, <div class='grid-2'>, <div class='grid-3'>\n"
            "- Navbar: (Use 'ui-static-header-footer' .shf-header/.shf-footer when injected; otherwise <header class='navbar'><div class='brand'>Logo</div><button class='nav-toggle'>☰</button><nav class='nav-links'><a>...</a></nav></header>)\n"
            "- Buttons: <button class='btn btn-primary'>, <button class='btn btn-secondary'>, <button class='btn btn-accent'>, <button class='btn btn-danger'>\n"
            "- Cards: <div class='card'>...</div>, <div class='stat-card stat-card-yellow'><div class='stat-number'>...</div></div>\n"
            "- Forms: <div class='form-group'><label>...</label><input class='form-control' /></div>\n"
            "- Tables (Auto-stacked on mobile): <div class='table-responsive'><table><thead>...</thead><tbody><tr><td data-label='Title'>...</td></tr></tbody></table></div>\n"
            "- Modals: <div class='modal' id='myModal'><div class='modal-overlay'></div><div class='modal-content'><button class='modal-close'>&times;</button>...</div></div>\n"
            "- Badges: <span class='badge badge-completed'>, <span class='badge badge-pending'>\n"
            "DO NOT rewrite or reinvent CSS. Use these semantic classes and CSS variables in your HTML/JS."
        ),
        "files": {
            "frontend/css/styles.css": MASTER_CSS_CONTENT,
        },
        "metadata": {
            "tier": "universal",
            "stack": ["html5", "css3"],
            "dependencies": [],
            "tokens_used": ["--bg", "--card-bg", "--surface", "--primary", "--accent", "--text", "--text-muted", "--border"],
            "adaptable_slots": ["brand_primary_color", "brand_accent_color", "hero_heading", "nav_links"],
            "priority": 90,
        },
    },
    {
        "name": "Zero-Dependency Modular Vanilla ES6 API & Toast Suite",
        "slug": "vanilla-api-toast-suite",
        "category": "frontend_ui",
        "language": "javascript",
        "tags": ["javascript", "es6", "api", "toast", "fetch", "modular"],
        "description": "Standardized ES6 HTTP API client module with JSON handling, query params, error extraction, and non-blocking accessible toast notifications.",
        "interface_contract": (
            "Frontend already has 'frontend/js/api.js' and 'frontend/js/toast.js':\n"
            "// Import in app.js:\n"
            "import { api } from './api.js';\n"
            "import { toast } from './toast.js';\n"
            "// Usage:\n"
            "const data = await api.get('/api/items');\n"
            "const created = await api.post('/api/items', { title: 'New' });\n"
            "await api.delete('/api/items/1');\n"
            "toast.success('Saved successfully!');\n"
            "toast.error('Could not save item.');"
        ),
        "files": {
            "frontend/js/api.js": """/**
 * Standard HTTP API client for REST endpoints.
 */
class ApiClient {
  constructor(baseUrl = '') {
    this.baseUrl = baseUrl.replace(/\\/$/, '');
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;
    const headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      ...(options.headers || {}),
    };

    const config = {
      ...options,
      headers,
    };

    if (config.body && typeof config.body === 'object' && !(config.body instanceof FormData)) {
      config.body = JSON.stringify(config.body);
    }

    const res = await fetch(url, config);
    if (!res.ok) {
      let message = `Request failed: HTTP ${res.status}`;
      try {
        const errJson = await res.json();
        message = errJson.detail || errJson.message || message;
      } catch {
        // fallback to status text
      }
      throw new Error(message);
    }

    if (res.status === 204) return null;
    return await res.json();
  }

  get(endpoint, params) {
    let url = endpoint;
    if (params) {
      const q = new URLSearchParams(params).toString();
      if (q) url += (url.includes('?') ? '&' : '?') + q;
    }
    return this.request(url, { method: 'GET' });
  }

  post(endpoint, body) {
    return this.request(endpoint, { method: 'POST', body });
  }

  put(endpoint, body) {
    return this.request(endpoint, { method: 'PUT', body });
  }

  patch(endpoint, body) {
    return this.request(endpoint, { method: 'PATCH', body });
  }

  delete(endpoint) {
    return this.request(endpoint, { method: 'DELETE' });
  }
}

export const api = new ApiClient();
""",
            "frontend/js/toast.js": """/**
 * Non-blocking, accessible toast notifications.
 */
class ToastManager {
  constructor() {
    this.container = null;
    this._ensureContainer();
  }

  _ensureContainer() {
    if (typeof document === 'undefined') return;
    this.container = document.getElementById('toast-container');
    if (!this.container) {
      this.container = document.createElement('div');
      this.container.id = 'toast-container';
      this.container.style.cssText =
        'position: fixed; bottom: 20px; right: 20px; z-index: 9999; display: flex; flex-direction: column; gap: 8px; pointer-events: none;';
      document.body.appendChild(this.container);
    }
  }

  show(message, type = 'info', duration = 3500) {
    this._ensureContainer();
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.style.cssText =
      'padding: 10px 16px; border-radius: 6px; font-size: 13px; font-weight: 600; ' +
      'color: #ffffff; box-shadow: 0 4px 6px rgba(0,0,0,0.15); pointer-events: auto; ' +
      'animation: slideIn 200ms ease;';

    const colors = {
      success: '#10b981',
      error: '#ef4444',
      warning: '#f59e0b',
      info: '#38bdf8',
    };
    toast.style.backgroundColor = colors[type] || colors.info;
    toast.textContent = message;

    this.container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 300ms ease';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }

  success(msg, dur) { this.show(msg, 'success', dur); }
  error(msg, dur) { this.show(msg, 'error', dur); }
  warning(msg, dur) { this.show(msg, 'warning', dur); }
  info(msg, dur) { this.show(msg, 'info', dur); }
}

export const toast = new ToastManager();
""",
        },
        "metadata": {
            "tier": "frontend",
            "stack": ["javascript", "html5"],
            "dependencies": [],
            "tokens_used": [],
            "adaptable_slots": ["api_base_url", "toast_duration_ms", "error_message_handler"],
            "exclude_stacks": ["react"],
            "priority": 75,
        },
    },
    {
        "name": "FastAPI Async Clean Architecture Base Repository",
        "slug": "fastapi-async-base-repository",
        "category": "backend_util",
        "language": "python",
        "tags": ["python", "fastapi", "sqlalchemy", "sqlite", "async", "repository"],
        "description": "Production-grade async generic CRUD repository pattern for SQLAlchemy 2.0 and FastAPI with connection pooling and type hints.",
        "interface_contract": (
            "Backend already includes 'app/repositories/base.py':\n"
            "// In your entity repository:\n"
            "from app.repositories.base import BaseRepository\n"
            "from app.models.item import Item\n\n"
            "class ItemRepository(BaseRepository[Item]):\n"
            "    def __init__(self, session):\n"
            "        super().__init__(Item, session)"
        ),
        "files": {
            "app/repositories/base.py": """from __future__ import annotations

from pathlib import Path

from factory.tools.vault_parser import parse_blueprint_markdown

from typing import Generic, Sequence, Type, TypeVar
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    \"\"\"Reusable generic CRUD operations for SQLAlchemy 2.0 async models.\"\"\"

    def __init__(self, model_cls: Type[ModelT], session: AsyncSession) -> None:
        self.model_cls = model_cls
        self.session = session

    async def get_by_id(self, item_id: int | str) -> ModelT | None:
        return await self.session.get(self.model_cls, item_id)

    async def list_all(self, *, limit: int = 100, offset: int = 0) -> Sequence[ModelT]:
        stmt = select(self.model_cls).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, instance: ModelT) -> ModelT:
        self.session.add(instance)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def update(self, instance: ModelT) -> ModelT:
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> None:
        await self.session.delete(instance)
        await self.session.commit()
"""
        },
        "metadata": {
            "tier": "backend",
            "stack": ["python", "fastapi", "sqlalchemy"],
            "dependencies": ["sqlalchemy>=2.0"],
            "tokens_used": [],
            "adaptable_slots": ["entity_model_class", "custom_query_methods"],
            "exclude_stacks": ["php", "node", "java"],
            "priority": 80,
        },
    },
    {
        "name": "Glowing Hamburger Navigation Suite (PHP/HTML5/CSS3/Vanilla JS)",
        "slug": "glowing-hamburger-navbar",
        "category": "frontend_ui",
        "language": "php",
        "tags": [
            "hamburger",
            "menu",
            "navbar",
            "nav",
            "navigation",
            "drawer",
            "sidebar",
            "responsive",
            "mobile-first",
            "glassmorphism",
            "neon",
            "spotlight",
            "php",
        ],
        "description": (
            "Production-ready, accessible neon-accented glowing hamburger menu with 3-bar-to-X morphing, "
            "glassmorphism drawer, RBAC role filtering, cursor-tracking radial spotlight, and WCAG 2.1 AA keyboard focus trap. Zero external dependencies."
        ),
        "interface_contract": (
            "Pre-built responsive glowing hamburger navigation menu available in workspace:\n"
            "- Schema & RBAC: config/nav_config.php (customize get_nav_schema() with routes/roles)\n"
            "- Markup partial: partials/navbar.php (include in host page with $navBrand, $navUserRole, $navCurrentPath)\n"
            "- Visuals & motion: assets/css/glow-menu.css (3-bar-to-X morph, glassmorphism, neon --gm-accent, spotlight)\n"
            "- Interactive controller: assets/js/glow-menu.js (auto-binds [data-gm-root], ARIA sync, Esc, focus trap)\n"
            "Example usage in PHP:\n"
            "  <link rel=\"stylesheet\" href=\"/assets/css/glow-menu.css\">\n"
            "  <?php $navBrand = 'AppName'; include __DIR__ . '/../partials/navbar.php'; ?>\n"
            "  <script src=\"/assets/js/glow-menu.js\" defer></script>"
        ),
        "files": {
            "config/nav_config.php": r'''<?php
declare(strict_types=1);

/**
 * Master navigation schema.
 * Roles: use ['*'] for public items, or list specific roles (e.g., ['admin', 'editor']).
 */
function get_nav_schema(): array
{
    return [
        [
            'id'         => 'dashboard',
            'label'      => 'Dashboard',
            'href'       => '/dashboard',
            'roles'      => ['*'],
            'badge'      => null,
            'badge_type' => 'neutral',
            'external'   => false,
        ],
        [
            'id'         => 'projects',
            'label'      => 'Projects',
            'href'       => '/projects',
            'roles'      => ['user', 'editor', 'admin'],
            'badge'      => '12',
            'badge_type' => 'accent',
            'external'   => false,
        ],
        [
            'id'         => 'analytics',
            'label'      => 'Live Analytics',
            'href'       => '/analytics',
            'roles'      => ['editor', 'admin'],
            'badge'      => 'NEW',
            'badge_type' => 'pulse',
            'external'   => false,
        ],
        [
            'id'         => 'admin',
            'label'      => 'Admin Console',
            'href'       => '/admin',
            'roles'      => ['admin'],
            'badge'      => null,
            'badge_type' => 'neutral',
            'external'   => false,
        ],
        [
            'id'         => 'docs',
            'label'      => 'API Docs',
            'href'       => 'https://docs.example.com',
            'roles'      => ['*'],
            'badge'      => null,
            'badge_type' => 'neutral',
            'external'   => true,
        ],
    ];
}

/**
 * Filters navigation items by user role and marks the active route.
 */
function get_filtered_nav_items(string $userRole, string $currentPath): array
{
    $normalizedCurrent = rtrim(parse_url($currentPath, PHP_URL_PATH) ?: '/', '/') ?: '/';
    $filtered = [];

    foreach (get_nav_schema() as $item) {
        $allowedRoles = $item['roles'] ?? ['*'];
        if (!in_array('*', $allowedRoles, true) && !in_array($userRole, $allowedRoles, true)) {
            continue;
        }

        $itemPath = rtrim((string) ($item['href'] ?? ''), '/') ?: '/';
        $isActive = empty($item['external']) && ($normalizedCurrent === $itemPath);

        $item['active'] = $isActive;
        $filtered[] = $item;
    }

    return $filtered;
}
''',
            "partials/navbar.php": r'''<?php
declare(strict_types=1);

require_once __DIR__ . '/../config/nav_config.php';

/** XSS-safe output escaping helper */
if (!function_exists('nav_escape')) {
    function nav_escape(string $value): string {
        return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    }
}

// Host app can predefine these variables before including navbar.php
$navBrand       = $navBrand       ?? 'AppName';
$navUserRole    = $navUserRole    ?? ($_SESSION['user_role'] ?? 'guest');
$navCurrentPath = $navCurrentPath ?? ($_SERVER['REQUEST_URI'] ?? '/');
$navItems       = get_filtered_nav_items($navUserRole, $navCurrentPath);
?>

<header class="gm-header" data-gm-root>
  <div class="gm-bar">
    <a class="gm-brand" href="/"><?= nav_escape($navBrand) ?></a>

    <button
      type="button"
      class="gm-trigger"
      data-gm-trigger
      aria-label="Toggle navigation menu"
      aria-expanded="false"
      aria-controls="gm-drawer"
    >
      <span class="gm-bar-line gm-bar-top" aria-hidden="true"></span>
      <span class="gm-bar-line gm-bar-mid" aria-hidden="true"></span>
      <span class="gm-bar-line gm-bar-bot" aria-hidden="true"></span>
    </button>
  </div>

  <div class="gm-backdrop" data-gm-backdrop hidden></div>

  <nav
    id="gm-drawer"
    class="gm-drawer"
    data-gm-drawer
    aria-label="Primary Navigation"
    aria-hidden="true"
  >
    <div class="gm-drawer-head">
      <span class="gm-drawer-title">Navigation</span>
      <span class="gm-role-tag"><?= nav_escape(strtoupper($navUserRole)) ?></span>
    </div>

    <ul class="gm-list">
      <?php foreach ($navItems as $index => $item): ?>
        <?php
          $isActive   = !empty($item['active']);
          $isExternal = !empty($item['external']);
          $badge      = $item['badge'] ?? null;
          $badgeType  = $item['badge_type'] ?? 'neutral';
        ?>
        <li class="gm-item" style="--item-index: <?= (int) $index ?>;">
          <a
            href="<?= nav_escape((string) $item['href']) ?>"
            class="gm-link<?= $isActive ? ' is-active' : '' ?>"
            data-gm-spotlight
            <?= $isActive ? 'aria-current="page"' : '' ?>
            <?= $isExternal ? 'target="_blank" rel="noopener noreferrer"' : '' ?>
          >
            <span class="gm-link-label"><?= nav_escape((string) $item['label']) ?></span>
            <?php if ($badge !== null && $badge !== ''): ?>
              <span class="gm-badge gm-badge--<?= nav_escape((string) $badgeType) ?>">
                <?= nav_escape((string) $badge) ?>
              </span>
            <?php endif; ?>
          </a>
        </li>
      <?php endforeach; ?>
    </ul>
  </nav>
</header>
''',
            "public/assets/css/glow-menu.css": r''':root {
  --gm-accent: #00f0ff;
  --gm-accent-rgb: 0, 240, 255;
  --gm-accent-secondary: #8b5cf6;
  --gm-text: #f1f5f9;
  --gm-text-muted: #94a3b8;
  --gm-surface-bar: rgba(10, 15, 30, 0.88);
  --gm-surface-glass: rgba(10, 15, 30, 0.78);
  --gm-border: rgba(255, 255, 255, 0.12);
  --gm-blur: 18px;
  --gm-drawer-width: 320px;
  --gm-stagger-step: 55ms;
  --gm-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --gm-z-index: 1000;
}

/* Header Bar */
.gm-header {
  position: relative;
  z-index: var(--gm-z-index);
}
.gm-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.85rem 1.5rem;
  background: var(--gm-surface-bar);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--gm-border);
}
.gm-brand {
  color: var(--gm-text);
  font-weight: 700;
  font-size: 1.15rem;
  text-decoration: none;
  letter-spacing: 0.04em;
  text-shadow: 0 0 12px rgba(var(--gm-accent-rgb), 0.45);
}

/* Morphing 3-Bar-to-X Trigger Button */
.gm-trigger {
  position: relative;
  z-index: calc(var(--gm-z-index) + 20);
  width: 46px;
  height: 46px;
  padding: 0;
  border: 1px solid rgba(var(--gm-accent-rgb), 0.35);
  border-radius: 10px;
  background: rgba(var(--gm-accent-rgb), 0.06);
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: border-color 0.25s ease, box-shadow 0.25s ease, transform 0.2s ease;
}
.gm-trigger:hover,
.gm-trigger:focus-visible {
  outline: none;
  border-color: var(--gm-accent);
  box-shadow:
    0 0 14px rgba(var(--gm-accent-rgb), 0.55),
    inset 0 0 10px rgba(var(--gm-accent-rgb), 0.22);
}
.gm-bar-line {
  position: absolute;
  width: 22px;
  height: 2px;
  border-radius: 2px;
  background: var(--gm-text);
  transition:
    transform 0.32s var(--gm-ease),
    opacity 0.2s ease,
    background-color 0.25s ease,
    box-shadow 0.25s ease;
}
.gm-bar-top { transform: translateY(-7px); }
.gm-bar-mid { transform: translateY(0); }
.gm-bar-bot { transform: translateY(7px); }

/* Open State Morph to Glowing X */
.gm-trigger[aria-expanded="true"] .gm-bar-line {
  background: var(--gm-accent);
  box-shadow: 0 0 8px var(--gm-accent);
}
.gm-trigger[aria-expanded="true"] .gm-bar-top {
  transform: translateY(0) rotate(45deg);
}
.gm-trigger[aria-expanded="true"] .gm-bar-mid {
  opacity: 0;
  transform: scaleX(0);
}
.gm-trigger[aria-expanded="true"] .gm-bar-bot {
  transform: translateY(0) rotate(-45deg);
}

/* Backdrop Overlay */
.gm-backdrop {
  position: fixed;
  inset: 0;
  z-index: calc(var(--gm-z-index) + 5);
  background: rgba(2, 6, 23, 0.58);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  opacity: 0;
  transition: opacity 0.3s ease;
}
.gm-backdrop.is-visible {
  opacity: 1;
}

/* Glassmorphism Slide-Out Drawer */
.gm-drawer {
  position: fixed;
  top: 0;
  right: 0;
  z-index: calc(var(--gm-z-index) + 10);
  width: min(var(--gm-drawer-width), 88vw);
  height: 100dvh;
  padding: 5.5rem 1.25rem 2rem;
  background: var(--gm-surface-glass);
  backdrop-filter: blur(var(--gm-blur));
  -webkit-backdrop-filter: blur(var(--gm-blur));
  border-left: 1px solid rgba(var(--gm-accent-rgb), 0.35);
  box-shadow:
    -12px 0 36px rgba(0, 0, 0, 0.55),
    inset 1px 0 18px rgba(var(--gm-accent-rgb), 0.14);
  transform: translateX(105%);
  transition: transform 0.38s var(--gm-ease);
  overflow-y: auto;
}
.gm-drawer.is-open {
  transform: translateX(0);
}

.gm-drawer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 0.75rem;
  margin-bottom: 1rem;
  border-bottom: 1px solid var(--gm-border);
}
.gm-drawer-title {
  font-size: 0.78rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--gm-text-muted);
}
.gm-role-tag {
  font-size: 0.72rem;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid rgba(var(--gm-accent-rgb), 0.4);
  color: var(--gm-accent);
}

/* Staggered Item Entrance */
.gm-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.5rem;
}
.gm-item {
  opacity: 0;
  transform: translateX(22px);
  transition: opacity 0.32s var(--gm-ease), transform 0.36s var(--gm-ease);
  transition-delay: 0ms;
}
.gm-drawer.is-open .gm-item {
  opacity: 1;
  transform: translateX(0);
  transition-delay: calc(80ms + var(--item-index, 0) * var(--gm-stagger-step));
}

/* Cursor-Tracking Radial Spotlight Link */
.gm-link {
  --mouse-x: 50%;
  --mouse-y: 50%;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.8rem 1rem;
  border-radius: 10px;
  border: 1px solid transparent;
  color: var(--gm-text);
  text-decoration: none;
  overflow: hidden;
  transition: border-color 0.25s ease, color 0.25s ease, transform 0.2s ease;
}
.gm-link::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  opacity: 0;
  background: radial-gradient(
    140px circle at var(--mouse-x) var(--mouse-y),
    rgba(var(--gm-accent-rgb), 0.28),
    rgba(139, 92, 246, 0.12) 45%,
    transparent 75%
  );
  transition: opacity 0.25s ease;
  pointer-events: none;
}
.gm-link:hover,
.gm-link:focus-visible {
  outline: none;
  border-color: rgba(var(--gm-accent-rgb), 0.5);
  color: #ffffff;
  transform: translateX(4px);
}
.gm-link:hover::before,
.gm-link:focus-visible::before {
  opacity: 1;
}

/* Active Route Indicator & Badges */
.gm-link.is-active {
  background: rgba(var(--gm-accent-rgb), 0.12);
  border-color: rgba(var(--gm-accent-rgb), 0.65);
  box-shadow:
    inset 3px 0 0 var(--gm-accent),
    0 0 16px rgba(var(--gm-accent-rgb), 0.2);
}
.gm-badge {
  position: relative;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
}
.gm-badge--neutral {
  background: rgba(255, 255, 255, 0.1);
  color: var(--gm-text-muted);
  border: 1px solid var(--gm-border);
}
.gm-badge--accent {
  background: rgba(var(--gm-accent-rgb), 0.18);
  color: var(--gm-accent);
  border: 1px solid rgba(var(--gm-accent-rgb), 0.45);
}
.gm-badge--pulse {
  background: rgba(139, 92, 246, 0.25);
  color: #e9d5ff;
  border: 1px solid var(--gm-accent-secondary);
  box-shadow: 0 0 10px rgba(139, 92, 246, 0.55);
}

/* Reduced Motion Safeguard */
@media (prefers-reduced-motion: reduce) {
  .gm-bar-line,
  .gm-drawer,
  .gm-backdrop,
  .gm-item,
  .gm-link,
  .gm-link::before {
    transition: none !important;
  }
}
''',
            "public/assets/js/glow-menu.js": r'''(() => {
  'use strict';

  class GlowMenu {
    constructor(root) {
      this.root = root;
      this.trigger = root.querySelector('[data-gm-trigger]');
      this.drawer = root.querySelector('[data-gm-drawer]');
      this.backdrop = root.querySelector('[data-gm-backdrop]');
      this.spotlightLinks = root.querySelectorAll('[data-gm-spotlight]');
      this.isOpen = false;

      if (!this.trigger || !this.drawer || !this.backdrop) return;
      this.bindEvents();
    }

    bindEvents() {
      this.trigger.addEventListener('click', () => this.toggle());
      this.backdrop.addEventListener('click', () => this.close());

      document.addEventListener('keydown', (e) => {
        if (!this.isOpen) return;
        if (e.key === 'Escape') {
          e.preventDefault();
          this.close();
        } else if (e.key === 'Tab') {
          this.trapFocus(e);
        }
      });

      // Cursor-tracking radial spotlight glow
      this.spotlightLinks.forEach((link) => {
        link.addEventListener('pointermove', (e) => {
          const rect = link.getBoundingClientRect();
          const x = e.clientX - rect.left;
          const y = e.clientY - rect.top;
          link.style.setProperty('--mouse-x', `${x}px`);
          link.style.setProperty('--mouse-y', `${y}px`);
        });
      });
    }

    toggle() {
      this.isOpen ? this.close() : this.open();
    }

    open() {
      this.isOpen = true;
      this.trigger.setAttribute('aria-expanded', 'true');
      this.drawer.setAttribute('aria-hidden', 'false');
      this.drawer.classList.add('is-open');
      this.backdrop.hidden = false;
      requestAnimationFrame(() => this.backdrop.classList.add('is-visible'));
      document.body.style.overflow = 'hidden';

      const firstLink = this.drawer.querySelector('a, button');
      if (firstLink) firstLink.focus({ preventScroll: true });
    }

    close() {
      if (!this.isOpen) return;
      this.isOpen = false;
      this.trigger.setAttribute('aria-expanded', 'false');
      this.drawer.setAttribute('aria-hidden', 'true');
      this.drawer.classList.remove('is-open');
      this.backdrop.classList.remove('is-visible');
      document.body.style.overflow = '';

      window.setTimeout(() => {
        if (!this.isOpen) this.backdrop.hidden = true;
      }, 300);

      this.trigger.focus({ preventScroll: true });
    }

    trapFocus(event) {
      const focusables = [
        this.trigger,
        ...this.drawer.querySelectorAll('a[href], button:not([disabled])')
      ];
      const first = focusables[0];
      const last = focusables[focusables.length - 1];

      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-gm-root]').forEach((el) => new GlowMenu(el));
  });
})();
''',
            "assets/css/glow-menu.css": r''':root {
  --gm-accent: #00f0ff;
  --gm-accent-rgb: 0, 240, 255;
  --gm-accent-secondary: #8b5cf6;
  --gm-text: #f1f5f9;
  --gm-text-muted: #94a3b8;
  --gm-surface-bar: rgba(10, 15, 30, 0.88);
  --gm-surface-glass: rgba(10, 15, 30, 0.78);
  --gm-border: rgba(255, 255, 255, 0.12);
  --gm-blur: 18px;
  --gm-drawer-width: 320px;
  --gm-stagger-step: 55ms;
  --gm-ease: cubic-bezier(0.22, 1, 0.36, 1);
  --gm-z-index: 1000;
}

/* Header Bar */
.gm-header {
  position: relative;
  z-index: var(--gm-z-index);
}
.gm-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.85rem 1.5rem;
  background: var(--gm-surface-bar);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--gm-border);
}
.gm-brand {
  color: var(--gm-text);
  font-weight: 700;
  font-size: 1.15rem;
  text-decoration: none;
  letter-spacing: 0.04em;
  text-shadow: 0 0 12px rgba(var(--gm-accent-rgb), 0.45);
}

/* Morphing 3-Bar-to-X Trigger Button */
.gm-trigger {
  position: relative;
  z-index: calc(var(--gm-z-index) + 20);
  width: 46px;
  height: 46px;
  padding: 0;
  border: 1px solid rgba(var(--gm-accent-rgb), 0.35);
  border-radius: 10px;
  background: rgba(var(--gm-accent-rgb), 0.06);
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: border-color 0.25s ease, box-shadow 0.25s ease, transform 0.2s ease;
}
.gm-trigger:hover,
.gm-trigger:focus-visible {
  outline: none;
  border-color: var(--gm-accent);
  box-shadow:
    0 0 14px rgba(var(--gm-accent-rgb), 0.55),
    inset 0 0 10px rgba(var(--gm-accent-rgb), 0.22);
}
.gm-bar-line {
  position: absolute;
  width: 22px;
  height: 2px;
  border-radius: 2px;
  background: var(--gm-text);
  transition:
    transform 0.32s var(--gm-ease),
    opacity 0.2s ease,
    background-color 0.25s ease,
    box-shadow 0.25s ease;
}
.gm-bar-top { transform: translateY(-7px); }
.gm-bar-mid { transform: translateY(0); }
.gm-bar-bot { transform: translateY(7px); }

/* Open State Morph to Glowing X */
.gm-trigger[aria-expanded="true"] .gm-bar-line {
  background: var(--gm-accent);
  box-shadow: 0 0 8px var(--gm-accent);
}
.gm-trigger[aria-expanded="true"] .gm-bar-top {
  transform: translateY(0) rotate(45deg);
}
.gm-trigger[aria-expanded="true"] .gm-bar-mid {
  opacity: 0;
  transform: scaleX(0);
}
.gm-trigger[aria-expanded="true"] .gm-bar-bot {
  transform: translateY(0) rotate(-45deg);
}

/* Backdrop Overlay */
.gm-backdrop {
  position: fixed;
  inset: 0;
  z-index: calc(var(--gm-z-index) + 5);
  background: rgba(2, 6, 23, 0.58);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  opacity: 0;
  transition: opacity 0.3s ease;
}
.gm-backdrop.is-visible {
  opacity: 1;
}

/* Glassmorphism Slide-Out Drawer */
.gm-drawer {
  position: fixed;
  top: 0;
  right: 0;
  z-index: calc(var(--gm-z-index) + 10);
  width: min(var(--gm-drawer-width), 88vw);
  height: 100dvh;
  padding: 5.5rem 1.25rem 2rem;
  background: var(--gm-surface-glass);
  backdrop-filter: blur(var(--gm-blur));
  -webkit-backdrop-filter: blur(var(--gm-blur));
  border-left: 1px solid rgba(var(--gm-accent-rgb), 0.35);
  box-shadow:
    -12px 0 36px rgba(0, 0, 0, 0.55),
    inset 1px 0 18px rgba(var(--gm-accent-rgb), 0.14);
  transform: translateX(105%);
  transition: transform 0.38s var(--gm-ease);
  overflow-y: auto;
}
.gm-drawer.is-open {
  transform: translateX(0);
}

.gm-drawer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 0.75rem;
  margin-bottom: 1rem;
  border-bottom: 1px solid var(--gm-border);
}
.gm-drawer-title {
  font-size: 0.78rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--gm-text-muted);
}
.gm-role-tag {
  font-size: 0.72rem;
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid rgba(var(--gm-accent-rgb), 0.4);
  color: var(--gm-accent);
}

/* Staggered Item Entrance */
.gm-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 0.5rem;
}
.gm-item {
  opacity: 0;
  transform: translateX(22px);
  transition: opacity 0.32s var(--gm-ease), transform 0.36s var(--gm-ease);
  transition-delay: 0ms;
}
.gm-drawer.is-open .gm-item {
  opacity: 1;
  transform: translateX(0);
  transition-delay: calc(80ms + var(--item-index, 0) * var(--gm-stagger-step));
}

/* Cursor-Tracking Radial Spotlight Link */
.gm-link {
  --mouse-x: 50%;
  --mouse-y: 50%;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.8rem 1rem;
  border-radius: 10px;
  border: 1px solid transparent;
  color: var(--gm-text);
  text-decoration: none;
  overflow: hidden;
  transition: border-color 0.25s ease, color 0.25s ease, transform 0.2s ease;
}
.gm-link::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  opacity: 0;
  background: radial-gradient(
    140px circle at var(--mouse-x) var(--mouse-y),
    rgba(var(--gm-accent-rgb), 0.28),
    rgba(139, 92, 246, 0.12) 45%,
    transparent 75%
  );
  transition: opacity 0.25s ease;
  pointer-events: none;
}
.gm-link:hover,
.gm-link:focus-visible {
  outline: none;
  border-color: rgba(var(--gm-accent-rgb), 0.5);
  color: #ffffff;
  transform: translateX(4px);
}
.gm-link:hover::before,
.gm-link:focus-visible::before {
  opacity: 1;
}

/* Active Route Indicator & Badges */
.gm-link.is-active {
  background: rgba(var(--gm-accent-rgb), 0.12);
  border-color: rgba(var(--gm-accent-rgb), 0.65);
  box-shadow:
    inset 3px 0 0 var(--gm-accent),
    0 0 16px rgba(var(--gm-accent-rgb), 0.2);
}
.gm-badge {
  position: relative;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
}
.gm-badge--neutral {
  background: rgba(255, 255, 255, 0.1);
  color: var(--gm-text-muted);
  border: 1px solid var(--gm-border);
}
.gm-badge--accent {
  background: rgba(var(--gm-accent-rgb), 0.18);
  color: var(--gm-accent);
  border: 1px solid rgba(var(--gm-accent-rgb), 0.45);
}
.gm-badge--pulse {
  background: rgba(139, 92, 246, 0.25);
  color: #e9d5ff;
  border: 1px solid var(--gm-accent-secondary);
  box-shadow: 0 0 10px rgba(139, 92, 246, 0.55);
}

/* Reduced Motion Safeguard */
@media (prefers-reduced-motion: reduce) {
  .gm-bar-line,
  .gm-drawer,
  .gm-backdrop,
  .gm-item,
  .gm-link,
  .gm-link::before {
    transition: none !important;
  }
}
''',
            "assets/js/glow-menu.js": r'''(() => {
  'use strict';

  class GlowMenu {
    constructor(root) {
      this.root = root;
      this.trigger = root.querySelector('[data-gm-trigger]');
      this.drawer = root.querySelector('[data-gm-drawer]');
      this.backdrop = root.querySelector('[data-gm-backdrop]');
      this.spotlightLinks = root.querySelectorAll('[data-gm-spotlight]');
      this.isOpen = false;

      if (!this.trigger || !this.drawer || !this.backdrop) return;
      this.bindEvents();
    }

    bindEvents() {
      this.trigger.addEventListener('click', () => this.toggle());
      this.backdrop.addEventListener('click', () => this.close());

      document.addEventListener('keydown', (e) => {
        if (!this.isOpen) return;
        if (e.key === 'Escape') {
          e.preventDefault();
          this.close();
        } else if (e.key === 'Tab') {
          this.trapFocus(e);
        }
      });

      // Cursor-tracking radial spotlight glow
      this.spotlightLinks.forEach((link) => {
        link.addEventListener('pointermove', (e) => {
          const rect = link.getBoundingClientRect();
          const x = e.clientX - rect.left;
          const y = e.clientY - rect.top;
          link.style.setProperty('--mouse-x', `${x}px`);
          link.style.setProperty('--mouse-y', `${y}px`);
        });
      });
    }

    toggle() {
      this.isOpen ? this.close() : this.open();
    }

    open() {
      this.isOpen = true;
      this.trigger.setAttribute('aria-expanded', 'true');
      this.drawer.setAttribute('aria-hidden', 'false');
      this.drawer.classList.add('is-open');
      this.backdrop.hidden = false;
      requestAnimationFrame(() => this.backdrop.classList.add('is-visible'));
      document.body.style.overflow = 'hidden';

      const firstLink = this.drawer.querySelector('a, button');
      if (firstLink) firstLink.focus({ preventScroll: true });
    }

    close() {
      if (!this.isOpen) return;
      this.isOpen = false;
      this.trigger.setAttribute('aria-expanded', 'false');
      this.drawer.setAttribute('aria-hidden', 'true');
      this.drawer.classList.remove('is-open');
      this.backdrop.classList.remove('is-visible');
      document.body.style.overflow = '';

      window.setTimeout(() => {
        if (!this.isOpen) this.backdrop.hidden = true;
      }, 300);

      this.trigger.focus({ preventScroll: true });
    }

    trapFocus(event) {
      const focusables = [
        this.trigger,
        ...this.drawer.querySelectorAll('a[href], button:not([disabled])')
      ];
      const first = focusables[0];
      const last = focusables[focusables.length - 1];

      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-gm-root]').forEach((el) => new GlowMenu(el));
  });
})();
''',
        },
        "metadata": {
            "tier": "fullstack",
            "stack": ["php", "html5", "css3", "vanilla-js"],
            "dependencies": [],
            "tokens_used": ["--gm-accent", "--gm-accent-rgb", "--gm-accent-secondary", "--gm-surface-glass", "--gm-drawer-width"],
            "adaptable_slots": ["brand_name", "nav_routes_array", "rbac_roles", "accent_color_preset"],
            "exclude_stacks": ["python", "node", "react", "java"],
            "priority": 70,
        },
    },
    {
        "name": "Universal SVG Media & Icon Pack (Zero-Dependency)",
        "slug": "universal-svg-media-pack",
        "category": "frontend_ui",
        "language": "svg",
        "tags": [
            "svg",
            "icons",
            "media",
            "images",
            "hero",
            "placeholder",
            "visuals",
            "graphics",
            "web",
            "ui",
            "frontend",
        ],
        "description": (
            "Tier 1 zero-token curated vector media pack: 24-icon SVG sprite sheet, "
            "responsive glassmorphism hero mesh background, fallback card graphic, and lazy-load/fallback JS helper."
        ),
        "interface_contract": (
            "Tier 1 Pre-built Vector Media Pack available in workspace (0 external requests):\n"
            "- Icon Sprite (24 icons): frontend/assets/images/icons.svg\n"
            "  Usage: <svg class=\"icon\" width=\"20\" height=\"20\"><use href=\"assets/images/icons.svg#icon-search\"></use></svg>\n"
            "  IDs: icon-home, icon-search, icon-user, icon-settings, icon-bell, icon-check, icon-alert, icon-sun, icon-moon, "
            "icon-arrow-right, icon-menu, icon-close, icon-heart, icon-star, icon-cart, icon-mail, icon-lock, icon-image, "
            "icon-video, icon-upload, icon-download, icon-edit, icon-trash, icon-sparkles\n"
            "- Hero Background: frontend/assets/images/hero-mesh.svg\n"
            "- Image Fallback Card: frontend/assets/images/placeholder-card.svg\n"
            "- Media Helper: frontend/assets/js/media-helpers.js (exports attachImageFallbacks, createIcon)"
        ),
        "files": {
            "frontend/assets/images/icons.svg": r'''<svg xmlns="http://www.w3.org/2000/svg" style="display:none">
  <symbol id="icon-home" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9.5"/><path d="M9 21v-6h6v6"/>
  </symbol>
  <symbol id="icon-search" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>
  </symbol>
  <symbol id="icon-user" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-6 8-6s8 2 8 6"/>
  </symbol>
  <symbol id="icon-settings" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
  </symbol>
  <symbol id="icon-bell" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>
  </symbol>
  <symbol id="icon-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
    <polyline points="20 6 9 17 4 12"/>
  </symbol>
  <symbol id="icon-alert" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
  </symbol>
  <symbol id="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32l1.41-1.41"/>
  </symbol>
  <symbol id="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
  </symbol>
  <symbol id="icon-arrow-right" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/>
  </symbol>
  <symbol id="icon-menu" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>
  </symbol>
  <symbol id="icon-close" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>
  </symbol>
  <symbol id="icon-heart" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78L12 21.23l8.84-8.84a5.5 5.5 0 0 0 0-7.78z"/>
  </symbol>
  <symbol id="icon-star" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
  </symbol>
  <symbol id="icon-cart" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/>
  </symbol>
  <symbol id="icon-mail" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="2" y="4" width="20" height="16" rx="2"/><polyline points="22 6 12 13 2 6"/>
  </symbol>
  <symbol id="icon-lock" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>
  </symbol>
  <symbol id="icon-image" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>
  </symbol>
  <symbol id="icon-video" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2"/>
  </symbol>
  <symbol id="icon-upload" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
  </symbol>
  <symbol id="icon-download" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>
  </symbol>
  <symbol id="icon-edit" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
  </symbol>
  <symbol id="icon-trash" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>
  </symbol>
  <symbol id="icon-sparkles" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"/><path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z"/>
  </symbol>
</svg>
''',
            "frontend/assets/images/hero-mesh.svg": r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
  <defs>
    <radialGradient id="g1" cx="20%" cy="20%" r="60%">
      <stop offset="0%" stop-color="#8b5cf6" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#0b0f19" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g2" cx="82%" cy="28%" r="55%">
      <stop offset="0%" stop-color="#06b6d4" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#0b0f19" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g3" cx="55%" cy="85%" r="50%">
      <stop offset="0%" stop-color="#3b82f6" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#0b0f19" stop-opacity="0"/>
    </radialGradient>
    <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse">
      <path d="M 48 0 L 0 0 0 48" fill="none" stroke="rgba(255,255,255,0.04)" stroke-width="1"/>
    </pattern>
  </defs>
  <rect width="1600" height="900" fill="#0b0f19"/>
  <rect width="1600" height="900" fill="url(#grid)"/>
  <rect width="1600" height="900" fill="url(#g1)"/>
  <rect width="1600" height="900" fill="url(#g2)"/>
  <rect width="1600" height="900" fill="url(#g3)"/>
</svg>
''',
            "frontend/assets/images/placeholder-card.svg": r'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" preserveAspectRatio="xMidYMid slice">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#1e293b"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#8b5cf6"/>
      <stop offset="100%" stop-color="#06b6d4"/>
    </linearGradient>
  </defs>
  <rect width="800" height="500" fill="url(#bg)"/>
  <circle cx="400" cy="220" r="56" fill="none" stroke="url(#accent)" stroke-width="4" opacity="0.75"/>
  <path d="M372 238l18-22 14 16 14-20 18 26H372z" fill="url(#accent)" opacity="0.8"/>
  <circle cx="386" cy="202" r="6" fill="#38bdf8"/>
  <rect x="310" y="302" width="180" height="10" rx="5" fill="#334155"/>
  <rect x="345" y="324" width="110" height="8" rx="4" fill="#1e293b"/>
</svg>
''',
            "frontend/assets/js/media-helpers.js": r'''/**
 * Tier 1 Media Helpers: graceful fallback for external images and inline SVG icon renderer.
 */
const DEFAULT_FALLBACK_SRC = 'assets/images/placeholder-card.svg';

export function attachImageFallbacks(root = document, fallbackSrc = DEFAULT_FALLBACK_SRC) {
  root.querySelectorAll('img').forEach((img) => {
    if (img.dataset.fallbackBound) return;
    img.dataset.fallbackBound = '1';
    if (!img.getAttribute('loading')) img.setAttribute('loading', 'lazy');
    if (!img.getAttribute('decoding')) img.setAttribute('decoding', 'async');
    img.addEventListener('error', () => {
      if (img.dataset.fallbackApplied) return;
      img.dataset.fallbackApplied = '1';
      img.src = fallbackSrc;
    });
  });
}

export function createIcon(name, { size = 20, className = 'icon', spritePath = 'assets/images/icons.svg' } = {}) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('width', String(size));
  svg.setAttribute('height', String(size));
  svg.setAttribute('aria-hidden', 'true');
  if (className) svg.setAttribute('class', className);
  const use = document.createElementNS(ns, 'use');
  use.setAttribute('href', `${spritePath}#icon-${name}`);
  svg.appendChild(use);
  return svg;
}

if (typeof document !== 'undefined') {
  document.addEventListener('DOMContentLoaded', () => attachImageFallbacks());
}
''',
        },
        "metadata": {
            "tier": "static",
            "stack": ["svg", "html5", "vanilla-js"],
            "dependencies": [],
            "tokens_used": [],
            "adaptable_slots": ["icon_symbol_ids", "fallback_image_path"],
            "priority": 85,
        },
    },
]


def _load_markdown_blueprint_packs() -> list[dict]:
    """Auto-discover and parse all *.md blueprints under src/factory/tools/blueprints/."""
    bp_dir = Path(__file__).resolve().parent / "blueprints"
    if not bp_dir.is_dir():
        return []
    packs: list[dict] = []
    for md_path in sorted(bp_dir.glob("*.md")):
        parsed = parse_blueprint_markdown(md_path.read_text(encoding="utf-8"))
        packs.append(
            {
                "name": parsed.name,
                "slug": parsed.slug,
                "category": parsed.category,
                "language": parsed.language,
                "tags": parsed.tags,
                "description": parsed.description,
                "interface_contract": parsed.interface_contract,
                "files": parsed.files,
                "metadata": parsed.metadata.model_dump(),
            }
        )
    return packs


BUILTIN_VAULT_PACKS.extend(_load_markdown_blueprint_packs())
