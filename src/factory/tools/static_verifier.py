"""Zero-token static website HTML/CSS/JS integrity & Vault-hook verifier.

Catches common LLM assembly regressions in <5ms before a static site is delivered:
1. `<script type="module">` (breaks when opened directly via file://)
2. Broken local `<link href="...">` or `<script src="...">` asset paths
3. Secondary pages (about.html, contact.html, legal.html, 404.html) missing a link back to index.html
4. Mismatched Vault HTML hooks (`.shf-inner` instead of `.shf-header-inner`,
   `data-bh-span="col-..."` instead of `"2x2"`/`"2x1"`, `data-cc-accept` instead of
   `data-cc-accept-all`, `data-pat-filter` without `data-pat-root`, `data-sm-root`
   without `data-sm-item`, `data-lh-root` with `data-day=` instead of `data-lh-day=`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

_SCRIPT_MODULE_RE = re.compile(r"<script\b[^>]*\btype\s*=\s*['\"]module['\"]", re.IGNORECASE)
_ASSET_REF_RE = re.compile(
    r"(?:<link\b[^>]*\bhref|<script\b[^>]*\bsrc)\s*=\s*['\"]([^'\"]+)['\"]",
    re.IGNORECASE,
)
_INDEX_LINK_RE = re.compile(r"\bhref\s*=\s*['\"](?:\./|/)?index\.html(?:[#?][^'\"]*)?['\"]", re.IGNORECASE)
_ROOT_REL_LINK_RE = re.compile(
    r"\b(?:href|src)\s*=\s*['\"](/[a-zA-Z0-9._/-]*\.(?:html|css|js|svg|png|jpg|jpeg|webp)|/)['\"]",
    re.IGNORECASE,
)
_ARCH_PAGE_ROW_RE = re.compile(r"^\|\s*`?([a-zA-Z0-9_-]+\.html)`?\s*\|", re.MULTILINE)
_EMPTY_SVG_RE = re.compile(r"<svg\b[^>]*/>|<svg\b[^>]*>\s*</svg>", re.IGNORECASE)
_EMPTY_THEME_SLOT_RE = re.compile(
    r"<div\b[^>]*data-theme-switcher-slot[^>]*>\s*</div>", re.IGNORECASE
)

# Map Vault HTML markers -> (required_css_relpath, optional_required_js_relpath).
# If the HTML uses the Vault marker and the asset file exists in frontend/, the HTML MUST link it.
_VAULT_ASSET_REQUIREMENTS: tuple[tuple[str, str, str | None], ...] = (
    ("shf-header", "assets/css/static-header-footer.css", "assets/js/static-header-footer.js"),
    ("ts-switcher", "assets/css/theme-switcher.css", "assets/js/theme-switcher.js"),
    ("bh-hero", "assets/css/bento-hero-pack.css", None),
    ("bh-bento-grid", "assets/css/bento-hero-pack.css", None),
    ("sm-menu", "assets/css/service-menu-list.css", "assets/js/service-menu-list.js"),
    ("fg-section", "assets/css/filterable-grid.css", "assets/js/filterable-grid.js"),
    ("lc-carousel", "assets/css/lightbox-carousel.css", "assets/js/lightbox-carousel.js"),
    ("faq-section", "assets/css/faq-accordion.css", "assets/js/faq-accordion.js"),
    ("cc-root", "assets/css/cookie-consent.css", "assets/js/cookie-consent.js"),
    ("cf-form", "assets/css/validated-contact-form.css", "assets/js/validated-contact-form.js"),
    ("pat-main", "assets/css/page-about-team.css", "assets/js/page-about-team.js"),
    ("pch-grid", "assets/css/page-contact-hub.css", "assets/js/page-contact-hub.js"),
    ("pld-main", "assets/css/page-legal-docs.css", "assets/js/page-legal-docs.js"),
    ("psf-main", "assets/css/page-status-fallback.css", "assets/js/page-status-fallback.js"),
    ("lh-grid", "assets/css/location-hours.css", "assets/js/location-hours.js"),
)


@dataclass(frozen=True, slots=True)
class StaticCheckResult:
    passed: bool
    issues: list[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        if self.passed:
            return "Static HTML/Vault integrity check passed."
        return f"Static HTML/Vault integrity check found {len(self.issues)} issue(s)."

    @property
    def report_text(self) -> str:
        if self.passed:
            return "PASS: All static HTML/CSS/JS & Vault-hook integrity checks passed."
        lines = ["FAIL: Static HTML/Vault integrity check found the following issues to fix:"]
        lines.extend(f"- {issue}" for issue in self.issues)
        return "\n".join(lines)


_TS_SWITCHER_BLOCK_RE = re.compile(
    r"(<div\b[^>]*class=['\"][^'\"]*\bts-switcher\b[^'\"]*['\"][^>]*>.*?</div>)",
    re.DOTALL | re.IGNORECASE,
)
_ORPHAN_LC_DIALOG_RE = re.compile(
    r"(<div\b[^>]*class=['\"][^'\"]*\blc-dialog-viewport\b[^'\"]*['\"][^>]*>.*?</div>\s*"
    r"(?:<p\b[^>]*class=['\"][^'\"]*\blc-dialog-caption\b[^'\"]*['\"][^>]*>.*?</p>)?)",
    re.DOTALL | re.IGNORECASE,
)
_BROKEN_SCRIPT_TAG_RE = re.compile(
    r"<script\b[^>]*\bsrc=['\"]([^'\"]+)['\"][^>]*>\s*</script>[ \t]*\r?\n?",
    re.IGNORECASE,
)
_BROKEN_LINK_TAG_RE = re.compile(
    r"<link\b[^>]*\bhref=['\"]([^'\"]+)['\"][^>]*/?>[ \t]*\r?\n?",
    re.IGNORECASE,
)
_BROKEN_INSTAGRAM_SVG_RE = re.compile(
    r'(<a\b[^>]*aria-label=["\']Instagram["\'][^>]*>\s*)'
    r'<svg\b[^>]*fill=["\']currentColor["\'][^>]*>.*?</svg>',
    re.DOTALL | re.IGNORECASE,
)
_CRISP_INSTAGRAM_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="2" y="2" width="20" height="20" rx="5" ry="5"/>'
    '<path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/>'
    '<line x1="17.5" y1="6.5" x2="17.51" y2="6.5"/></svg>'
)


def auto_heal_static_site(workspace_root: Path) -> list[str]:
    """Deterministically fix common static HTML assembly bugs in <5ms at 0 LLM tokens.

    Repairs:
    1. Missing Vault CSS <link> tags in <head> and Vault JS <script defer> tags before </body>.
    2. Misplaced <div class="ts-switcher"> outside empty <div data-theme-switcher-slot></div>.
    3. Broken local <script src="..."> tags pointing to non-existent files (e.g. bento-hero-pack.js).
    4. Root-relative leading-slash page/asset links (href="/about.html" -> href="about.html").

    Returns list of relative file paths modified (e.g. ['frontend/index.html']).
    """
    frontend_dir = workspace_root / "frontend"
    if not frontend_dir.is_dir():
        return []

    html_files = sorted(p for p in frontend_dir.glob("*.html") if p.is_file())
    modified: list[str] = []

    for html_path in html_files:
        original = html_path.read_text(encoding="utf-8", errors="replace")
        content = original

        # 1. Remove broken local <script src="..."> tags whose target file does not exist
        def _drop_broken_script(m: re.Match[str]) -> str:
            ref = m.group(1).strip()
            if not ref or ref.startswith(("http://", "https://", "//", "data:")):
                return m.group(0)
            clean_path = ref.split("?", 1)[0].split("#", 1)[0].lstrip("/")
            if clean_path.endswith(".js") and not (frontend_dir / clean_path).is_file():
                return ""
            return m.group(0)

        content = _BROKEN_SCRIPT_TAG_RE.sub(_drop_broken_script, content)

        # 1b. Fix common 'assets/css/styles.css' -> 'css/styles.css' typo and drop broken local <link> tags
        if (
            "assets/css/styles.css" in content
            and not (frontend_dir / "assets" / "css" / "styles.css").is_file()
            and (frontend_dir / "css" / "styles.css").is_file()
        ):
            content = content.replace("assets/css/styles.css", "css/styles.css")

        def _drop_broken_link(m: re.Match[str]) -> str:
            ref = m.group(1).strip()
            if not ref or ref.startswith(("http://", "https://", "//", "data:", "mailto:", "tel:", "#")):
                return m.group(0)
            clean_path = ref.split("?", 1)[0].split("#", 1)[0].lstrip("/")
            if clean_path and not (frontend_dir / clean_path).is_file():
                # Never drop canonical html links; only drop broken local asset <link>s (css/svg/png/ico)
                if clean_path.endswith((".css", ".svg", ".png", ".ico", ".jpg", ".jpeg", ".webp")):
                    return ""
            return m.group(0)

        content = _BROKEN_LINK_TAG_RE.sub(_drop_broken_link, content)

        # 2. Inject missing Vault CSS links into <head> and JS scripts before </body>
        missing_css: list[str] = []
        missing_js: list[str] = []
        for marker, req_css, req_js in _VAULT_ASSET_REQUIREMENTS:
            if marker not in content:
                continue
            if (frontend_dir / req_css).is_file() and req_css not in content and req_css not in missing_css:
                missing_css.append(req_css)
            if req_js and (frontend_dir / req_js).is_file() and req_js not in content and req_js not in missing_js:
                missing_js.append(req_js)

        if missing_css and "</head>" in content:
            links_block = "".join(f'  <link rel="stylesheet" href="{c}">\n' for c in missing_css)
            content = content.replace("</head>", f"{links_block}</head>", 1)

        if missing_js and "</body>" in content:
            scripts_block = "".join(f'  <script src="{j}" defer></script>\n' for j in missing_js)
            content = content.replace("</body>", f"{scripts_block}</body>", 1)

        # 3. Move standalone <div class="ts-switcher"> INSIDE empty <div data-theme-switcher-slot></div>,
        #    or inject frontend/partials/theme-switcher.html directly if the slot was left empty.
        slot_match = _EMPTY_THEME_SLOT_RE.search(content)
        if slot_match:
            ts_match = _TS_SWITCHER_BLOCK_RE.search(content)
            if ts_match:
                ts_html = ts_match.group(1)
                # Remove the standalone block first, then place inside the empty slot
                content = content[: ts_match.start()] + content[ts_match.end() :]
                slot_match2 = _EMPTY_THEME_SLOT_RE.search(content)
                if slot_match2:
                    slot_open = slot_match2.group(0).rsplit("</div>", 1)[0]
                    content = (
                        content[: slot_match2.start()]
                        + f"{slot_open}\n{ts_html}\n</div>"
                        + content[slot_match2.end() :]
                    )
            else:
                ts_partial = frontend_dir / "partials" / "theme-switcher.html"
                if ts_partial.is_file():
                    ts_html = ts_partial.read_text(encoding="utf-8", errors="replace").strip()
                    slot_open = slot_match.group(0).rsplit("</div>", 1)[0]
                    content = (
                        content[: slot_match.start()]
                        + f"{slot_open}\n{ts_html}\n</div>"
                        + content[slot_match.end() :]
                    )

        # 4. Wrap orphan lc-dialog-viewport (missing <dialog class="lc-dialog">) so dead arrows
        #    never appear underneath the carousel and click-to-expand lightbox works properly.
        if "lc-dialog-viewport" in content and "<dialog" not in content.lower():
            content = _ORPHAN_LC_DIALOG_RE.sub(
                r'<dialog class="lc-dialog" data-lc-dialog>\n'
                r'<div class="lc-dialog-bar"><span class="lc-dialog-counter" data-lc-dialog-counter>1 / 4</span>'
                r'<button type="button" class="lc-dialog-close" data-lc-dialog-close aria-label="Close lightbox">&times;</button></div>\n'
                r"\1\n</dialog>",
                content,
                count=1,
            )

        # 5. Fix solid-filled Instagram SVG (<rect> with fill="currentColor" hides the camera lens)
        content = _BROKEN_INSTAGRAM_SVG_RE.sub(rf"\1{_CRISP_INSTAGRAM_SVG}", content)

        # 6. Normalize root-relative leading-slash links (href="/about.html" -> href="about.html", href="/" -> href="index.html")
        content = re.sub(
            r'\b(href|src)=(["\'])/([a-zA-Z0-9._/-]+\.(?:html|css|js|svg|png|jpg|jpeg|webp))\2',
            r"\1=\2\3\2",
            content,
            flags=re.IGNORECASE,
        )
        content = re.sub(r'\bhref=(["\'])/\1', r'href=\1index.html\1', content, flags=re.IGNORECASE)

        if content != original:
            html_path.write_text(content, encoding="utf-8")
            modified.append(f"frontend/{html_path.name}")

    return modified


def verify_static_site(workspace_root: Path) -> StaticCheckResult:
    """Inspect top-level ``frontend/*.html`` files for broken assets, file:// blockers, and Vault hook mismatches."""
    frontend_dir = workspace_root / "frontend"
    if not frontend_dir.is_dir():
        return StaticCheckResult(passed=True)

    html_files = sorted(p for p in frontend_dir.glob("*.html") if p.is_file())
    if not html_files:
        return StaticCheckResult(passed=True)

    issues: list[str] = []

    # 0. Verify all planned HTML pages from docs/architecture.md exist under frontend/
    arch_path = workspace_root / "docs" / "architecture.md"
    if arch_path.is_file():
        arch_text = arch_path.read_text(encoding="utf-8", errors="replace")
        if "## Page-to-Vault Composition Map" in arch_text:
            section = arch_text.split("## Page-to-Vault Composition Map", 1)[1].split("\n## ", 1)[0]
            planned_pages = sorted(set(_ARCH_PAGE_ROW_RE.findall(section)))
            existing_names = {p.name.lower() for p in html_files}
            missing_pages = [pg for pg in planned_pages if pg.lower() not in existing_names]
            if missing_pages:
                issues.append(
                    "Missing planned HTML page(s) from Page-to-Vault Composition Map: "
                    + ", ".join(f"frontend/{pg}" for pg in missing_pages)
                    + ". Generate all planned standalone pages in full."
                )

    for html_path in html_files:
        rel = f"frontend/{html_path.name}"
        content = html_path.read_text(encoding="utf-8", errors="replace")
        lower_content = content.lower()

        # 0b. Catch truncated / incomplete HTML documents (e.g. LLM cut off mid-tag)
        if "<body" not in lower_content or "</body>" not in lower_content or "</html>" not in lower_content:
            issues.append(
                f"{rel}: HTML document is incomplete or truncated (missing <body>, </body>, or </html>). "
                "Output the complete HTML page from <!DOCTYPE html> through </html>."
            )

        # 1. Ban <script type="module"> on static sites (blocked by browsers on file://)
        if _SCRIPT_MODULE_RE.search(content):
            issues.append(
                f"{rel}: Uses '<script type=\"module\">' which is blocked on file://. "
                "Replace with classic '<script src=\"...\" defer></script>' (IIFE)."
            )

        # 2. Verify all local CSS/JS asset references exist on disk
        for ref in _ASSET_REF_RE.findall(content):
            clean_ref = ref.strip()
            if not clean_ref or clean_ref.startswith(("http://", "https://", "//", "data:", "mailto:", "tel:", "#")):
                continue
            clean_path = clean_ref.split("?", 1)[0].split("#", 1)[0].lstrip("/")
            if not clean_path or not (clean_path.endswith(".css") or clean_path.endswith(".js")):
                continue
            target = (frontend_dir / clean_path).resolve()
            if not target.is_relative_to(frontend_dir.resolve()) or not target.is_file():
                issues.append(f"{rel}: Broken local asset reference '{clean_ref}' (file not found).")

        # 3. Every secondary page must provide a clear link back to index.html
        if html_path.name.lower() != "index.html":
            if not _INDEX_LINK_RE.search(content):
                issues.append(
                    f"{rel}: Secondary page is missing a link back to 'index.html' "
                    "(include Home in header nav and a '← Back to Home' link)."
                )

        # 4. Vault HTML hook integrity checks
        if "shf-inner" in content and "shf-header-inner" not in content:
            issues.append(
                f"{rel}: Uses wrong class '.shf-inner'; static-header-footer.css requires '.shf-header-inner' and '<ul class=\"shf-nav-list\">'."
            )

        if 'data-bh-span="col-' in content:
            issues.append(
                f"{rel}: Uses invalid 'data-bh-span=\"col-...\"'; bento-hero-pack.css requires 'data-bh-span=\"2x2\"' or 'data-bh-span=\"2x1\"'."
            )

        if "data-cc-root" in content and "data-cc-accept-all" not in content and "data-cc-accept" in content:
            issues.append(
                f"{rel}: Uses 'data-cc-accept' instead of 'data-cc-accept-all' / 'data-cc-reject-all' required by cookie-consent.js."
            )

        if "data-pat-filter" in content and "data-pat-root" not in content:
            issues.append(
                f"{rel}: Uses 'data-pat-filter' without 'data-pat-root' on <main> (required by page-about-team.js)."
            )

        if "data-sm-root" in content and "data-sm-item" not in content:
            issues.append(
                f"{rel}: Uses 'data-sm-root' without 'data-sm-item' / 'data-sm-tags' on menu items (required by service-menu-list.js)."
            )

        if "data-lh-root" in content and 'data-day="' in content and "data-lh-day=" not in content:
            issues.append(
                f"{rel}: Uses 'data-day=\"...\"' inside 'data-lh-root'; location-hours.js requires 'data-lh-day=\"...\" data-lh-open=\"HH:MM\" data-lh-close=\"HH:MM\"'."
            )

        if "data-fg-filter" in content and "data-fg-root" not in content:
            issues.append(
                f"{rel}: Uses 'data-fg-filter' without 'data-fg-root' on container (required by filterable-grid.js)."
            )

        if "data-fg-root" in content and "data-fg-card" not in content:
            issues.append(
                f"{rel}: Uses 'data-fg-root' without 'data-fg-card' / 'data-fg-category' on filterable cards (required by filterable-grid.js)."
            )

        root_rel_matches = _ROOT_REL_LINK_RE.findall(content)
        if root_rel_matches:
            sample = ", ".join(sorted(set(root_rel_matches))[:4])
            issues.append(
                f"{rel}: Uses root-relative leading-slash paths ({sample}) which break on file:// "
                "and Live Preview. Replace with relative paths (e.g. 'index.html', 'about.html', 'assets/...')."
            )

        empty_svgs = _EMPTY_SVG_RE.findall(content)
        if empty_svgs:
            issues.append(
                f"{rel}: Contains {len(empty_svgs)} empty '<svg></svg>' or '<svg/>' tag(s) which expand "
                "to 300x150px in browsers and create giant buttons or blank icon squares. Replace with "
                "explicitly sized icons (width=\"18\" height=\"18\") using real paths or "
                "'<use href=\"assets/images/icons.svg#icon-...\"></use>'."
            )

        if _EMPTY_THEME_SLOT_RE.search(content) and "data-theme-switcher" in content:
            issues.append(
                f"{rel}: '<div data-theme-switcher-slot></div>' is empty while 'data-theme-switcher' "
                "is rendered outside the header. Move '<div class=\"ts-switcher\" data-theme-switcher>' "
                "INSIDE '<div class=\"shf-theme-slot\" data-theme-switcher-slot>'."
            )

        if "data-pld-root" in content and "pld-docs-container" in content:
            issues.append(
                f"{rel}: Uses non-existent class '.pld-docs-container'; page-legal-docs.css requires "
                "'<section class=\"pld-content-section\"><div class=\"pld-container\"><div class=\"pld-layout\">...'."
            )

        if "assets/images/icons.svg#" in content and not (frontend_dir / "assets" / "images" / "icons.svg").is_file():
            issues.append(
                f"{rel}: References 'assets/images/icons.svg' which is missing on disk (and blocked over file://). "
                "Use compact inline '<svg width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" ...><path .../></svg>' icons."
            )

        # 5. Verify every Vault component used in the HTML actually links its CSS & JS files
        for marker, req_css, req_js in _VAULT_ASSET_REQUIREMENTS:
            if marker not in content:
                continue
            if (frontend_dir / req_css).is_file() and req_css not in content:
                issues.append(
                    f"{rel}: Uses Vault class '{marker}' but forgot to link '{req_css}' in <head> "
                    f"(add <link rel=\"stylesheet\" href=\"{req_css}\">)."
                )
            if req_js and (frontend_dir / req_js).is_file() and req_js not in content:
                issues.append(
                    f"{rel}: Uses Vault class '{marker}' but forgot to load '{req_js}' "
                    f"(add <script src=\"{req_js}\" defer></script>)."
                )

    return StaticCheckResult(passed=len(issues) == 0, issues=issues)
