"""Project Studio contracts (schema_version 1). Wire format is snake_case (matches TS)."""

from __future__ import annotations

from typing import Any, Generic, Literal, Self, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

STUDIO_SCHEMA_VERSION = 1
T = TypeVar("T")

DomainId = Literal[
    "restaurant",
    "travel",
    "fitness",
    "saas",
    "portfolio",
    "local_service",
    "ecommerce",
    "event",
    "education",
    "custom",
]
Tone = Literal["editorial", "playful", "luxury", "minimal", "corporate"]
SiteSize = Literal["single", "standard", "extended"]
NavStyle = Literal["topbar_drawer", "hamburger_only", "centered_split"]
ThemeSwitcher = Literal["three_state", "two_state", "disabled"]
StandardPageId = Literal[
    "home",
    "about",
    "contact",
    "legal",
    "not_found",
    "offerings",
    "gallery",
    "pricing",
    "articles",
    "team",
    "faq",
]
SectionId = Literal[
    "hero_bento",
    "intro",
    "stats",
    "feature_cards",
    "service_menu",
    "filterable_grid",
    "comparison_table",
    "timeline",
    "gallery",
    "team_cards",
    "testimonials",
    "countdown_waitlist",
    "faq",
    "article_toc",
    "contact_form",
    "cta_band",
    "location_hours",
]
ContainerWidth = Literal["standard_1200", "editorial_1080", "wide_1360"]
CardStyle = Literal["glass", "elevated", "outlined_flat"]
CornerRadius = Literal["rounded", "sharp", "pill"]
BentoLayout = Literal["balanced", "feature_left", "feature_top"]
GalleryStyle = Literal["carousel_lightbox", "masonry_lightbox", "captioned_priced", "none"]
FooterLayout = Literal["four_col", "three_col", "minimal_row"]
SocialNetwork = Literal["instagram", "facebook", "x", "linkedin", "youtube", "github", "tiktok"]
LegalLinkId = Literal["privacy", "terms", "cookie_settings", "disclaimer", "allergen"]
ThemePresetId = Literal[
    "nebula-glass",
    "arctic-saas",
    "emerald-studio",
    "warm-editorial",
    "sunset-coral",
    "ocean-enterprise",
    "cyber-neon",
    "minimal-mono",
]
ColorMode = Literal["dark", "light", "system"]
Typography = Literal["modern_sans", "editorial_serif_sans", "geometric_display"]
PhotoMode = Literal["auto_download", "placeholders"]
IssueSeverity = Literal["repair", "block", "info"]

DomainFieldValue = (
    str | int | float | bool | list[str] | list[dict[str, str | int | float | list[str]]]
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FieldValue(_Strict, Generic[T]):  # noqa: UP046
    mode: Literal["auto", "locked"] = "auto"
    value: T
    source: Literal["default", "ai", "user"] = "default"

    @model_validator(mode="before")
    @classmethod
    def _infer_user_source(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("mode") == "locked" and "source" not in data:
            return {**data, "source": "user"}
        return data

    @model_validator(mode="after")
    def _locked_iff_user(self) -> Self:
        if (self.mode == "locked") != (self.source == "user"):
            raise ValueError("mode='locked' requires source='user', and only then")
        return self


def auto_val(value: Any, source: Literal["default", "ai"] = "default") -> dict[str, Any]:
    return {"mode": "auto", "value": value, "source": source}


def locked_val(value: Any) -> dict[str, Any]:
    return {"mode": "locked", "value": value, "source": "user"}


class DomainSelection(_Strict):
    id: FieldValue[DomainId]
    confidence: float | None = Field(default=None, ge=0, le=1)


class DomainModule(_Strict):
    selection: DomainSelection
    extras: dict[str, FieldValue[DomainFieldValue]] = Field(default_factory=dict)


class IdentityModule(_Strict):
    brand_name: FieldValue[str]
    tagline: FieldValue[str]
    audience: FieldValue[str]
    locale: FieldValue[str]
    tone: FieldValue[Tone]
    site_size: FieldValue[SiteSize]


class HeaderCta(_Strict):
    enabled: bool
    label: str
    target_page_id: str
    target_section: SectionId | None = None


class HeaderModule(_Strict):
    nav_style: FieldValue[NavStyle]
    sticky_glass: FieldValue[bool]
    cta: FieldValue[HeaderCta]
    theme_switcher: FieldValue[ThemeSwitcher]
    back_to_home: FieldValue[bool]


class PagePlanItem(_Strict):
    id: str
    kind: Literal["standard", "custom"]
    slug: str
    title: FieldValue[str]
    purpose: str = ""
    enabled: FieldValue[bool]
    sections: FieldValue[list[SectionId]]


class PagesModule(_Strict):
    items: list[PagePlanItem]

    @model_validator(mode="after")
    def _unique_ids(self) -> Self:
        ids = [p.id for p in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate page ids")
        return self


class KpiMetric(_Strict):
    label: str
    value: str


class KpiCards(_Strict):
    enabled: bool
    metrics: list[KpiMetric] = Field(default_factory=list)


class LayoutModule(_Strict):
    container_width: FieldValue[ContainerWidth]
    card_style: FieldValue[CardStyle]
    corner_radius: FieldValue[CornerRadius]
    hover_glow: FieldValue[bool]
    kpi_cards: FieldValue[KpiCards]
    bento_layout: FieldValue[BentoLayout]
    gallery_style: FieldValue[GalleryStyle]


class FooterLink(_Strict):
    label: str
    target: str


class FooterColumn(_Strict):
    heading: str
    links: list[FooterLink]


class NewsletterConfig(_Strict):
    enabled: bool
    heading: str = ""
    placeholder: str = ""


class SocialLink(_Strict):
    network: SocialNetwork
    handle_or_url: str = ""


class FooterModule(_Strict):
    layout: FieldValue[FooterLayout]
    bio: FieldValue[str]
    address: FieldValue[str]
    phone: FieldValue[str]
    email: FieldValue[str]
    hours_summary: FieldValue[str]
    link_columns: FieldValue[list[FooterColumn]]
    newsletter: FieldValue[NewsletterConfig]
    social: FieldValue[list[SocialLink]]
    legal_links: FieldValue[list[LegalLinkId]]


class ThemeModule(_Strict):
    preset: FieldValue[ThemePresetId]
    color_mode: FieldValue[ColorMode]
    typography: FieldValue[Typography]
    photo_mode: FieldValue[PhotoMode]
    cookie_banner: FieldValue[bool]
    seo_og: FieldValue[bool]


class ClarificationState(_Strict):
    delegated_paths: list[str] = Field(default_factory=list)
    answers: dict[str, str] = Field(default_factory=dict)


class WebsiteStudioConfig(_Strict):
    schema_version: Literal[1] = 1
    domain: DomainModule
    identity: IdentityModule
    header: HeaderModule
    pages: PagesModule
    layout: LayoutModule
    footer: FooterModule
    theme: ThemeModule
    clarifications: ClarificationState = Field(default_factory=ClarificationState)


class StudioIssue(_Strict):
    code: str
    severity: IssueSeverity
    path: str
    message: str


class VaultDirective(_Strict):
    slug: str
    page: str | None = None
    params: dict[str, str | int | float | bool | list[str]] = Field(default_factory=dict)


class VaultSelection(_Strict):
    slugs: list[str] = Field(default_factory=list)
    embedded: dict[str, list[str]] = Field(default_factory=dict)
    directives: list[VaultDirective] = Field(default_factory=list)


class ResolvedPage(_Strict):
    id: str
    file: str
    title: str
    sections: list[SectionId] = Field(default_factory=list)


class CompiledBrief(_Strict):
    markdown: str
    page_plan: list[ResolvedPage] = Field(default_factory=list)
    vault: VaultSelection = Field(default_factory=VaultSelection)
    issues: list[StudioIssue] = Field(default_factory=list)
    token_estimate: int = 0


class StudioAnalysis(_Strict):
    """Additive response field on /runs/analyze: config echoed with AI suggestions & credit."""

    config: WebsiteStudioConfig
    issues: list[StudioIssue] = Field(default_factory=list)
    answered_question_keys: list[str] = Field(default_factory=list)
    studio_credit_by_dim: dict[str, int] = Field(default_factory=dict)
    studio_total_credit: int = 0
