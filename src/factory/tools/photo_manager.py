"""Zero-token per-page local photo organizer, localizer, and PHOTO_GUIDE.md generator.

Scans top-level ``frontend/*.html`` pages, assigns a unique semantic ``data-photo-id``
(and ``id="photo-<id>"``) to every content ``<img>``, downloads external URLs into
``frontend/assets/photos/<page>_photos/<photo-id>.<ext>`` (falling back to a crisp,
labeled SVG placeholder if an external image is offline or 404), rewrites HTML ``src``
to the clean relative local path, and writes ``frontend/assets/photos/PHOTO_GUIDE.md``
so users can locate and replace any photo in seconds without editing HTML.
"""

from __future__ import annotations

import html as html_lib
import re
from dataclasses import dataclass, field
from pathlib import Path

import httpx

_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(
    r"""([a-zA-Z0-9_:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""",
    re.DOTALL,
)

# Decorative Vault SVGs that should stay in assets/images/ instead of being moved to photos/
_SKIP_LOCAL_PATHS = (
    "assets/images/hero-mesh.svg",
    "assets/images/placeholder-card.svg",
    "assets/images/icons.svg",
)

_MAX_IMAGE_BYTES = 4 * 1024 * 1024  # 4 MB safety cap per downloaded photo

_CONTENT_TYPE_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/svg+xml": ".svg",
}


@dataclass(frozen=True, slots=True)
class PhotoSlotRecord:
    photo_id: str
    page: str
    folder: str
    local_rel_path: str
    alt_text: str
    source_origin: str
    status: str  # "downloaded" | "local" | "placeholder"


@dataclass(frozen=True, slots=True)
class PhotoManifestResult:
    records: list[PhotoSlotRecord] = field(default_factory=list)
    modified_html_files: list[str] = field(default_factory=list)
    guide_markdown: str = ""


def _parse_attrs(tag: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    for m in _ATTR_RE.finditer(tag):
        key = m.group(1).lower()
        val = m.group(2) if m.group(2) is not None else (m.group(3) or "")
        attrs[key] = val
    return attrs


def _set_or_replace_attr(tag: str, name: str, value: str) -> str:
    safe_val = value.replace('"', "&quot;")
    pattern = re.compile(
        rf"""(?<![a-zA-Z0-9_-]){re.escape(name)}\s*=\s*(?:"[^"]*"|'[^']*')""",
        re.IGNORECASE,
    )
    if pattern.search(tag):
        return pattern.sub(f'{name}="{safe_val}"', tag, count=1)
    if tag.endswith("/>"):
        return f'{tag[:-2].rstrip()} {name}="{safe_val}" />'
    return f'{tag[:-1].rstrip()} {name}="{safe_val}">'


def _infer_slot_role(attrs: dict[str, str]) -> str:
    cls = attrs.get("class", "").lower()
    alt = attrs.get("alt", "").lower()
    combined = f"{cls} {alt}"
    if "lc-img" in cls or "gallery" in combined or "slide" in combined:
        return "gallery"
    if "pat-" in cls or any(k in combined for k in ("chef", "sommelier", "manager", "founder", "team", "portrait", "director")):
        return "team"
    if "hero" in combined or "bh-" in cls:
        return "hero"
    if any(k in combined for k in ("dining", "interior", "room", "venue", "patio", "terrace", "bar")):
        return "venue"
    if any(k in combined for k in ("story", "kitchen", "heritage", "craft", "cellar")):
        return "story"
    if any(k in combined for k in ("dish", "tapas", "paella", "oyster", "seafood", "wine", "plate", "food")):
        return "dish"
    return "photo"


def _make_placeholder_svg(photo_id: str, alt_text: str, folder_name: str) -> str:
    safe_id = html_lib.escape(photo_id)
    label = html_lib.escape((alt_text.strip() or photo_id)[:56])
    folder_hint = html_lib.escape(f"assets/photos/{folder_name}/{photo_id}.svg")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600" width="800" height="600" role="img" '
        f'aria-label="{label}">\n'
        "  <defs>\n"
        '    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#1e293b"/>\n'
        '      <stop offset="100%" stop-color="#0f172a"/>\n'
        "    </linearGradient>\n"
        "  </defs>\n"
        '  <rect width="800" height="600" fill="url(#bg)"/>\n'
        '  <rect x="28" y="28" width="744" height="544" rx="18" fill="none" stroke="#475569" stroke-dasharray="10 8" stroke-width="2"/>\n'
        '  <g transform="translate(364, 200)" fill="none" stroke="#94a3b8" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">\n'
        '    <rect x="4" y="8" width="64" height="48" rx="8"/>\n'
        '    <circle cx="24" cy="26" r="6"/>\n'
        '    <path d="M68 44 L50 28 L34 44 L24 36 L8 52"/>\n'
        "  </g>\n"
        f'  <text x="400" y="302" text-anchor="middle" fill="#f8fafc" font-family="system-ui, -apple-system, sans-serif" font-size="24" font-weight="700">{safe_id}</text>\n'
        f'  <text x="400" y="340" text-anchor="middle" fill="#cbd5e1" font-family="system-ui, -apple-system, sans-serif" font-size="16">{label}</text>\n'
        f'  <text x="400" y="382" text-anchor="middle" fill="#64748b" font-family="monospace" font-size="13">Replace: {folder_hint}</text>\n'
        "</svg>\n"
    )


def _download_image(client: httpx.Client, url: str) -> tuple[bytes, str] | None:
    try:
        resp = client.get(url, headers={"User-Agent": "Mozilla/5.0 AI-Software-Factory/1.0"})
        if resp.status_code != 200:
            return None
        ctype = (resp.headers.get("content-type") or "").split(";", 1)[0].strip().lower()
        ext = _CONTENT_TYPE_EXT.get(ctype)
        if not ext:
            return None
        data = resp.content
        if not data or len(data) > _MAX_IMAGE_BYTES:
            return None
        return data, ext
    except Exception:
        return None


def _render_photo_guide(records: list[PhotoSlotRecord]) -> str:
    lines = [
        "# Website Photo Asset Guide",
        "",
        "Every photo on this website is stored locally inside per-page folders under `frontend/assets/photos/` "
        "and linked by a unique `data-photo-id` attribute so you can find and replace any image in seconds.",
        "",
        "## How to Replace Any Photo",
        "1. Find the **Photo ID** and **File Path** in the table below.",
        "2. Overwrite that file in `frontend/assets/photos/<page>_photos/` with your own photo using the **exact same filename** (no HTML editing needed!).",
        "3. Refresh the browser.",
        "",
        "## Photo Inventory",
        "| Photo ID | Page | Description / Alt Text | Status | File Path (Overwrite to Replace) |",
        "|---|---|---|---|---|",
    ]
    if not records:
        lines.append("| _(none)_ | - | No content photos detected | - | - |")
    else:
        for r in records:
            desc = (r.alt_text or "-").replace("|", "/").replace("\n", " ")[:70]
            lines.append(
                f"| `{r.photo_id}` | `{r.page}` | {desc} | `{r.status}` | `frontend/{r.local_rel_path}` |"
            )
    lines.append("")
    return "\n".join(lines)


def localize_static_site_photos(
    workspace_root: Path,
    *,
    download_external: bool = True,
) -> PhotoManifestResult:
    """Organize all static HTML photos into ``frontend/assets/photos/<page>_photos/`` with IDs."""
    frontend_dir = workspace_root / "frontend"
    if not frontend_dir.is_dir():
        return PhotoManifestResult()

    html_files = sorted(p for p in frontend_dir.glob("*.html") if p.is_file())
    if not html_files:
        return PhotoManifestResult()

    photos_root = frontend_dir / "assets" / "photos"
    records: list[PhotoSlotRecord] = []
    modified_html: list[str] = []
    used_ids: set[str] = set()
    url_cache: dict[str, tuple[bytes, str] | None] = {}

    client = httpx.Client(timeout=8.0, follow_redirects=True) if download_external else None
    try:
        for html_path in html_files:
            page_name = html_path.name
            page_stem = re.sub(r"[^a-z0-9_-]+", "_", html_path.stem.lower()).strip("_") or "page"
            folder_name = f"{page_stem}_photos"
            page_photos_dir = photos_root / folder_name
            role_counters: dict[str, int] = {}

            original = html_path.read_text(encoding="utf-8", errors="replace")

            def _process_img(match: re.Match[str]) -> str:
                tag = match.group(0)
                attrs = _parse_attrs(tag)
                src = attrs.get("src", "").strip()
                # Skip empty lightbox modal target img (data-lc-dialog-img), data URIs, and decorative Vault SVGs
                if not src or src.startswith("data:") or "data-lc-dialog-img" in tag.lower():
                    return tag
                norm_src = src.split("?", 1)[0].split("#", 1)[0].lstrip("./").lstrip("/")
                if norm_src in _SKIP_LOCAL_PATHS:
                    return tag

                # Determine unique semantic photo_id
                existing_id = re.sub(r"[^a-z0-9_-]+", "-", attrs.get("data-photo-id", "").lower()).strip("-")
                if existing_id and existing_id not in used_ids:
                    photo_id = existing_id
                else:
                    role = _infer_slot_role(attrs)
                    role_counters[role] = role_counters.get(role, 0) + 1
                    candidate = f"{page_stem}-{role}-{role_counters[role]:02d}"
                    while candidate in used_ids:
                        role_counters[role] += 1
                        candidate = f"{page_stem}-{role}-{role_counters[role]:02d}"
                    photo_id = candidate
                used_ids.add(photo_id)

                alt_text = attrs.get("alt", "").strip()
                page_photos_dir.mkdir(parents=True, exist_ok=True)

                # Resolve / download / materialize the image locally
                local_rel = ""
                status = "local"
                if src.startswith(("http://", "https://")):
                    downloaded: tuple[bytes, str] | None = None
                    if client is not None:
                        if src not in url_cache:
                            url_cache[src] = _download_image(client, src)
                        downloaded = url_cache[src]
                    if downloaded is not None:
                        raw_bytes, ext = downloaded
                        dest = page_photos_dir / f"{photo_id}{ext}"
                        dest.write_bytes(raw_bytes)
                        local_rel = f"assets/photos/{folder_name}/{dest.name}"
                        status = "downloaded"
                    else:
                        dest = page_photos_dir / f"{photo_id}.svg"
                        dest.write_text(_make_placeholder_svg(photo_id, alt_text, folder_name), encoding="utf-8")
                        local_rel = f"assets/photos/{folder_name}/{dest.name}"
                        status = "placeholder"
                else:
                    # Local path: keep if already exists under assets/photos/<folder_name>, else materialize
                    existing_local = (frontend_dir / norm_src).resolve()
                    try:
                        existing_local.relative_to(frontend_dir.resolve())
                        inside = True
                    except ValueError:
                        inside = False
                    if inside and existing_local.is_file():
                        if norm_src.startswith(f"assets/photos/{folder_name}/"):
                            local_rel = norm_src
                            status = "local"
                        else:
                            ext = existing_local.suffix.lower() or ".jpg"
                            dest = page_photos_dir / f"{photo_id}{ext}"
                            dest.write_bytes(existing_local.read_bytes())
                            local_rel = f"assets/photos/{folder_name}/{dest.name}"
                            status = "local"
                    else:
                        dest = page_photos_dir / f"{photo_id}.svg"
                        dest.write_text(_make_placeholder_svg(photo_id, alt_text, folder_name), encoding="utf-8")
                        local_rel = f"assets/photos/{folder_name}/{dest.name}"
                        status = "placeholder"

                records.append(
                    PhotoSlotRecord(
                        photo_id=photo_id,
                        page=page_name,
                        folder=folder_name,
                        local_rel_path=local_rel,
                        alt_text=alt_text,
                        source_origin=src,
                        status=status,
                    )
                )

                updated_tag = _set_or_replace_attr(tag, "src", local_rel)
                updated_tag = _set_or_replace_attr(updated_tag, "data-photo-id", photo_id)
                if "id" not in attrs:
                    updated_tag = _set_or_replace_attr(updated_tag, "id", f"photo-{photo_id}")
                return updated_tag

            updated = _IMG_TAG_RE.sub(_process_img, original)
            if updated != original:
                html_path.write_text(updated, encoding="utf-8")
                modified_html.append(f"frontend/{page_name}")
    finally:
        if client is not None:
            client.close()

    guide_md = ""
    if records:
        photos_root.mkdir(parents=True, exist_ok=True)
        guide_md = _render_photo_guide(records)
        (photos_root / "PHOTO_GUIDE.md").write_text(guide_md, encoding="utf-8")

    return PhotoManifestResult(
        records=records,
        modified_html_files=modified_html,
        guide_markdown=guide_md,
    )
