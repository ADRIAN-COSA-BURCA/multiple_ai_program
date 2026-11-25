"""Tier 3 On-Demand AI Media Asset Generator.

Triggered ONLY when a user prompt explicitly requests custom AI-generated
visuals (e.g. hero image, brand logo, banner, custom illustration/photo).
Normal API/CRUD/dashboard builds skip this completely (0ms, $0.00).

Backends:
1. Primary: Google Imagen via the official ``google-genai`` SDK when
   ``GEMINI_API_KEY`` is configured and ``llm_provider != "fake"``.
2. Fallback: Clean, themed local SVG artwork so offline/test/quota-limited
   runs never crash and always provide valid local files under
   ``frontend/assets/images/``.
"""

from __future__ import annotations

import html
import logging
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Explicit generation intent patterns — deliberately strict so normal builds
# (e.g. "build a photo gallery app") do NOT trigger paid image generation unless
# the user asks to generate/create custom AI visuals.
_EXPLICIT_GEN_RE = re.compile(
    r"\b("
    r"(?:generate|create|make|design)\s+(?:a\s+|an\s+|custom\s+|unique\s+|original\s+|ai\s+){0,2}"
    r"(?:ai\s+)?(?:hero\s+image|hero\s+photo|hero\s+banner|banner\s+image|logo|brand\s+logo|"
    r"illustration|artwork|photo|photos|image|images|cover\s+image|product\s+photo)"
    r"|ai[\s-]+(?:generated|created)\s+(?:image|images|photo|photos|logo|banner|art|artwork)"
    r"|use\s+imagen"
    r")\b",
    re.IGNORECASE,
)

_SLOT_PATTERNS: list[tuple[str, str, str, re.Pattern[str]]] = [
    (
        "logo",
        "1:1",
        "Minimalist modern vector-style brand logo mark on a clean dark background, crisp geometric silhouette, no text clutter",
        re.compile(r"\b(logo|brand\s+mark|emblem|icon\s+logo)\b", re.IGNORECASE),
    ),
    (
        "hero",
        "16:9",
        "High-resolution editorial wide-angle hero banner photograph, cinematic lighting, modern web design composition",
        re.compile(r"\b(hero|banner|header\s+image|cover|landing|background\s+image)\b", re.IGNORECASE),
    ),
    (
        "feature",
        "4:3",
        "High-resolution studio-lit showcase image for website feature section, crisp detail, balanced composition",
        re.compile(r"\b(product\s+photo|illustration|artwork|gallery|photo|photos|image|images)\b", re.IGNORECASE),
    ),
]


class MediaRequest(BaseModel):
    """A single on-demand media asset to generate for a run."""

    slot: str
    aspect_ratio: str = "16:9"
    prompt: str
    rel_path: str


class GeneratedMediaAsset(BaseModel):
    """Result record for one generated asset written into the workspace."""

    slot: str
    rel_path: str
    web_path: str
    aspect_ratio: str
    provider: str
    alt_text: str


class MediaGenerationSummary(BaseModel):
    """Summary of all Tier 3 assets generated for a run."""

    triggered: bool = False
    assets: list[GeneratedMediaAsset] = Field(default_factory=list)
    manifest_markdown: str = ""


def _extract_theme_summary(prompt: str) -> str:
    """Return a clean, compact theme snippet from the user's prompt."""
    cleaned = " ".join(prompt.strip().split())
    return cleaned[:220] if len(cleaned) > 220 else cleaned


def detect_media_requests(prompt: str, *, max_images: int = 3) -> list[MediaRequest]:
    """Detect whether the prompt explicitly asks for custom AI-generated visuals.

    Returns an empty list for normal prompts so there is zero latency/cost overhead.
    """
    if not prompt or max_images <= 0:
        return []
    if not _EXPLICIT_GEN_RE.search(prompt):
        return []

    theme = _extract_theme_summary(prompt)
    requests: list[MediaRequest] = []
    seen_slots: set[str] = set()

    for slot, aspect_ratio, style_hint, pattern in _SLOT_PATTERNS:
        if len(requests) >= max_images:
            break
        if pattern.search(prompt) and slot not in seen_slots:
            seen_slots.add(slot)
            requests.append(
                MediaRequest(
                    slot=slot,
                    aspect_ratio=aspect_ratio,
                    prompt=f"{style_hint}. Subject/theme: {theme}",
                    rel_path=f"frontend/assets/images/generated_{slot}.png",
                )
            )

    if not requests:
        requests.append(
            MediaRequest(
                slot="hero",
                aspect_ratio="16:9",
                prompt=(
                    "High-resolution editorial wide-angle hero banner photograph, "
                    f"cinematic lighting. Subject/theme: {theme}"
                ),
                rel_path="frontend/assets/images/generated_hero.png",
            )
        )

    return requests[:max_images]


def _render_fallback_svg(req: MediaRequest) -> str:
    """Generate a clean, themed local SVG when Imagen is unavailable or offline."""
    dims = {
        "1:1": (512, 512),
        "4:3": (800, 600),
        "16:9": (1280, 720),
    }
    width, height = dims.get(req.aspect_ratio, (1280, 720))
    label = html.escape(req.slot.upper())
    subtitle = html.escape(_extract_theme_summary(req.prompt)[:64])

    if req.slot == "logo":
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">\n'
            '  <defs>\n'
            '    <linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">\n'
            '      <stop offset="0%" stop-color="#8b5cf6"/>\n'
            '      <stop offset="100%" stop-color="#06b6d4"/>\n'
            '    </linearGradient>\n'
            '  </defs>\n'
            f'  <rect width="{width}" height="{height}" rx="96" fill="#0f172a"/>\n'
            '  <polygon points="256,88 408,176 408,336 256,424 104,336 104,176" '
            'fill="none" stroke="url(#lg)" stroke-width="24" stroke-linejoin="round"/>\n'
            '  <circle cx="256" cy="256" r="56" fill="url(#lg)"/>\n'
            '</svg>\n'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" preserveAspectRatio="xMidYMid slice">\n'
        '  <defs>\n'
        '    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">\n'
        '      <stop offset="0%" stop-color="#0f172a"/>\n'
        '      <stop offset="50%" stop-color="#1e1b4b"/>\n'
        '      <stop offset="100%" stop-color="#0b1120"/>\n'
        '    </linearGradient>\n'
        '    <radialGradient id="glow" cx="70%" cy="30%" r="55%">\n'
        '      <stop offset="0%" stop-color="#06b6d4" stop-opacity="0.45"/>\n'
        '      <stop offset="100%" stop-color="#06b6d4" stop-opacity="0"/>\n'
        '    </radialGradient>\n'
        '  </defs>\n'
        f'  <rect width="{width}" height="{height}" fill="url(#bg)"/>\n'
        f'  <rect width="{width}" height="{height}" fill="url(#glow)"/>\n'
        f'  <text x="50%" y="48%" text-anchor="middle" fill="#f8fafc" font-family="system-ui,sans-serif" '
        f'font-size="42" font-weight="700">{label} VISUAL</text>\n'
        f'  <text x="50%" y="56%" text-anchor="middle" fill="#94a3b8" font-family="system-ui,sans-serif" '
        f'font-size="18">{subtitle}</text>\n'
        '</svg>\n'
    )


def render_manifest_markdown(assets: list[GeneratedMediaAsset]) -> str:
    """Render a compact markdown manifest consumed by FrontendAgent."""
    if not assets:
        return ""
    lines = [
        "# Generated Media Assets (Tier 3)",
        "",
        "The following local visual assets were generated on-demand and saved directly into the workspace.",
        "Embed these exact relative paths in `frontend/index.html` and CSS (do not replace with broken paths):",
        "",
    ]
    for asset in assets:
        lines.append(
            f"- **{asset.slot}** (`{asset.aspect_ratio}`, provider: `{asset.provider}`): "
            f"`{asset.web_path}` (workspace file: `{asset.rel_path}`)"
        )
        lines.append(
            f'  - HTML: `<img src="{asset.web_path}" alt="{asset.alt_text}" loading="lazy" decoding="async" />`'
        )
    lines.append("")
    return "\n".join(lines)


class MediaAssetTool:
    """On-demand Tier 3 image generator with Google Imagen + safe SVG fallback."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = "imagen-3.0-generate-002",
        enable_remote: bool = True,
        genai_client: Any | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.enable_remote = enable_remote
        self._client = genai_client

    async def _try_imagen(self, req: MediaRequest) -> bytes | None:
        """Attempt remote image generation via Google GenAI Imagen API."""
        if not self.enable_remote or (not self.api_key and self._client is None):
            return None

        try:
            client = self._client
            if client is None:
                from google import genai

                client = genai.Client(api_key=self.api_key)

            from google.genai import types

            response = await client.aio.models.generate_images(
                model=self.model,
                prompt=req.prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio=req.aspect_ratio,
                    output_mime_type="image/png",
                ),
            )
            generated = getattr(response, "generated_images", None) or []
            if not generated:
                return None
            img_obj = getattr(generated[0], "image", None)
            image_bytes = getattr(img_obj, "image_bytes", None)
            if isinstance(image_bytes, (bytes, bytearray)) and len(image_bytes) > 0:
                return bytes(image_bytes)
        except Exception as exc:
            logger.warning(
                "Tier 3 Imagen generation failed for slot '%s' (%s); falling back to themed SVG.",
                req.slot,
                exc,
            )
        return None

    async def generate_assets(
        self,
        workspace_root: Path,
        requests: list[MediaRequest],
    ) -> MediaGenerationSummary:
        """Generate all requested assets into ``workspace_root``."""
        if not requests:
            return MediaGenerationSummary(triggered=False)

        assets: list[GeneratedMediaAsset] = []
        for req in requests:
            image_bytes = await self._try_imagen(req)
            if image_bytes is not None:
                rel_path = req.rel_path
                dest = workspace_root / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(image_bytes)
                provider = f"imagen:{self.model}"
            else:
                rel_path = req.rel_path.rsplit(".", 1)[0] + ".svg"
                dest = workspace_root / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(_render_fallback_svg(req), encoding="utf-8")
                provider = "svg-fallback"

            web_path = rel_path.removeprefix("frontend/")
            assets.append(
                GeneratedMediaAsset(
                    slot=req.slot,
                    rel_path=rel_path,
                    web_path=web_path,
                    aspect_ratio=req.aspect_ratio,
                    provider=provider,
                    alt_text=f"Generated {req.slot} graphic",
                )
            )

        manifest = render_manifest_markdown(assets)
        return MediaGenerationSummary(
            triggered=True,
            assets=assets,
            manifest_markdown=manifest,
        )
