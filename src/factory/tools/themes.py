"""Theme & Style Preset Engine (Zero-Token Visual Differentiation).

Generates a lightweight ``frontend/assets/css/theme-preset.css`` override layer
that transforms the visual identity of every Vault blueprint (Master CSS + Batch 1
components + Glowing Hamburger) across 8 WCAG 2.1 AA-verified presets, 4 surface
styles, 3 corner-radius profiles, and optional custom brand hex colors.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator

SurfaceStyle = Literal["glass", "flat", "elevated", "bordered"]
CornerStyle = Literal["sharp", "balanced", "rounded"]
ThemeMode = Literal["dark", "light"]

THEME_CONFIG_REL_PATH = ".factory/theme.json"
THEME_CSS_REL_PATH = "frontend/assets/css/theme-preset.css"

_HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class ThemeConfig(BaseModel):
    """User-selected (or auto-inferred) visual theme & style configuration for a run."""

    preset: str = Field(
        default="auto",
        description="Preset ID (e.g. 'arctic-saas', 'warm-editorial') or 'auto'.",
    )
    surface_style: SurfaceStyle | None = None
    corner_style: CornerStyle | None = None
    primary_color: str | None = Field(default=None, description="Optional #RRGGBB override")
    accent_color: str | None = Field(default=None, description="Optional #RRGGBB override")

    @field_validator("primary_color", "accent_color", mode="before")
    @classmethod
    def _validate_hex(cls, v: object) -> str | None:
        if v is None:
            return None
        s = str(v).strip()
        if not s:
            return None
        if not _HEX_COLOR_RE.match(s):
            raise ValueError("Custom color must be a 6-digit hex code like #6366f1")
        return s.lower()


class ThemePresetInfo(BaseModel):
    """Serializable summary of a Theme Preset returned by GET /vault/themes."""

    id: str
    name: str
    tagline: str
    default_mode: ThemeMode
    best_for: str
    default_surface: SurfaceStyle
    default_corners: CornerStyle
    swatches: list[str]  # [bg, surface, primary, accent, text]


class _PresetDefinition(BaseModel):
    info: ThemePresetInfo
    font_sans: str
    font_display: str
    dark_tokens: dict[str, str]
    light_tokens: dict[str, str]
    keywords: list[str] = Field(default_factory=list)


_SANS_MODERN = 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
_SERIF_EDITORIAL = 'Georgia, Cambria, "Times New Roman", Times, serif'
_MONO_TECH = 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace'

_PRESETS: dict[str, _PresetDefinition] = {
    "nebula-glass": _PresetDefinition(
        info=ThemePresetInfo(
            id="nebula-glass",
            name="Nebula Glass",
            tagline="Midnight slate with violet & cyan glassmorphism",
            default_mode="dark",
            best_for="AI tools, developer platforms, modern SaaS",
            default_surface="glass",
            default_corners="balanced",
            swatches=["#0b0f19", "#1e293b", "#8b5cf6", "#06b6d4", "#f8fafc"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_SANS_MODERN,
        dark_tokens={
            "--bg": "#0b0f19",
            "--card-bg": "rgba(20, 26, 46, 0.72)",
            "--surface": "#1e293b",
            "--surface-hover": "#263347",
            "--glass-border": "rgba(255, 255, 255, 0.12)",
            "--border": "rgba(255, 255, 255, 0.12)",
            "--border-focus": "#a78bfa",
            "--primary": "#8b5cf6",
            "--primary-hover": "#a78bfa",
            "--accent": "#06b6d4",
            "--text": "#f8fafc",
            "--text-muted": "#cbd5e1",
            "--text-subtle": "#94a3b8",
        },
        light_tokens={
            "--bg": "#f8fafc",
            "--card-bg": "rgba(255, 255, 255, 0.86)",
            "--surface": "#ffffff",
            "--surface-hover": "#f1f5f9",
            "--glass-border": "rgba(15, 23, 42, 0.12)",
            "--border": "rgba(15, 23, 42, 0.14)",
            "--border-focus": "#6d28d9",
            "--primary": "#6d28d9",
            "--primary-hover": "#5b21b6",
            "--accent": "#0e7490",
            "--text": "#0f172a",
            "--text-muted": "#334155",
            "--text-subtle": "#475569",
        },
        keywords=["ai", "developer", "devops", "cloud", "space", "nebula", "dark"],
    ),
    "arctic-saas": _PresetDefinition(
        info=ThemePresetInfo(
            id="arctic-saas",
            name="Arctic SaaS",
            tagline="Crisp light slate with royal indigo & elevated cards",
            default_mode="light",
            best_for="B2B SaaS, productivity apps, clean dashboards",
            default_surface="elevated",
            default_corners="balanced",
            swatches=["#f8fafc", "#ffffff", "#4f46e5", "#0284c7", "#0f172a"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_SANS_MODERN,
        light_tokens={
            "--bg": "#f8fafc",
            "--card-bg": "#ffffff",
            "--surface": "#ffffff",
            "--surface-hover": "#f1f5f9",
            "--glass-border": "rgba(15, 23, 42, 0.09)",
            "--border": "#e2e8f0",
            "--border-focus": "#4f46e5",
            "--primary": "#4f46e5",
            "--primary-hover": "#4338ca",
            "--accent": "#0284c7",
            "--text": "#0f172a",
            "--text-muted": "#334155",
            "--text-subtle": "#64748b",
        },
        dark_tokens={
            "--bg": "#0f172a",
            "--card-bg": "rgba(30, 41, 59, 0.85)",
            "--surface": "#1e293b",
            "--surface-hover": "#334155",
            "--glass-border": "rgba(148, 163, 184, 0.16)",
            "--border": "rgba(148, 163, 184, 0.20)",
            "--border-focus": "#818cf8",
            "--primary": "#6366f1",
            "--primary-hover": "#818cf8",
            "--accent": "#38bdf8",
            "--text": "#f8fafc",
            "--text-muted": "#cbd5e1",
            "--text-subtle": "#94a3b8",
        },
        keywords=["saas", "crm", "analytics", "productivity", "invoice", "project", "clean", "light"],
    ),
    "warm-editorial": _PresetDefinition(
        info=ThemePresetInfo(
            id="warm-editorial",
            name="Warm Editorial",
            tagline="Warm ivory, espresso & terracotta with serif headings",
            default_mode="light",
            best_for="Restaurants, bakeries, coffee shops, magazines, luxury",
            default_surface="bordered",
            default_corners="balanced",
            swatches=["#faf7f2", "#ffffff", "#b45309", "#9f1239", "#1c1917"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_SERIF_EDITORIAL,
        light_tokens={
            "--bg": "#faf7f2",
            "--card-bg": "#ffffff",
            "--surface": "#f5efe6",
            "--surface-hover": "#ede4d6",
            "--glass-border": "rgba(28, 25, 23, 0.12)",
            "--border": "#e7dfd3",
            "--border-focus": "#b45309",
            "--primary": "#b45309",
            "--primary-hover": "#92400e",
            "--accent": "#9f1239",
            "--text": "#1c1917",
            "--text-muted": "#44403c",
            "--text-subtle": "#57534e",
        },
        dark_tokens={
            "--bg": "#1c1917",
            "--card-bg": "rgba(41, 37, 36, 0.88)",
            "--surface": "#292524",
            "--surface-hover": "#3a3532",
            "--glass-border": "rgba(250, 247, 242, 0.12)",
            "--border": "rgba(250, 247, 242, 0.14)",
            "--border-focus": "#f59e0b",
            "--primary": "#d97706",
            "--primary-hover": "#f59e0b",
            "--accent": "#fb7185",
            "--text": "#faf7f2",
            "--text-muted": "#d6d3d1",
            "--text-subtle": "#a8a29e",
        },
        keywords=["restaurant", "bakery", "coffee", "cafe", "food", "pizza", "hotel", "wine", "editorial", "magazine", "blog", "luxury"],
    ),
    "emerald-studio": _PresetDefinition(
        info=ThemePresetInfo(
            id="emerald-studio",
            name="Emerald Studio",
            tagline="Deep forest slate with crisp emerald & teal accents",
            default_mode="dark",
            best_for="Fintech, wellness, sustainability, outdoor, health",
            default_surface="glass",
            default_corners="rounded",
            swatches=["#061412", "#0f2924", "#10b981", "#14b8a6", "#ecfdf5"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_SANS_MODERN,
        dark_tokens={
            "--bg": "#061412",
            "--card-bg": "rgba(15, 41, 36, 0.78)",
            "--surface": "#0f2924",
            "--surface-hover": "#163832",
            "--glass-border": "rgba(167, 243, 208, 0.14)",
            "--border": "rgba(167, 243, 208, 0.16)",
            "--border-focus": "#34d399",
            "--primary": "#10b981",
            "--primary-hover": "#34d399",
            "--accent": "#14b8a6",
            "--text": "#ecfdf5",
            "--text-muted": "#a7f3d0",
            "--text-subtle": "#6ee7b7",
        },
        light_tokens={
            "--bg": "#f0fdf4",
            "--card-bg": "#ffffff",
            "--surface": "#ffffff",
            "--surface-hover": "#dcfce7",
            "--glass-border": "rgba(6, 78, 59, 0.12)",
            "--border": "#bbf7d0",
            "--border-focus": "#047857",
            "--primary": "#047857",
            "--primary-hover": "#065f46",
            "--accent": "#0f766e",
            "--text": "#052e16",
            "--text-muted": "#166534",
            "--text-subtle": "#15803d",
        },
        keywords=["fintech", "finance", "eco", "green", "nature", "wellness", "yoga", "plant", "garden", "sustainability", "emerald"],
    ),
    "sunset-coral": _PresetDefinition(
        info=ThemePresetInfo(
            id="sunset-coral",
            name="Sunset Coral",
            tagline="Warm charcoal with vibrant coral & amber energy",
            default_mode="dark",
            best_for="Creative agencies, fitness, e-commerce, events, music",
            default_surface="elevated",
            default_corners="rounded",
            swatches=["#141115", "#241e26", "#f43f5e", "#f59e0b", "#fff7ed"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_SANS_MODERN,
        dark_tokens={
            "--bg": "#141115",
            "--card-bg": "rgba(36, 30, 38, 0.84)",
            "--surface": "#241e26",
            "--surface-hover": "#322935",
            "--glass-border": "rgba(255, 247, 237, 0.12)",
            "--border": "rgba(255, 247, 237, 0.14)",
            "--border-focus": "#fb7185",
            "--primary": "#f43f5e",
            "--primary-hover": "#fb7185",
            "--accent": "#f59e0b",
            "--text": "#fff7ed",
            "--text-muted": "#fed7aa",
            "--text-subtle": "#cbd5e1",
        },
        light_tokens={
            "--bg": "#fff7ed",
            "--card-bg": "#ffffff",
            "--surface": "#ffffff",
            "--surface-hover": "#ffedd5",
            "--glass-border": "rgba(67, 20, 7, 0.10)",
            "--border": "#fed7aa",
            "--border-focus": "#be123c",
            "--primary": "#be123c",
            "--primary-hover": "#9f1239",
            "--accent": "#b45309",
            "--text": "#1c1917",
            "--text-muted": "#44403c",
            "--text-subtle": "#57534e",
        },
        keywords=["fitness", "gym", "agency", "creative", "event", "concert", "shop", "store", "ecommerce", "travel", "coral"],
    ),
    "ocean-enterprise": _PresetDefinition(
        info=ThemePresetInfo(
            id="ocean-enterprise",
            name="Ocean Enterprise",
            tagline="Authoritative navy & sky blue for trustworthy portals",
            default_mode="light",
            best_for="Healthcare, banking, legal, education, enterprise portals",
            default_surface="bordered",
            default_corners="sharp",
            swatches=["#f0f6fc", "#ffffff", "#1d4ed8", "#0369a1", "#0c1f3f"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_SANS_MODERN,
        light_tokens={
            "--bg": "#f0f6fc",
            "--card-bg": "#ffffff",
            "--surface": "#ffffff",
            "--surface-hover": "#e0ecf8",
            "--glass-border": "rgba(12, 31, 63, 0.12)",
            "--border": "#cbd5e1",
            "--border-focus": "#1d4ed8",
            "--primary": "#1d4ed8",
            "--primary-hover": "#1e40af",
            "--accent": "#0369a1",
            "--text": "#0c1f3f",
            "--text-muted": "#334155",
            "--text-subtle": "#475569",
        },
        dark_tokens={
            "--bg": "#081529",
            "--card-bg": "rgba(15, 34, 64, 0.86)",
            "--surface": "#0f2240",
            "--surface-hover": "#17315a",
            "--glass-border": "rgba(186, 230, 253, 0.15)",
            "--border": "rgba(186, 230, 253, 0.18)",
            "--border-focus": "#60a5fa",
            "--primary": "#3b82f6",
            "--primary-hover": "#60a5fa",
            "--accent": "#38bdf8",
            "--text": "#f0f9ff",
            "--text-muted": "#bae6fd",
            "--text-subtle": "#7dd3fc",
        },
        keywords=["healthcare", "medical", "clinic", "hospital", "bank", "banking", "legal", "law", "university", "school", "enterprise", "corporate"],
    ),
    "cyber-neon": _PresetDefinition(
        info=ThemePresetInfo(
            id="cyber-neon",
            name="Cyber Neon",
            tagline="Obsidian dark with synthwave magenta & electric cyan",
            default_mode="dark",
            best_for="Gaming, music, esports, streaming, Web3, creative tech",
            default_surface="glass",
            default_corners="sharp",
            swatches=["#07070d", "#141322", "#ec4899", "#00f0ff", "#f8fafc"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_MONO_TECH,
        dark_tokens={
            "--bg": "#07070d",
            "--card-bg": "rgba(20, 19, 34, 0.80)",
            "--surface": "#141322",
            "--surface-hover": "#1f1d35",
            "--glass-border": "rgba(0, 240, 255, 0.22)",
            "--border": "rgba(236, 72, 153, 0.24)",
            "--border-focus": "#00f0ff",
            "--primary": "#ec4899",
            "--primary-hover": "#f472b6",
            "--accent": "#00f0ff",
            "--text": "#f8fafc",
            "--text-muted": "#d8b4fe",
            "--text-subtle": "#94a3b8",
        },
        light_tokens={
            "--bg": "#fdf4ff",
            "--card-bg": "#ffffff",
            "--surface": "#ffffff",
            "--surface-hover": "#fae8ff",
            "--glass-border": "rgba(112, 26, 117, 0.14)",
            "--border": "#f0abfc",
            "--border-focus": "#be185d",
            "--primary": "#be185d",
            "--primary-hover": "#9d174d",
            "--accent": "#0e7490",
            "--text": "#1e1b4b",
            "--text-muted": "#4c1d95",
            "--text-subtle": "#6b21a8",
        },
        keywords=["game", "gaming", "esports", "cyber", "neon", "synthwave", "music", "dj", "stream", "arcade"],
    ),
    "minimal-mono": _PresetDefinition(
        info=ThemePresetInfo(
            id="minimal-mono",
            name="Minimal Mono",
            tagline="Swiss high-contrast black & white with crisp sharp geometry",
            default_mode="light",
            best_for="Architecture, fashion, photography, minimalist portfolios",
            default_surface="flat",
            default_corners="sharp",
            swatches=["#ffffff", "#f4f4f5", "#18181b", "#52525b", "#09090b"],
        ),
        font_sans=_SANS_MODERN,
        font_display=_SANS_MODERN,
        light_tokens={
            "--bg": "#ffffff",
            "--card-bg": "#fafafa",
            "--surface": "#f4f4f5",
            "--surface-hover": "#e4e4e7",
            "--glass-border": "rgba(9, 9, 11, 0.14)",
            "--border": "#d4d4d8",
            "--border-focus": "#18181b",
            "--primary": "#18181b",
            "--primary-hover": "#27272a",
            "--accent": "#3f3f46",
            "--text": "#09090b",
            "--text-muted": "#3f3f46",
            "--text-subtle": "#52525b",
        },
        dark_tokens={
            "--bg": "#09090b",
            "--card-bg": "#18181b",
            "--surface": "#18181b",
            "--surface-hover": "#27272a",
            "--glass-border": "rgba(250, 250, 250, 0.14)",
            "--border": "#27272a",
            "--border-focus": "#fafafa",
            "--primary": "#fafafa",
            "--primary-hover": "#e4e4e7",
            "--primary-fg": "#09090b",
            "--accent": "#a1a1aa",
            "--text": "#fafafa",
            "--text-muted": "#d4d4d8",
            "--text-subtle": "#a1a1aa",
        },
        keywords=["minimal", "minimalist", "architecture", "architect", "fashion", "photography", "photographer", "gallery", "portfolio", "monochrome", "swiss"],
    ),
}

_CORNER_MAPS: dict[CornerStyle, dict[str, str]] = {
    "sharp": {
        "--radius-xs": "2px",
        "--radius-sm": "4px",
        "--radius-md": "6px",
        "--radius-lg": "8px",
        "--radius-xl": "10px",
    },
    "balanced": {
        "--radius-xs": "4px",
        "--radius-sm": "8px",
        "--radius-md": "12px",
        "--radius-lg": "16px",
        "--radius-xl": "24px",
    },
    "rounded": {
        "--radius-xs": "8px",
        "--radius-sm": "14px",
        "--radius-md": "20px",
        "--radius-lg": "26px",
        "--radius-xl": "32px",
    },
}


def list_theme_presets() -> list[ThemePresetInfo]:
    """Return all curated theme presets for UI swatch pickers and API discovery."""
    return [p.info for p in _PRESETS.values()]


def infer_theme_preset_from_prompt(prompt: str) -> str:
    """Deterministically pick the best matching theme preset from the user's prompt."""
    p_low = prompt.lower()
    # Direct preset ID mention wins immediately
    for pid in _PRESETS:
        if pid in p_low or pid.replace("-", " ") in p_low:
            return pid

    best_id = "nebula-glass"
    best_hits = 0
    for pid, preset in _PRESETS.items():
        hits = sum(
            1
            for kw in preset.keywords
            if re.search(rf"\b{re.escape(kw)}\b", p_low)
        )
        if hits > best_hits:
            best_hits = hits
            best_id = pid
    return best_id


def save_run_theme_config(workspace_root: Path, config: ThemeConfig) -> Path:
    """Persist ``ThemeConfig`` into ``<workspace>/.factory/theme.json``."""
    dest = workspace_root / THEME_CONFIG_REL_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(config.model_dump_json(indent=2), encoding="utf-8")
    return dest


def load_run_theme_config(workspace_root: Path) -> ThemeConfig | None:
    """Load persisted ``ThemeConfig`` from ``<workspace>/.factory/theme.json`` if present."""
    src = workspace_root / THEME_CONFIG_REL_PATH
    if not src.is_file():
        return None
    try:
        return ThemeConfig.model_validate(json.loads(src.read_text(encoding="utf-8")))
    except Exception:
        return None


def _hex_to_rgb_triplet(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    return f"{int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}"


def render_theme_preset_css(config: ThemeConfig, *, prompt: str = "") -> tuple[str, ThemePresetInfo]:
    """Generate ``frontend/assets/css/theme-preset.css`` for the resolved preset & style options."""
    preset_id = (
        infer_theme_preset_from_prompt(prompt)
        if config.preset == "auto" or config.preset not in _PRESETS
        else config.preset
    )
    defn = _PRESETS[preset_id]
    surface: SurfaceStyle = config.surface_style or defn.info.default_surface
    corners: CornerStyle = config.corner_style or defn.info.default_corners

    dark = dict(defn.dark_tokens)
    light = dict(defn.light_tokens)

    if config.primary_color:
        dark["--primary"] = config.primary_color
        dark["--primary-hover"] = config.primary_color
        dark["--border-focus"] = config.primary_color
        light["--primary"] = config.primary_color
        light["--primary-hover"] = config.primary_color
        light["--border-focus"] = config.primary_color
    if config.accent_color:
        dark["--accent"] = config.accent_color
        light["--accent"] = config.accent_color

    root_tokens = light if defn.info.default_mode == "light" else dark
    accent_rgb = _hex_to_rgb_triplet(root_tokens["--accent"])

    def _fmt_block(tokens: dict[str, str], extra: dict[str, str] | None = None) -> str:
        merged = {**tokens, **(extra or {})}
        return "\n".join(f"  {k}: {v};" for k, v in merged.items())

    common_extras = {
        **_CORNER_MAPS[corners],
        "--font-sans": defn.font_sans,
        "--font-display": defn.font_display,
        "--gm-accent": root_tokens["--accent"],
        "--gm-accent-rgb": accent_rgb,
        "--gm-accent-secondary": root_tokens["--primary"],
    }

    surface_css = ""
    if surface == "flat":
        surface_css = (
            "\n/* Surface Style: Flat */\n"
            ".card, .bh-card, .pt-card, .fg-card, .md-dialog {\n"
            "  backdrop-filter: none !important;\n"
            "  -webkit-backdrop-filter: none !important;\n"
            "  box-shadow: none !important;\n"
            "  background-color: var(--surface) !important;\n"
            "}\n"
        )
    elif surface == "elevated":
        surface_css = (
            "\n/* Surface Style: Elevated */\n"
            ".card, .bh-card, .pt-card, .fg-card {\n"
            "  backdrop-filter: none !important;\n"
            "  -webkit-backdrop-filter: none !important;\n"
            "  box-shadow: var(--shadow-md) !important;\n"
            "}\n"
        )
    elif surface == "bordered":
        surface_css = (
            "\n/* Surface Style: Crisp Bordered */\n"
            ".card, .bh-card, .pt-card, .fg-card, .md-dialog {\n"
            "  backdrop-filter: none !important;\n"
            "  -webkit-backdrop-filter: none !important;\n"
            "  border-width: 1.5px !important;\n"
            "  border-color: var(--border) !important;\n"
            "}\n"
        )

    bg_override = (
        "\n/* Clean theme-consistent background, typography, buttons & equal-height grids */\n"
        "body {\n"
        "  background: var(--bg) !important;\n"
        "  color: var(--text);\n"
        "  font-family: var(--font-sans);\n"
        "}\n"
        "h1, h2, h3, .bh-headline, .pt-title, .fg-title {\n"
        "  font-family: var(--font-display);\n"
        "}\n"
        "a {\n"
        "  color: var(--primary);\n"
        "}\n"
        "a:hover {\n"
        "  color: var(--primary-hover);\n"
        "}\n"
        ".btn-primary {\n"
        "  background: var(--primary) !important;\n"
        "  border-color: var(--primary) !important;\n"
        "  color: var(--primary-fg, #ffffff) !important;\n"
        "  box-shadow: var(--shadow-sm) !important;\n"
        "}\n"
        ".btn-primary:hover {\n"
        "  background: var(--primary-hover) !important;\n"
        "  border-color: var(--primary-hover) !important;\n"
        "  box-shadow: var(--shadow-md) !important;\n"
        "}\n"
        ".btn-accent {\n"
        "  background: var(--accent) !important;\n"
        "  border-color: var(--accent) !important;\n"
        "  color: #ffffff !important;\n"
        "  box-shadow: var(--shadow-sm) !important;\n"
        "}\n"
        ".btn-secondary {\n"
        "  background: var(--surface) !important;\n"
        "  border: 1px solid var(--border) !important;\n"
        "  color: var(--text) !important;\n"
        "}\n"
        ".btn-secondary:hover {\n"
        "  background: var(--surface-hover) !important;\n"
        "  border-color: var(--border-focus) !important;\n"
        "}\n"
        ".grid, .grid-2, .grid-3 {\n"
        "  align-items: stretch;\n"
        "}\n"
        ".grid > .card, .grid-2 > .card, .grid-3 > .card {\n"
        "  height: 100%;\n"
        "  display: flex;\n"
        "  flex-direction: column;\n"
        "  min-width: 0;\n"
        "  overflow-wrap: break-word;\n"
        "}\n"
        "/* Signature card hover glow & overflow protection across all themes */\n"
        ".card, .bh-card, .pt-card, .fg-card, .sm-item, .pat-member-card, .pat-value-card, .pch-channel-card {\n"
        "  min-width: 0;\n"
        "  overflow: hidden;\n"
        "  transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;\n"
        "}\n"
        ".card:hover, .bh-card:hover, .pt-card:hover, .fg-card:hover, .sm-item:hover, .pat-member-card:hover, .pat-value-card:hover, .pch-channel-card:hover {\n"
        "  transform: translateY(-3px);\n"
        "  border-color: color-mix(in srgb, var(--primary) 55%, var(--border)) !important;\n"
        "  box-shadow: 0 12px 28px -8px color-mix(in srgb, var(--primary) 26%, transparent), var(--shadow-md) !important;\n"
        "}\n"
        "/* Defensive SVG icon sizing: prevent bare <svg> elements from expanding to 300x150px */\n"
        ".ts-btn svg, .pld-print-btn svg, .shf-social-btn svg, .cc-close-btn svg, .bh-card-icon svg, .pch-copy-btn svg, .psf-recovery-icon svg, button svg {\n"
        "  width: 18px;\n"
        "  height: 18px;\n"
        "  max-width: 24px;\n"
        "  max-height: 24px;\n"
        "  flex-shrink: 0;\n"
        "}\n"
        "/* Defensive legal document container spacing so panels never sit flush at screen edge */\n"
        ".pld-docs-container, .pld-content-section > .pld-container {\n"
        "  max-width: 72rem;\n"
        "  margin-inline: auto;\n"
        "  padding: 2rem 1.5rem 4rem;\n"
        "}\n"
        ".pld-doc-panel {\n"
        "  background: var(--card-bg, var(--surface));\n"
        "  border: 1px solid var(--border);\n"
        "  border-radius: var(--radius-card, 14px);\n"
        "  padding: 2rem 2.25rem;\n"
        "  line-height: 1.75;\n"
        "  width: 100%;\n"
        "  max-width: none;\n"
        "}\n"
        "/* Remove redundant 'On this document' sidebar box and span legal card full width */\n"
        ".pld-sidebar, .pld-toc-box, [data-pld-sidebar] {\n"
        "  display: none !important;\n"
        "}\n"
        ".pld-layout {\n"
        "  grid-template-columns: minmax(0, 1fr) !important;\n"
        "}\n"
        "/* Never show orphan lightbox dialog controls outside an open <dialog> */\n"
        ".lc-carousel > .lc-dialog-viewport, .lc-carousel > .lc-dialog-caption {\n"
        "  display: none !important;\n"
        "}\n"
        "/* Keep embedded maps cleanly framed inside rounded cards, never sprawling full-bleed */\n"
        "iframe[src*=\"openstreetmap\"], iframe[src*=\"maps\"] {\n"
        "  display: block;\n"
        "  width: 100%;\n"
        "  max-width: 100%;\n"
        "  min-height: 320px;\n"
        "  border: 1px solid var(--border);\n"
        "  border-radius: var(--radius-card, 14px);\n"
        "  box-shadow: var(--shadow-sm);\n"
        "}\n"
        "/* ==========================================================================\n"
        "   STRICT MODERN DESIGN LAWS: Unified 1200px Grid, Card Containment & Stretch\n"
        "   ========================================================================== */\n"
        ".shf-container, .bh-container, .sm-container, .fg-container, .lc-container,\n"
        ".lh-container, .faq-container, .cf-container, .pat-container, .pch-container,\n"
        ".pld-container, .pld-docs-container, .psf-container, .ct-container, .container {\n"
        "  max-width: 1200px !important;\n"
        "  width: 100%;\n"
        "  margin-inline: auto !important;\n"
        "  padding-inline: clamp(1.25rem, 4vw, 2.5rem);\n"
        "  box-sizing: border-box;\n"
        "}\n"
        "/* Equal-height stretched rows across all multi-column grids (Location+Map, Team, Contact, Bento) */\n"
        "*, *::before, *::after {\n"
        "  box-sizing: border-box;\n"
        "}\n"
        ".lh-grid, .pch-grid, .pat-team-grid, .pat-values-grid, .pat-story-grid, .fg-grid {\n"
        "  align-items: stretch !important;\n"
        "}\n"
        ".pat-team-grid {\n"
        "  display: grid;\n"
        "  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));\n"
        "  gap: 1.5rem;\n"
        "}\n"
        ".lh-card, .lh-map-card, .lh-map-facade {\n"
        "  height: 100%;\n"
        "  display: flex;\n"
        "  flex-direction: column;\n"
        "  box-sizing: border-box;\n"
        "}\n"
        ".lh-map-facade {\n"
        "  flex: 1 1 auto;\n"
        "  justify-content: center;\n"
        "}\n"
        "/* Card-first containment for Team / About profiles so members never float unboxed or overlap */\n"
        ".pat-member-card, .pat-member, .team-card, .team-member {\n"
        "  background: var(--card-bg, var(--surface));\n"
        "  border: 1px solid var(--border);\n"
        "  border-radius: var(--radius-card, 14px);\n"
        "  padding: 1.5rem;\n"
        "  height: 100%;\n"
        "  box-sizing: border-box;\n"
        "  display: flex;\n"
        "  flex-direction: column;\n"
        "  gap: 0.75rem;\n"
        "  min-width: 0;\n"
        "  overflow: hidden;\n"
        "  box-shadow: var(--shadow-sm);\n"
        "}\n"
        ".pat-member-card img, .pat-member img, .team-card img, .team-member img {\n"
        "  width: 100%;\n"
        "  aspect-ratio: 4 / 3;\n"
        "  object-fit: cover;\n"
        "  border-radius: calc(var(--radius-card, 14px) - 4px);\n"
        "  background: var(--surface-hover, var(--surface));\n"
        "}\n"
    )

    css = (
        f"/* ==========================================================================\n"
        f"   Active Theme Preset: {defn.info.name} ({defn.info.id})\n"
        f"   Default Mode: {defn.info.default_mode} | Surface: {surface} | Corners: {corners}\n"
        f"   Load AFTER styles.css and theme-switcher.css.\n"
        f"   ========================================================================== */\n\n"
        f":root {{\n"
        f"  color-scheme: {defn.info.default_mode};\n"
        f"{_fmt_block(root_tokens, common_extras)}\n"
        f"}}\n\n"
        f'[data-theme="dark"] {{\n'
        f"  color-scheme: dark;\n"
        f"{_fmt_block(dark)}\n"
        f"}}\n\n"
        f'[data-theme="light"] {{\n'
        f"  color-scheme: light;\n"
        f"{_fmt_block(light)}\n"
        f"}}\n"
        f"{bg_override}"
        f"{surface_css}"
    )
    return css, defn.info


def inject_theme_preset(
    workspace_root: Path,
    config: ThemeConfig,
    *,
    prompt: str = "",
) -> tuple[Path, ThemePresetInfo, str]:
    """Write ``theme-preset.css``, sync ``ui-theme-switcher`` default mode, and return manifest note."""
    css, info = render_theme_preset_css(config, prompt=prompt)
    dest = workspace_root / THEME_CSS_REL_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(css, encoding="utf-8")

    # Sync default theme in Batch 1 ui-theme-switcher scripts if present in workspace
    for js_rel, pattern, repl in (
        (
            "frontend/assets/js/theme-init.js",
            r"var DEFAULT_THEME = '[^']+';",
            f"var DEFAULT_THEME = '{info.default_mode}';",
        ),
        (
            "frontend/assets/js/theme-switcher.js",
            r"defaultTheme: '[^']+'",
            f"defaultTheme: '{info.default_mode}'",
        ),
    ):
        js_path = workspace_root / js_rel
        if js_path.is_file():
            content = js_path.read_text(encoding="utf-8")
            updated = re.sub(pattern, repl, content, count=1)
            if updated != content:
                js_path.write_text(updated, encoding="utf-8")

    surface = config.surface_style or info.default_surface
    corners = config.corner_style or info.default_corners
    manifest_section = (
        "\n## Active Theme & Style Preset\n"
        f"- **Selected Preset:** `{info.id}` ({info.name} — {info.tagline})\n"
        f"- **Default Mode / Surface / Corners:** `{info.default_mode}` | `{surface}` | `{corners}`\n"
        f"- **Injected Override Stylesheet:** `{THEME_CSS_REL_PATH}`\n"
        "- **HTML Load Order (REQUIRED):** Link `assets/css/theme-preset.css` **after** "
        "`css/styles.css` and `assets/css/theme-switcher.css` so all components adopt this brand identity.\n"
    )
    return dest, info, manifest_section
