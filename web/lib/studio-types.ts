/**
 * Project Studio TypeScript contracts (1:1 snake_case mirror of src/factory/schemas/studio.py).
 */

export const STUDIO_SCHEMA_VERSION = 1 as const;

export type FieldValue<T> =
  | { mode: "auto"; value: T; source: "default" | "ai" }
  | { mode: "locked"; value: T; source: "user" };

export const autoVal = <T>(
  value: T,
  source: "default" | "ai" = "default"
): FieldValue<T> => ({ mode: "auto", value, source });

export const lockedVal = <T>(value: T): FieldValue<T> => ({
  mode: "locked",
  value,
  source: "user",
});

export type DomainId =
  | "restaurant"
  | "travel"
  | "fitness"
  | "saas"
  | "portfolio"
  | "local_service"
  | "ecommerce"
  | "event"
  | "education"
  | "custom";
export type SiteSize = "single" | "standard" | "extended";
export type Tone = "editorial" | "playful" | "luxury" | "minimal" | "corporate";
export type NavStyle = "topbar_drawer" | "hamburger_only" | "centered_split";
export type ThemeSwitcher = "three_state" | "two_state" | "disabled";
export type ContainerWidth = "standard_1200" | "editorial_1080" | "wide_1360";
export type CardStyle = "glass" | "elevated" | "outlined_flat";
export type CornerRadius = "sharp" | "rounded" | "pill";
export type BentoLayout = "balanced" | "feature_left" | "feature_top";
export type GalleryStyle = "carousel_lightbox" | "masonry_lightbox" | "captioned_priced" | "none";
export type FooterLayout = "four_col" | "three_col" | "minimal_row";
export type SocialNetwork = "instagram" | "facebook" | "x" | "linkedin" | "youtube" | "github" | "tiktok";
export type LegalLinkId = "privacy" | "terms" | "cookie_settings" | "disclaimer" | "allergen";
export type ThemePresetId =
  | "nebula-glass"
  | "arctic-saas"
  | "emerald-studio"
  | "warm-editorial"
  | "sunset-coral"
  | "ocean-enterprise"
  | "cyber-neon"
  | "minimal-mono";
export type ColorMode = "dark" | "light" | "system";
export type Typography = "modern_sans" | "editorial_serif_sans" | "geometric_display";
export type PhotoMode = "auto_download" | "placeholders";

export type SectionId =
  | "hero_bento"
  | "intro"
  | "stats"
  | "feature_cards"
  | "service_menu"
  | "filterable_grid"
  | "comparison_table"
  | "timeline"
  | "gallery"
  | "team_cards"
  | "testimonials"
  | "countdown_waitlist"
  | "faq"
  | "article_toc"
  | "contact_form"
  | "cta_band"
  | "location_hours";

export type DomainFieldValue =
  | string
  | number
  | boolean
  | string[]
  | Record<string, string | number | string[]>[];

export interface DomainSelection {
  id: FieldValue<DomainId>;
  confidence: number | null;
}

export interface DomainModule {
  selection: DomainSelection;
  extras: Record<string, FieldValue<DomainFieldValue>>;
}

export interface IdentityModule {
  brand_name: FieldValue<string>;
  tagline: FieldValue<string>;
  audience: FieldValue<string>;
  locale: FieldValue<string>;
  tone: FieldValue<Tone>;
  site_size: FieldValue<SiteSize>;
}

export interface HeaderCta {
  enabled: boolean;
  label: string;
  target_page_id: string;
  target_section: SectionId | null;
}

export interface HeaderModule {
  nav_style: FieldValue<NavStyle>;
  sticky_glass: FieldValue<boolean>;
  cta: FieldValue<HeaderCta>;
  theme_switcher: FieldValue<ThemeSwitcher>;
  back_to_home: FieldValue<boolean>;
}

export interface PagePlanItem {
  id: string;
  kind: "standard" | "custom";
  slug: string;
  title: FieldValue<string>;
  purpose: string;
  enabled: FieldValue<boolean>;
  sections: FieldValue<SectionId[]>;
}

export interface PagesModule {
  items: PagePlanItem[];
}

export interface KpiMetric {
  label: string;
  value: string;
}

export interface KpiCards {
  enabled: boolean;
  metrics: KpiMetric[];
}

export interface LayoutModule {
  container_width: FieldValue<ContainerWidth>;
  card_style: FieldValue<CardStyle>;
  corner_radius: FieldValue<CornerRadius>;
  hover_glow: FieldValue<boolean>;
  kpi_cards: FieldValue<KpiCards>;
  bento_layout: FieldValue<BentoLayout>;
  gallery_style: FieldValue<GalleryStyle>;
}

export interface FooterLink {
  label: string;
  target: string;
}

export interface FooterColumn {
  heading: string;
  links: FooterLink[];
}

export interface NewsletterConfig {
  enabled: boolean;
  heading: string;
  placeholder: string;
}

export interface SocialLink {
  network: SocialNetwork;
  handle_or_url: string;
}

export interface FooterModule {
  layout: FieldValue<FooterLayout>;
  bio: FieldValue<string>;
  address: FieldValue<string>;
  phone: FieldValue<string>;
  email: FieldValue<string>;
  hours_summary: FieldValue<string>;
  link_columns: FieldValue<FooterColumn[]>;
  newsletter: FieldValue<NewsletterConfig>;
  social: FieldValue<SocialLink[]>;
  legal_links: FieldValue<LegalLinkId[]>;
}

export interface ThemeModule {
  preset: FieldValue<ThemePresetId>;
  color_mode: FieldValue<ColorMode>;
  typography: FieldValue<Typography>;
  photo_mode: FieldValue<PhotoMode>;
  cookie_banner: FieldValue<boolean>;
  seo_og: FieldValue<boolean>;
}

export interface ClarificationState {
  delegated_paths: string[];
  answers: Record<string, string>;
}

export interface WebsiteStudioConfig {
  schema_version: typeof STUDIO_SCHEMA_VERSION;
  domain: DomainModule;
  identity: IdentityModule;
  header: HeaderModule;
  pages: PagesModule;
  layout: LayoutModule;
  footer: FooterModule;
  theme: ThemeModule;
  clarifications: ClarificationState;
}

export type IssueSeverity = "block" | "repair" | "info";

export interface StudioIssue {
  code: string;
  severity: IssueSeverity;
  path: string;
  message: string;
}

export interface VaultDirective {
  slug: string;
  page: string | null;
  params: Record<string, string | number | boolean | string[]>;
}

export interface VaultSelection {
  slugs: string[];
  embedded: Record<string, string[]>;
  directives: VaultDirective[];
}

export interface ResolvedPage {
  id: string;
  file: string;
  title: string;
  sections: SectionId[];
}

export interface CompiledBrief {
  markdown: string;
  page_plan: ResolvedPage[];
  vault: VaultSelection;
  issues: StudioIssue[];
  token_estimate: number;
}

export interface StudioAnalysis {
  config: WebsiteStudioConfig;
  issues: StudioIssue[];
  answered_question_keys: string[];
  studio_credit_by_dim: Record<string, number>;
  studio_total_credit: number;
}

export interface FullstackUpgradeMeta {
  recommended_entities: string[];
  recommended_endpoints: string[];
  auth_mode_suggestion: "none" | "admin_only" | "builtin";
  upgrade_notes: string;
}

export interface RegistryFieldDef {
  key: string;
  label: string;
  control: "toggle" | "select" | "segmented" | "chips" | "number" | "text" | "textarea" | "tags";
  options?: string[];
  min?: number;
  max?: number;
  default: DomainFieldValue;
  default_by_locale?: Record<string, DomainFieldValue>;
  brief?: string;
  implies?: Array<{
    when: unknown;
    ensure_pages?: string[];
    add_sections?: Array<{ page: string; section: SectionId; fallback_page?: string }>;
    set?: Record<string, unknown>;
    add_legal_links?: LegalLinkId[];
    vault_slugs?: string[];
  }>;
}
