"""Frontend Engineer agent: writes the presentation tier under ``frontend/``.

Runs after ``BackendAgent``. Handles static and animated sites, SPA/SSR apps
(Next.js / React / TypeScript), API-connected UIs, and Android projects (where the UI
lives in the Compose module, so only a short note is produced).
"""

from __future__ import annotations

import re

from pydantic import BaseModel

from factory.agents.backend import (
    MAX_FILES,
    RESERVED_PREFIX,
    GeneratedFile,
    artifact_type_for,
    normalize_output_path,
)
from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.blueprint import select_blueprint
from factory.agents.prompts import bullets, prior, request_header
from factory.agents.specialists import (
    format_specialist_prompt,
    select_specialists_for_context,
)
from factory.llm.base import LLMMessage, LLMUsage
from factory.schemas.common import AgentRole, ArtifactType
from factory.tools.vault import is_static_website_prompt

FRONTEND_PREFIX = "frontend/"

_BLUEPRINT_MAX_CHARS = 6000
_MOBILE_APP_RE = re.compile(
    r"\b(android|jetpack compose|react[\s-]?native|expo|flutter|swiftui)\b",
    re.IGNORECASE,
)
_WEB_UI_RE = re.compile(r"\b(next\.?js|vite|vue|svelte|html5?)\b", re.IGNORECASE)
_ARCH_PAGE_RE = re.compile(r"^\|\s*`?([a-zA-Z0-9_-]+\.html)`?\s*\|", re.MULTILINE)
_HTML_PAGE_MENTION_RE = re.compile(r"\b([a-zA-Z0-9_-]+\.html)\b", re.IGNORECASE)
_HEADER_BLOCK_RE = re.compile(r"<header\b[^>]*>.*?</header>", re.DOTALL | re.IGNORECASE)
_DRAWER_BLOCK_RE = re.compile(r"<aside\b[^>]*shf-drawer[^>]*>.*?</aside>", re.DOTALL | re.IGNORECASE)
_FOOTER_BLOCK_RE = re.compile(r"<footer\b[^>]*>.*?</footer>", re.DOTALL | re.IGNORECASE)


class FrontendOutput(BaseModel):
    summary: str
    files: list[GeneratedFile]
    run_instructions: str


_ROLE = (
    "You are a Principal Frontend Engineer building the presentation tier of the project. "
    "Implement a clean, responsive, accessible UI, wired exactly to the backend API when "
    "one exists."
)

_FILE_RULES = (
    "FILE RULES:\n"
    "- Place EVERY file under 'frontend/' (e.g. frontend/index.html, frontend/styles.css, "
    "frontend/app.js, or frontend/package.json plus Next.js/React files).\n"
    "- Return every file in full: no placeholders, no 'TODO', no omitted sections.\n"
    "- Paths use forward slashes; never absolute, never contain '..', never under 'docs/' "
    "or '.git/'. Never output a real '.env'; use 'frontend/.env.example' if needed.\n"
    f"- At most {MAX_FILES} files; keep each file clean and focused.\n"
    "- 'summary' is one or two sentences describing the frontend implementation.\n"
    "- run_instructions lists the exact commands to open, build and test the UI."
)

_STATIC_RULES = (
    "STATIC / MARKETING / PORTFOLIO SITES:\n"
    "- FILE:// & STATIC HOST COMPATIBILITY (CRITICAL): NEVER use '<script type=\"module\">' or "
    "ES 'export'/'import' syntax in browser JS files for static HTML5/CSS3/Vanilla JS websites! "
    "Browsers block 'type=\"module\"' when users open index.html directly via file://. Always use "
    "classic '<script src=\"assets/js/...\" defer></script>' wrapped in an IIFE (() => { ... })(); "
    "so every button, theme switcher, hamburger menu, filter, accordion, and cookie banner works "
    "100% identically both via file:// double-click AND on any web server.\n"
    "- STANDARD MULTI-PAGE ARCHITECTURE & NAVIGATION (CRITICAL):\n"
    "  * Separate each major page into its own standalone HTML file under 'frontend/': "
    "'frontend/index.html' (Home), 'frontend/about.html' (About & Team), 'frontend/contact.html' "
    "(Contact & Inquiries), 'frontend/legal.html' (Privacy, Terms & Disclaimer), and "
    "'frontend/404.html' (Custom 404), plus any requested extra pages.\n"
    "  * Use the IDENTICAL standard Vault Header ('ui-static-header-footer': <header class=\"shf-header\" "
    "data-shf-header><div class=\"shf-container shf-header-inner\">...<ul class=\"shf-nav-list\">... "
    "with 'Home' linking to 'index.html', [data-theme-switcher-slot], <button class=\"shf-burger\" "
    "data-shf-trigger>, and <aside id=\"shf-mobile-drawer\" class=\"shf-drawer\" data-shf-drawer>) "
    "AND the IDENTICAL clean, non-redundant Vault Footer (<footer class=\"shf-footer\">) on EVERY page.\n"
    "  * Every secondary page (about.html, contact.html, legal.html, 404.html, etc.) MUST include "
    "a visible '← Back to Home' link/breadcrumb (<a href=\"index.html\">← Back to Home</a>) near the "
    "top of <main> so users always have a clear way back to index.html.\n"
    "  * RELATIVE LINKS ONLY (CRITICAL): NEVER use leading-slash root-relative paths like "
    "href=\"/\", href=\"/about.html\", href=\"/contact.html\", or src=\"/assets/...\"! Always use "
    "relative paths (href=\"index.html\", href=\"about.html\", href=\"contact.html\", "
    "href=\"legal.html\", src=\"assets/...\") so navigation and assets work identically both via "
    "file:// double-click AND inside Live Preview (/runs/<id>/preview/).\n"
    "- FOLLOW ARCHITECTURE PAGE-TO-VAULT MAP: Follow the 'Page-to-Vault Composition Map' in "
    "architecture.md verbatim. Never nest a 2-column grid inside '.cf-container' (which has "
    "max-width: 44rem); use 'page-contact-hub' (.pch-grid) when placing contact info beside a form.\n"
    "- VAULT-FIRST COMPOSITION: When Pre-Built Vault Assets are listed in 'Pre-Built Vault Assets "
    "& Adaptable Slots', do NOT rewrite, duplicate, or re-emit any already-injected CSS "
    "('frontend/assets/css/*.css'), JS ('frontend/assets/js/*.js'), or SVG "
    "('frontend/assets/images/*.svg') files! They are already on disk.\n"
    "- EXACT VAULT HTML STRUCTURE (ZERO GUESSING): Copy the EXACT DOM skeleton, prefixed CSS classes, "
    "and 'data-*' attributes shown under 'Required HTML Structure' in 'Pre-Built Vault Assets & "
    "Adaptable Slots' verbatim — specifically:\n"
    "  * Header/Footer: .shf-header > .shf-container.shf-header-inner (NEVER .shf-inner!), ul.shf-nav-list, data-shf-trigger, data-shf-drawer\n"
    "  * Theme Switcher Placement (CRITICAL): Place '<div class=\"ts-switcher\" data-theme-switcher>...</div>' DIRECTLY INSIDE '<div class=\"shf-theme-slot\" data-theme-switcher-slot>' inside <header> — NEVER render it as a standalone full-width bar below <header>!\n"
    "  * Real Icons Only (CRITICAL): NEVER emit empty '<svg></svg>' or '<svg/>' tags, and avoid "
    "external '<use href=\"assets/images/icons.svg#...\">' sprites (browsers block external SVG "
    "<use> over file://). Always use compact INLINE '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" "
    "fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" aria-hidden=\"true\"><path d=\"...\"/></svg>' "
    "copied from the Vault partials so every Bento card icon, theme toggle icon, and Print icon is crisp and visible everywhere.\n"
    "  * Legal Docs: main.pld-main[data-pld-root] > section.pld-hero > .pld-container AND "
    "section.pld-content-section > .pld-container > .pld-layout > article.pld-doc-panel[data-pld-panel] "
    "(NEVER invent '.pld-docs-container' and always wrap Back to Home inside '.pld-container'!).\n"
    "  * Bento Grid: .bh-bento-grid > article.bh-card with data-bh-span=\"2x2\" or \"2x1\" (NEVER col-2/col-1!)\n"
    "  * Filterable Grid: section.fg-section[data-fg-root] > .fg-pills > button.fg-pill[data-fg-filter] + .fg-grid > article.fg-card[data-fg-card][data-fg-category][data-fg-tags] (ALWAYS use assets/js/filterable-grid.js instead of custom filter JS!)\n"
    "  * Menu/Services: .sm-menu[data-sm-root] > .sm-controls + ul.sm-list > li.sm-item[data-sm-item][data-sm-tags]\n"
    "  * Cookie Banner: .cc-root[data-cc-root] with data-cc-accept-all & data-cc-reject-all (NEVER data-cc-accept!)\n"
    "  * Location/Hours: .lh-grid[data-lh-root][data-lh-timezone] with li.lh-hours-row[data-lh-day][data-lh-open][data-lh-close]\n"
    "  * About/Team: main.pat-main[data-pat-root] with [data-pat-filter] & [data-pat-member][data-pat-dept]\n"
    "  * Contact Hub (CENTERED STACKED CARDS): Use '.pch-grid.pch-stack' (centered 54rem equal-width "
    "vertical stack — NEVER an unbalanced 2-column split with blank void!). Card 1 ('.pch-info-card'): "
    "2x2 grid of '.pch-channel-card' tiles (Email, Phone, Address, Hours + Copy). Card 2 "
    "('.pch-form-panel[data-contact-form-slot]'): single domain-tailored validated form (do NOT "
    "double-wrap '.cf-card' margins). Card 3 ('.pch-map-card'): Location, hours & directions (do NOT "
    "duplicate Email/Phone copy cards a second time below!).\n"
    "  NEVER mix legacy styles.css '.navbar'/'.brand' classes with Vault '.shf-*' classes.\n"
    "- STRICT MODERN WEB DESIGN LAWS (CANNOT BE BROKEN):\n"
    "  1. UNIFIED 1200px VERTICAL ALIGNMENT: Every major section (Header, Hero, Bento, Menu, "
    "Gallery, Location & Hours, FAQ, Team, Contact, Legal, Footer) MUST align to the exact same "
    "1200px centered container so left/right edges form a crisp vertical column down the entire page.\n"
    "  2. CARD-FIRST MODULARITY: Every repeatable item (team member in .pat-member-card, menu item "
    "in .sm-item, destination in .fg-card, feature in .bh-card, hours in .lh-card, map in .lh-map-card, "
    "contact channel in .pch-channel-card, legal doc in .pld-doc-panel) MUST live inside a bordered, "
    "padded, scalable card — NEVER render bare floating text or unboxed team profiles on the page background.\n"
    "  3. EQUAL-HEIGHT STRETCHED GRIDS: Every multi-column row (Bento, Team, Location+Map, "
    "Contact+Form, Features) MUST use 'align-items: stretch' with sibling cards set to 'height: 100%; "
    "display: flex; flex-direction: column; min-width: 0;' so sibling cards match height cleanly and "
    "text/prices never overflow outside card borders.\n"
    "  4. IDENTIFIABLE PER-PAGE PHOTOS & ZERO BROKEN IMAGES: Every content <img> (hero, gallery "
    "slides, team portraits, venue photos) MUST include a unique semantic 'data-photo-id' (e.g. "
    "data-photo-id=\"index-gallery-01\", data-photo-id=\"about-team-01\", data-photo-id=\"contact-venue-01\"), "
    "descriptive alt text, 'loading=\"lazy\"' (or eager for hero), explicit aspect-ratio + object-fit: cover, "
    "AND 'onerror=\"this.onerror=null;this.src=\\'assets/images/placeholder-card.svg\\';\"'. The QA "
    "localizer will automatically download and organize every photo into "
    "'frontend/assets/photos/<page>_photos/<photo-id>.*' with a PHOTO_GUIDE.md index.\n"
    "  5. CRISP SOCIAL ICONS: For Instagram in .shf-socials, ALWAYS use stroke SVG "
    "(fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" with <rect>, <path>, <line>) — NEVER "
    "fill=\"currentColor\" on <rect> (which renders a solid filled square).\n"
    "  6. DARK/LIGHT MODE SAFETY (CRITICAL): In 'site-overrides.css', NEVER hardcode light-only hex "
    "backgrounds (like '#f6ede6' or '#ffffff') onto '.shf-header', '.shf-footer', or cards! Always use "
    "the Theme Preset CSS variables (var(--bg), var(--surface), var(--card-bg), var(--text), "
    "var(--text-muted), var(--primary), var(--accent)), and if writing dark-mode overrides, ALWAYS "
    "target '[data-theme=\"dark\"]' (NEVER '@media (prefers-color-scheme: dark)' alone).\n"
    "  7. CONSISTENT SECTION RHYTHM: Every section starts with a clean eyebrow + heading + 1-sentence "
    "subtitle inside the aligned 1200px container, with uniform spacing and clear visual hierarchy.\n"
    "  8. PROJECT STUDIO COMPLIANCE (WHEN '# Project Studio Specification' IS PRESENT): Strictly "
    "obey '## Page Plan' (emit ONLY the listed HTML files and their listed sections), 'Header/Footer' "
    "options (nav_style, CTA target, footer layout, exact address/phone/email/hours), and 'Pack Params': "
    "(a) when `allergens_tab=false`, do NOT render an Allergen Notice tab or panel on legal.html; "
    "(b) when `form=ui-validated-contact-form`, render ONLY that single validated form inside "
    "contact.html's `.pch-grid` (never a second fallback form); when `form=fallback`, use only the "
    "contact-hub fallback form.\n"
    "  9. HOMEPAGE (index.html) & FOOTER DISCIPLINE (CRITICAL): On 'index.html', build a rich, "
    "balanced 5-section vertical flow: (a) Hero + Bento, (b) Stats/KPI strip (if enabled), (c) a "
    "dedicated 4-card 'Why Choose Us / Domain Highlights' grid ('.bh-bento-grid' or 4 equal cards "
    "with crisp inline SVG icons and concrete business facts), (d) the primary interactive showcase "
    "(filterable timetable/menu/catalog with an EVEN balanced count — 4 or 6 cards, NEVER 5 cards "
    "leaving an orphan blank slot in a 3-column grid!), and (e) Location & Hours or Closing CTA. "
    "In '.shf-footer', keep it clean and non-redundant: Brand + Socials on the left, Direct Info "
    "(Address/Phone/Email/Hours or Newsletter) on the right, and Legal links at the bottom — NEVER "
    "add redundant footer link columns duplicating header nav links or in-page category filters!\n"
    "- Load assets in exact order: theme-init.js (first in <head>, classic sync script), css/styles.css, "
    "assets/css/theme-switcher.css (if present), assets/css/theme-preset.css, component CSS files, "
    "optional small assets/css/site-overrides.css; and component JS files with 'defer'.\n"
    "- Replace ALL template placeholders ({{BRAND_NAME}}, {{CONTACT_EMAIL}}, etc.) with authentic, "
    "specific copy tailored to the user's business.\n"
    "- OUTPUT TOKEN BUDGET (CRITICAL FOR MULTI-PAGE SITES): Keep each standalone HTML page clean, "
    "semantic, and concise (~120–240 lines per page; 6–10 menu/grid items max, 4–5 FAQs max, "
    "concise 1–2 sentence descriptions, and compact 1-line inline SVG icons). NEVER emit bloated "
    "inline CSS/JS blocks or duplicate already-injected Vault files — all 5 HTML pages MUST fit "
    "comfortably inside one JSON response without hitting output token limits."
)

_INTERACTIVE_RULES = (
    "INTERACTIVE / ANIMATED SITES:\n"
    "- Animate only transform and opacity; use IntersectionObserver for scroll reveals.\n"
    "- Include '@media (prefers-reduced-motion: reduce)' plus a matchMedia check in JS.\n"
    "- Keep animation controller classes/modules separate from DOM state; debounce or "
    "throttle scroll/resize handlers; clean up listeners and observers."
)

_SPA_RULES = (
    "SPA / SSR APPS (Next.js App Router / React / TypeScript):\n"
    "- Feature-based structure: frontend/src/features/<feature>/..., "
    "frontend/src/components/ui/..., frontend/src/lib/api.ts.\n"
    "- Strict TypeScript with no 'any'. Render explicit loading, error, empty and success "
    "states. Forms have accessible labels and inline validation."
)

_API_RULES = (
    "API-CONNECTED FRONTENDS:\n"
    "- Match the exact HTTP methods, URL paths, status codes and JSON field names from the "
    "architecture and backend notes.\n"
    "- Centralize all fetch calls in one API client module with error normalization and a "
    "configurable base URL (never hardcode secrets or absolute production URLs).\n"
    "- Never inject untrusted data with innerHTML; use textContent or framework escaping."
)

_ANDROID_RULES = (
    "MOBILE PROJECTS (Android Compose, React Native/Expo, Flutter):\n"
    "- If the architecture is a standalone mobile app (Android Kotlin/Compose, React Native/Expo, "
    "or Flutter/Dart) with no separate web portal, do NOT invent a web UI. Output only a short "
    "frontend/README.md explaining that the UI lives in the mobile application module."
)

_AUTH_RULES = (
    "AUTHENTICATION & SECURITY RULES (when in-app authentication exists):\n"
    "- If auth routes exist, implement clean login/logout forms and user profile/status in UI.\n"
    "- Double Submit CSRF: Include X-CSRF-Token header on all state-changing POST/PUT/DELETE "
    "requests read from cookie/header.\n"
    "- Credentials: Include 'credentials: \"include\"' on all fetch requests for session cookies.\n"
    "- Never store session tokens, access tokens or passwords in localStorage or sessionStorage."
)

_MEDIA_RULES = (
    "3-TIER VISUAL MEDIA & ASSET RULES:\n"
    "- Tier 1 (Vault Vector Assets): For UI icons, ALWAYS use compact inline '<svg width=\"18\" "
    "height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" "
    "aria-hidden=\"true\"><path .../></svg>' (100% file:// compatible). For decorative hero/card "
    "backgrounds and fallbacks, use 'assets/images/hero-mesh.svg' and 'assets/images/placeholder-card.svg'.\n"
    "- Tier 2 (Curated High-Res Photography): When real themed photos improve a marketing, "
    "e-commerce, portfolio, restaurant, travel, or gallery UI, use stable Unsplash URLs "
    "(https://images.unsplash.com/photo-... with '?auto=format&fit=crop&w=1200&q=80'), descriptive "
    "alt attributes, loading=\"lazy\", decoding=\"async\", explicit CSS aspect-ratio to prevent CLS, "
    "and onerror fallback to 'assets/images/placeholder-card.svg' (or load <script src=\"assets/js/media-helpers.js\" defer></script>).\n"
    "- Tier 3 (On-Demand Generated AI Media): If a 'Generated Media Assets' manifest is provided "
    "below, ALWAYS embed those exact local generated paths (e.g. 'assets/images/generated_hero.png' "
    "or '.svg') in the corresponding hero/logo/banner slots. Never invent broken local image paths "
    "that do not exist in the workspace or manifest."
)

_SYSTEM_PROMPT = "\n\n".join(
    (
        _ROLE,
        _FILE_RULES,
        _AUTH_RULES,
        _MEDIA_RULES,
        _STATIC_RULES,
        _INTERACTIVE_RULES,
        _SPA_RULES,
        _API_RULES,
        _ANDROID_RULES,
    )
)


def _artifact_text(ctx: AgentContext, name: str) -> str:
    return str(ctx.prior_artifacts.get(name) or "")


def _capped_blueprint(text: str) -> str:
    """Select the blueprint for ``text`` and cap it so prompts stay concise."""
    blueprint = select_blueprint(stack=text, hosting=text)
    if len(blueprint) <= _BLUEPRINT_MAX_CHARS:
        return blueprint
    cut = blueprint[:_BLUEPRINT_MAX_CHARS].rsplit("\n", 1)[0]
    return cut + "\n[... blueprint truncated ...]"


def _is_android_project(ctx: AgentContext) -> bool:
    """Conservative hint: mobile app markers present and no web UI framework in the design."""
    design = f"{_artifact_text(ctx, 'architecture')} {_artifact_text(ctx, 'tasks')}"
    if _WEB_UI_RE.search(design):
        return False
    return bool(_MOBILE_APP_RE.search(f"{ctx.prompt} {design}"))


def _extract_planned_static_pages(ctx: AgentContext) -> list[str]:
    """Return ordered standalone HTML pages when building a multi-page static site, else []."""
    if _is_android_project(ctx):
        return []

    arch = _artifact_text(ctx, "architecture")
    pages: list[str] = []
    # 1. Primary signal: Architect's Page-to-Vault Composition Map (always authoritative)
    if "## Page-to-Vault Composition Map" in arch:
        section = arch.split("## Page-to-Vault Composition Map", 1)[1].split("\n## ", 1)[0]
        for pg in _ARCH_PAGE_RE.findall(section):
            low = pg.lower()
            if low not in pages:
                pages.append(low)

    # 2. Fallback: static prompt mentioning 3+ standalone .html pages
    if len(pages) < 3 and is_static_website_prompt(ctx.prompt):
        for pg in _HTML_PAGE_MENTION_RE.findall(f"{ctx.prompt}\n{arch}"):
            low = pg.lower()
            if low not in pages:
                pages.append(low)

    # Ensure index.html is always generated first
    if "index.html" in pages:
        pages = ["index.html"] + [p for p in pages if p != "index.html"]
    return pages if len(pages) >= 3 else []


def _extract_shared_shell_snippet(index_html: str) -> str:
    """Extract canonical header, mobile drawer, and footer from index.html for secondary pages."""
    parts: list[str] = []
    for label, pattern in (
        ("Canonical Header", _HEADER_BLOCK_RE),
        ("Canonical Mobile Drawer", _DRAWER_BLOCK_RE),
        ("Canonical Footer", _FOOTER_BLOCK_RE),
    ):
        m = pattern.search(index_html)
        if m:
            parts.append(f"### {label}\n```html\n{m.group(0)[:4500]}\n```")
    return "\n\n".join(parts)


class FrontendAgent(BaseAgent[FrontendOutput]):
    role = AgentRole.FRONTEND
    output_schema = FrontendOutput
    system_prompt = _SYSTEM_PROMPT

    async def run(self, ctx: AgentContext) -> AgentResult:
        """Generate frontend files; chunk multi-page static sites across focused passes.

        Generating 5 full HTML pages in a single JSON call can exceed OpenAI/Gemini
        16K-32K output token limits. Splitting into Pass 1 (index.html + site-overrides.css)
        followed by 2-page batches reusing the exact canonical header/footer eliminates
        truncation while guaranteeing 100% identical navigation across all pages.
        """
        planned_pages = _extract_planned_static_pages(ctx)
        if len(planned_pages) < 3:
            return await super().run(ctx)

        base_system = self.get_system_prompt(ctx)
        base_user = self.build_user_prompt(ctx)
        total_usage = LLMUsage()
        collected_files: list[GeneratedFile] = []
        run_instructions = ""
        summaries: list[str] = []

        # Pass 1: Home page (index.html) + optional site-overrides.css / app.js
        first_page = planned_pages[0]
        pass1_user = (
            f"{base_user}\n\n"
            f"## MULTI-PAGE GENERATION — PASS 1 OF {1 + (len(planned_pages) - 1 + 1) // 2}\n"
            f"Generate ONLY `frontend/{first_page}` and `frontend/assets/css/site-overrides.css` "
            f"(plus optional `frontend/assets/js/app.js` only if custom glue is needed). "
            f"Do NOT emit the other HTML pages yet ({', '.join(planned_pages[1:])}) — they will "
            f"be generated in the next pass using your exact header and footer from `{first_page}`."
        )
        resp1 = await self._llm.generate(
            [
                LLMMessage(role="system", content=base_system),
                LLMMessage(role="user", content=pass1_user),
            ],
            response_schema=FrontendOutput,
            temperature=self.temperature,
        )
        if resp1.parsed is None:
            raise RuntimeError("FrontendAgent pass 1 did not return structured FrontendOutput")
        total_usage = total_usage + resp1.usage
        collected_files.extend(resp1.parsed.files)
        summaries.append(resp1.parsed.summary)
        run_instructions = resp1.parsed.run_instructions

        index_content = next(
            (
                f.content
                for f in resp1.parsed.files
                if normalize_output_path(f.path).lower() == f"frontend/{first_page}"
            ),
            "",
        )
        shared_shell = _extract_shared_shell_snippet(index_content)

        seen_chunk_keys = {normalize_output_path(f.path).lower() for f in collected_files}
        # Remaining passes: 2 secondary pages per pass
        remaining = planned_pages[1:]
        batches = [remaining[i : i + 2] for i in range(0, len(remaining), 2)]
        total_passes = 1 + len(batches)
        for batch_idx, batch_pages in enumerate(batches, start=2):
            target_list = ", ".join(f"`frontend/{pg}`" for pg in batch_pages)
            shell_block = (
                f"\n## Canonical Header, Drawer & Footer from `{first_page}` "
                f"(COPY VERBATIM into every page below so navigation is 100% identical)\n"
                f"{shared_shell}\n"
                if shared_shell
                else ""
            )
            pass_user = (
                f"{base_user}\n"
                f"{shell_block}\n"
                f"## MULTI-PAGE GENERATION — PASS {batch_idx} OF {total_passes}\n"
                f"Generate ONLY these standalone HTML page(s): {target_list}.\n"
                f"Do NOT re-emit `frontend/{first_page}`, `site-overrides.css`, or any already-injected "
                f"Vault CSS/JS files. Include the exact canonical header/footer above, a visible "
                f"'← Back to Home' link to `index.html`, and `<link rel=\"stylesheet\" href=\"assets/css/site-overrides.css\">`."
            )
            resp_n = await self._llm.generate(
                [
                    LLMMessage(role="system", content=base_system),
                    LLMMessage(role="user", content=pass_user),
                ],
                response_schema=FrontendOutput,
                temperature=self.temperature,
            )
            if resp_n.parsed is None:
                raise RuntimeError(
                    f"FrontendAgent pass {batch_idx} did not return structured FrontendOutput"
                )
            total_usage = total_usage + resp_n.usage
            for f in resp_n.parsed.files:
                fk = normalize_output_path(f.path).lower()
                if fk in seen_chunk_keys:
                    # Keep Pass 1's canonical file instead of letting later passes overwrite it
                    continue
                seen_chunk_keys.add(fk)
                collected_files.append(f)

        merged_output = FrontendOutput(
            summary=summaries[0] if summaries else "Generated multi-page static website.",
            files=collected_files,
            run_instructions=run_instructions or "Open frontend/index.html in a browser.",
        )
        return self.to_result(merged_output, total_usage)

    def get_system_prompt(self, ctx: AgentContext) -> str:
        text = f"{ctx.prompt} {_artifact_text(ctx, 'architecture')} {_artifact_text(ctx, 'tasks')}"
        specialists = select_specialists_for_context(text, role_scope="frontend", max_specialists=2)
        spec_block = format_specialist_prompt(specialists, mode="build")
        return f"{self.system_prompt}\n\n{spec_block}" if spec_block else self.system_prompt

    def build_user_prompt(self, ctx: AgentContext) -> str:
        text = f"{ctx.prompt} {_artifact_text(ctx, 'architecture')}"
        selected = _capped_blueprint(text)
        if _is_android_project(ctx):
            directive = (
                "This is a MOBILE APP project. Output only a short frontend/README.md "
                "explaining that the UI lives in the mobile application module."
            )
        else:
            has_vault = bool(_artifact_text(ctx, "vault_manifest").strip())
            if has_vault:
                directive = (
                    "Build the web UI under frontend/ using VAULT-FIRST COMPOSITION: link the "
                    "pre-injected Vault CSS/JS/SVG files directly instead of rewriting them, and "
                    "focus your output on the adapted HTML pages and any small custom glue needed."
                )
            else:
                directive = (
                    "Build the web UI under frontend/ following the blueprint below and the "
                    "exact API contract from the architecture and backend notes."
                )
                if "# Full-Stack Studio Specification" in (ctx.prompt or ""):
                    directive += (
                        "\nFULL-STACK DYNAMIC UI CONTRACT (MUST MATCH BACKEND & VAULT PACKS):\n"
                        "- Use `window.FSApi` (`assets/js/api-client.js`) for all REST calls so "
                        "HttpOnly cookies and `X-CSRF-Token` headers are sent automatically.\n"
                        "- For login/register/reset, reuse `ui-auth-portal` (`data-auth-form`, "
                        "`data-auth-guard`, `data-auth-logout`).\n"
                        "- For the Admin Dashboard (`frontend/admin/index.html`), configure "
                        "`window.FS_ADMIN_ENTITIES` matching the exact `/api/<table>` endpoints "
                        "and columns from `Backend Implementation Notes` and `db_contract.json`."
                    )
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "auth_spec", "Authentication Specification")
            + "\n"
            + prior(ctx, "tasks", "Engineering Task Plan")
            + "\n"
            + prior(ctx, "backend_notes", "Backend Implementation Notes")
            + "\n"
            + prior(
                ctx,
                "api_contract_ts",
                "Auto-Generated TypeScript API Contract (generated-types.ts — MATCH 1:1)",
            )
            + "\n"
            + prior(ctx, "db_contract", "Approved Database Contract (db_contract.json)")
            + "\n"
            + prior(ctx, "vault_manifest", "Pre-Built Vault Assets & Adaptable Slots")
            + "\n"
            + prior(ctx, "media_manifest", "Generated Media Assets")
            + f"\n## Project Type Directive\n{directive}\n"
            + f"\n## Frontend Blueprint\n{selected}\n"
            + "\nWrite the frontend UI files under frontend/."
        )

    def to_result(self, parsed: FrontendOutput, usage: LLMUsage) -> AgentResult:
        if not parsed.files:
            raise ValueError("Frontend agent returned no files")
        if len(parsed.files) > MAX_FILES:
            raise ValueError(f"Frontend agent returned {len(parsed.files)} files (max {MAX_FILES})")

        artifacts_by_key: dict[str, ArtifactSpec] = {}
        order: list[str] = []
        for file in parsed.files:
            path = normalize_output_path(file.path)
            key = path.lower()
            if f"{key}/".startswith(RESERVED_PREFIX):
                raise ValueError(f"Frontend agent may not write into {RESERVED_PREFIX}: {path}")
            if not key.startswith(FRONTEND_PREFIX):
                raise ValueError(f"Frontend agent must write under {FRONTEND_PREFIX}: {path}")
            if key in artifacts_by_key:
                raise ValueError(f"Frontend agent returned duplicate path: {path}")
            spec = ArtifactSpec(
                name=path[:200],
                path=path,
                artifact_type=artifact_type_for(path),
                content=file.content,
            )
            order.append(key)
            artifacts_by_key[key] = spec
        artifacts = [artifacts_by_key[k] for k in order]

        notes = (
            "# Frontend Implementation Notes\n\n"
            f"{parsed.summary}\n\n"
            f"## Files\n{bullets([f'`{a.path}`' for a in artifacts])}\n\n"
            f"## How to Run\n{parsed.run_instructions.strip()}\n"
        )
        artifacts.append(
            ArtifactSpec(
                name="frontend_notes",
                path="docs/frontend.md",
                artifact_type=ArtifactType.MARKDOWN,
                content=notes,
            )
        )
        return AgentResult(
            summary=parsed.summary,
            artifacts=artifacts,
            raw_output={
                "summary": parsed.summary,
                "files": [a.path for a in artifacts],
                "run_instructions": parsed.run_instructions,
            },
            usage=usage,
        )

    async def repair(
        self,
        ctx: AgentContext,
        *,
        existing_files: dict[str, str],
        findings_report: str,
    ) -> AgentResult:
        """Apply a targeted repair pass to frontend/ files based on review/QA findings."""
        low_report = (findings_report or "").lower()
        frontend_keys = [rel for rel in existing_files if rel.startswith(FRONTEND_PREFIX)]
        # Prioritize files explicitly mentioned in findings_report so they are never truncated/omitted
        frontend_keys.sort(
            key=lambda rel: (
                0 if (rel.lower() in low_report or rel.rsplit("/", 1)[-1].lower() in low_report) else 1,
                rel,
            )
        )
        frontend_blocks: list[str] = []
        used_chars = 0
        max_total = 120_000
        for rel in frontend_keys:
            content = existing_files[rel]
            is_prio = rel.lower() in low_report or rel.rsplit("/", 1)[-1].lower() in low_report
            per_file_cap = 32_000 if is_prio else 16_000
            if not is_prio and used_chars >= max_total:
                frontend_blocks.append(f"### `{rel}` (omitted for token budget)")
                continue
            snippet = content[:per_file_cap]
            if len(content) > per_file_cap:
                snippet += f"\n... (truncated at {per_file_cap} of {len(content)} chars)"
            used_chars += len(snippet)
            frontend_blocks.append(f"### `{rel}`\n```\n{snippet}\n```")

        files_section = "\n\n".join(frontend_blocks) if frontend_blocks else "(No frontend files)"
        user_prompt = (
            request_header(ctx)
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "backend_notes", "Backend Implementation Notes")
            + "\n"
            + prior(ctx, "vault_manifest", "Pre-built Vault Assets (MUST REUSE)")
            + "\n"
            + prior(ctx, "media_manifest", "Generated Tier 3 Media Assets")
            + f"\n## Current Frontend Files\n{files_section}\n"
            + f"\n## Critical/High Review Findings To Fix\n{findings_report}\n"
            + "\nFix ONLY the reported issues in `frontend/` files. "
            "Return full updated contents for every modified `frontend/` file and preserve "
            "all Vault hooks, Tier 3 media paths, and unaffected functionality."
        )
        system = (
            f"{self.get_system_prompt(ctx)}\n\n"
            "FRONTEND REPAIR MODE:\n"
            "- Fix the exact root causes described in the findings (XSS, CSRF headers, "
            "broken asset links, API URLs/methods/payload keys, unhandled errors, or a11y bugs).\n"
            "- Only return files under `frontend/` that actually need changes."
        )
        base_messages = [
            LLMMessage(role="system", content=system),
            LLMMessage(role="user", content=user_prompt),
        ]
        last_error: Exception | None = None
        for attempt in range(self.max_attempts):
            messages = list(base_messages)
            if attempt > 0 and last_error is not None:
                messages.append(
                    LLMMessage(
                        role="user",
                        content=(
                            f"Your previous frontend repair attempt failed:\n{last_error}\n"
                            "Fix this exact issue and return valid files under `frontend/`."
                        ),
                    )
                )
            try:
                response = await self._llm.generate(
                    messages,
                    response_schema=self.output_schema,
                    temperature=0.1,
                    max_tokens=self.max_tokens,
                )
            except Exception as exc:
                last_error = exc
                continue
            if response.parsed is None:
                last_error = ValueError("FrontendAgent.repair did not receive a parsed FrontendOutput")
                continue
            try:
                return self.to_result(response.parsed, response.usage)
            except ValueError as exc:
                last_error = exc
                continue
        raise last_error or ValueError("FrontendAgent.repair produced no result")
