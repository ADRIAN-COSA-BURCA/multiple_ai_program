/**
 * Project Studio TypeScript engine: defaults, domain detection, resolver, Vault selector,
 * deterministic brief compiler, and readiness estimator (mirrors src/factory/studio/engine.py).
 */

import registryData from "./studio-registry.json";
import {
  CompiledBrief,
  DomainFieldValue,
  DomainId,
  FieldValue,
  LegalLinkId,
  PagePlanItem,
  RegistryFieldDef,
  ResolvedPage,
  SectionId,
  SiteSize,
  STUDIO_SCHEMA_VERSION,
  StudioIssue,
  VaultDirective,
  VaultSelection,
  WebsiteStudioConfig,
  autoVal,
} from "./studio-types";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const STUDIO_REGISTRY: any = registryData;

const SUPPORT_PAGE_IDS = new Set(["legal", "not_found"]);
const MAX_TOTAL_FILES = 12;
const RESERVED_SLUGS = new Set([
  "index",
  "404",
  "legal",
  "assets",
  "api",
  "partials",
]);

function clone<T>(v: T): T {
  return JSON.parse(JSON.stringify(v)) as T;
}

export function getDomainDef(domainId: DomainId) {
  return STUDIO_REGISTRY.domains[domainId] || STUDIO_REGISTRY.domains.custom;
}

export function getDomainFields(domainId: DomainId): RegistryFieldDef[] {
  return (getDomainDef(domainId)?.fields ?? []) as RegistryFieldDef[];
}

export function getSectionCatalog(): Record<
  SectionId,
  { vault_slug: string | null; rank: number; allowed_pages: string[] }
> {
  return STUDIO_REGISTRY.section_catalog;
}

export function detectDomainFromPrompt(prompt: string): {
  id: DomainId;
  confidence: number;
} {
  const text = (prompt || "").toLowerCase();
  if (!text.trim()) return { id: "custom", confidence: 0 };

  let bestId: DomainId = "custom";
  let bestScore = 0;

  const domainIds = (Object.keys(STUDIO_REGISTRY.domains) as DomainId[]).filter(
    (id) => id !== "custom"
  );
  for (const domId of domainIds) {
    const det = STUDIO_REGISTRY.domains[domId]?.detect;
    if (!det) continue;
    let score = 0;
    for (const kw of det.strong as string[]) {
      if (text.includes(kw.toLowerCase())) score += 2;
    }
    for (const kw of det.weak as string[]) {
      if (text.includes(kw.toLowerCase())) score += 1;
    }
    for (const kw of det.negative as string[]) {
      if (text.includes(kw.toLowerCase())) score -= 3;
    }
    if (score > bestScore) {
      bestScore = score;
      bestId = domId;
    }
  }

  if (bestScore < 3) return { id: "custom", confidence: 0 };
  const confidence = Math.min(0.95, 0.55 + bestScore * 0.08);
  return { id: bestId, confidence: Math.round(confidence * 100) / 100 };
}

export function buildDefaultConfig(
  domainId: DomainId = "custom",
  locale = "en-GB"
): WebsiteStudioConfig {
  const dom = getDomainDef(domainId);
  const defs = dom.defaults;
  const enabledSet = new Set<string>(
    defs.enabled_pages || ["home", "about", "contact", "legal", "not_found"]
  );
  const pageTitles: Record<string, string> = defs.page_titles || {};
  const pageSlugs: Record<string, string> = defs.page_slugs || {};
  const pageSections: Record<string, SectionId[]> = defs.page_sections || {};

  const items: PagePlanItem[] = (
    STUDIO_REGISTRY.standard_pages as Array<{
      id: string;
      slug: string;
      default_title: string;
    }>
  ).map((sp) => ({
    id: sp.id,
    kind: "standard",
    slug: pageSlugs[sp.id] ?? sp.slug,
    title: autoVal(pageTitles[sp.id] ?? sp.default_title),
    purpose: "",
    enabled: autoVal(enabledSet.has(sp.id)),
    sections: autoVal(clone(pageSections[sp.id] ?? [])),
  }));

  const extras: Record<string, FieldValue<DomainFieldValue>> = {};
  for (const fdef of getDomainFields(domainId)) {
    let val = fdef.default;
    if (fdef.default_by_locale) {
      if (locale in fdef.default_by_locale) {
        val = fdef.default_by_locale[locale];
      } else if (locale.split("-")[0] in fdef.default_by_locale) {
        val = fdef.default_by_locale[locale.split("-")[0]];
      }
    }
    extras[fdef.key] = autoVal(clone(val));
  }

  const ctaDef = defs.header_cta || {
    enabled: false,
    label: "Get in touch",
    target_page_id: "contact",
    target_section: "contact_form",
  };

  return {
    schema_version: STUDIO_SCHEMA_VERSION,
    domain: {
      selection: {
        id: autoVal(domainId),
        confidence: null,
      },
      extras,
    },
    identity: {
      brand_name: autoVal(""),
      tagline: autoVal(""),
      audience: autoVal(""),
      locale: autoVal(locale),
      tone: autoVal(defs.tone || "editorial"),
      site_size: autoVal(defs.site_size || "standard"),
    },
    header: {
      nav_style: autoVal("topbar_drawer"),
      sticky_glass: autoVal(true),
      cta: autoVal(clone(ctaDef)),
      theme_switcher: autoVal("three_state"),
      back_to_home: autoVal(true),
    },
    pages: { items },
    layout: {
      container_width: autoVal("standard_1200"),
      card_style: autoVal("glass"),
      corner_radius: autoVal("rounded"),
      hover_glow: autoVal(true),
      kpi_cards: autoVal({ enabled: false, metrics: [] }),
      bento_layout: autoVal("balanced"),
      gallery_style: autoVal(defs.gallery_style || "carousel_lightbox"),
    },
    footer: {
      layout: autoVal(defs.footer_layout || "four_col"),
      bio: autoVal(""),
      address: autoVal(""),
      phone: autoVal(""),
      email: autoVal(""),
      hours_summary: autoVal(""),
      link_columns: autoVal([]),
      newsletter: autoVal({
        enabled: false,
        heading: "Stay updated",
        placeholder: "you@example.com",
      }),
      social: autoVal([]),
      legal_links: autoVal(clone((defs.legal_links || ["privacy", "terms"]) as LegalLinkId[])),
    },
    theme: {
      preset: autoVal(defs.preset || "nebula-glass"),
      color_mode: autoVal("dark"),
      typography: autoVal("modern_sans"),
      photo_mode: autoVal("auto_download"),
      cookie_banner: autoVal(true),
      seo_og: autoVal(true),
    },
    clarifications: {
      delegated_paths: [],
      answers: {},
    },
  };
}

function whenMatches(when: unknown, val: unknown): boolean {
  if (typeof when === "boolean") return Boolean(val) === when;
  if (when && typeof when === "object") {
    const w = when as Record<string, unknown>;
    if ("equals" in w) return val === w.equals;
    if ("not_equals" in w) return val !== w.not_equals;
    if ("in" in w && Array.isArray(w.in)) return w.in.includes(val);
    if ("non_empty" in w) return Boolean(Array.isArray(val) ? val.length : val) === Boolean(w.non_empty);
  }
  return false;
}

export function sectionAllowedOnPage(
  sec: SectionId,
  pageId: string,
  kind: "standard" | "custom"
): boolean {
  const catalog = getSectionCatalog();
  const entry = catalog[sec];
  if (!entry) return false;
  const allowed = entry.allowed_pages;
  if (allowed.includes("any")) return true;
  if (allowed.includes("any_except_support")) return !SUPPORT_PAGE_IDS.has(pageId);
  if (kind === "custom") return allowed.includes("custom");
  return allowed.includes(pageId);
}

function siteSizeBand(contentCount: number): SiteSize {
  if (contentCount <= 1) return "single";
  if (contentCount <= 5) return "standard";
  return "extended";
}

export function resolveStudioConfig(config: WebsiteStudioConfig): {
  resolved: WebsiteStudioConfig;
  issues: StudioIssue[];
} {
  const c = clone(config);
  const issues: StudioIssue[] = [];
  const domId = c.domain.selection.id.value;
  const domDef = getDomainDef(domId);
  const catalog = getSectionCatalog();

  const pagesById = new Map<string, PagePlanItem>();
  for (const p of c.pages.items) pagesById.set(p.id, p);

  // G05 & G02: Domain gating
  const validExtraKeys = new Set(getDomainFields(domId).map((f) => f.key));
  for (const k of Object.keys(c.domain.extras)) {
    if (!validExtraKeys.has(k)) {
      delete c.domain.extras[k];
      if (k === "allergen_notice") {
        issues.push({
          code: "G02",
          severity: "repair",
          path: "domain.extras.allergen_notice",
          message: "Allergen items were removed because this isn't a restaurant site.",
        });
      }
    }
  }
  if (domId !== "restaurant" && c.footer.legal_links.value.includes("allergen")) {
    c.footer.legal_links.value = c.footer.legal_links.value.filter((x) => x !== "allergen");
    issues.push({
      code: "G02",
      severity: "repair",
      path: "footer.legal_links",
      message: "Allergen items were removed because this isn't a restaurant site.",
    });
  }

  // Domain implications
  for (const fdef of getDomainFields(domId)) {
    const fv = c.domain.extras[fdef.key];
    if (!fv) continue;
    for (const imp of fdef.implies ?? []) {
      if (!whenMatches(imp.when, fv.value)) continue;
      for (const pid of imp.ensure_pages ?? []) {
        const p = pagesById.get(pid);
        if (p && !p.enabled.value) {
          if (p.enabled.mode === "auto") {
            p.enabled.value = true;
          } else if (fv.mode === "auto") {
            fv.value = typeof fv.value === "boolean" ? false : clone(fdef.default);
          } else {
            issues.push({
              code: "D05",
              severity: "block",
              path: `domain.extras.${fdef.key}`,
              message: `${fdef.label} needs the ${p.title.value} page.`,
            });
          }
        }
      }
      for (const addS of imp.add_sections ?? []) {
        const targetP = pagesById.get(addS.page);
        const host =
          targetP && targetP.enabled.value
            ? targetP
            : addS.fallback_page
              ? pagesById.get(addS.fallback_page)
              : undefined;
        if (host && host.enabled.value && !host.sections.value.includes(addS.section)) {
          if (host.sections.mode === "auto") {
            host.sections.value = [...host.sections.value, addS.section].sort(
              (a, b) => (catalog[a]?.rank ?? 99) - (catalog[b]?.rank ?? 99)
            );
            if (host.id !== addS.page) {
              issues.push({
                code: "D04",
                severity: "repair",
                path: `pages.items[${host.id}].sections`,
                message: `${fdef.label} added '${addS.section}' to ${host.title.value} because ${addS.page} is off.`,
              });
            }
          } else if (fv.mode === "locked") {
            issues.push({
              code: "D04",
              severity: "block",
              path: `domain.extras.${fdef.key}`,
              message: `${fdef.label} needs '${addS.section}' on an enabled page.`,
            });
          }
        }
      }
      if (imp.set) {
        for (const [dotted, val] of Object.entries(imp.set)) {
          if (dotted === "layout.gallery_style" && c.layout.gallery_style.mode === "auto") {
            c.layout.gallery_style.value = val as WebsiteStudioConfig["layout"]["gallery_style"]["value"];
          }
        }
      }
      for (const leg of imp.add_legal_links ?? []) {
        if (!c.footer.legal_links.value.includes(leg) && c.footer.legal_links.mode === "auto") {
          c.footer.legal_links.value = [...c.footer.legal_links.value, leg];
        }
      }
    }
  }

  // S01: Home always enabled
  const homePage = pagesById.get("home");
  if (homePage && !homePage.enabled.value) {
    homePage.enabled.value = true;
    issues.push({
      code: "S01",
      severity: "repair",
      path: "pages.items[home].enabled",
      message: "Home can't be turned off. It's the entry page.",
    });
  }

  // S03 / V05: Custom page slugs & titles
  const seenSlugs = new Set(c.pages.items.filter((p) => p.kind === "standard").map((p) => p.slug));
  for (const p of c.pages.items) {
    if (p.kind !== "custom") continue;
    if (!p.title.value.trim() || !p.slug.trim()) {
      issues.push({
        code: "V05",
        severity: "block",
        path: `pages.items[${p.id}]`,
        message: "Custom pages need a title and a slug.",
      });
      continue;
    }
    const cleaned = p.slug
      .trim()
      .toLowerCase()
      .replace(/\.html$/i, "")
      .replace(/[^a-z0-9-]+/g, "-")
      .replace(/^-+|-+$/g, "");
    if (cleaned !== p.slug) {
      p.slug = cleaned;
      issues.push({
        code: "S03",
        severity: "repair",
        path: `pages.items[${p.id}].slug`,
        message: `Custom slug normalized to '${cleaned}'.`,
      });
    }
    if (RESERVED_SLUGS.has(p.slug) || seenSlugs.has(p.slug)) {
      issues.push({
        code: "S03",
        severity: "block",
        path: `pages.items[${p.id}].slug`,
        message: `Slug '${p.slug}' is already used.`,
      });
    } else {
      seenSlugs.add(p.slug);
    }
  }

  // S04: Site size band vs enabled content pages
  const enabledContent = c.pages.items.filter(
    (p) => p.enabled.value && !SUPPORT_PAGE_IDS.has(p.id)
  );
  if (c.identity.site_size.mode === "locked") {
    const targetSize = c.identity.site_size.value;
    const actualBand = siteSizeBand(enabledContent.length);
    if (targetSize !== actualBand) {
      if (targetSize === "single") {
        const lockedOther = enabledContent.filter(
          (p) => p.id !== "home" && p.enabled.mode === "locked"
        );
        if (lockedOther.length > 0) {
          issues.push({
            code: "S04",
            severity: "block",
            path: "identity.site_size",
            message: `Single Page is selected but ${enabledContent.length} pages are on. Choose one.`,
          });
        } else {
          const mergedSecs = homePage ? [...homePage.sections.value] : [];
          for (const p of enabledContent) {
            if (p.id === "home") continue;
            p.enabled.value = false;
            for (const s of p.sections.value) {
              if (!mergedSecs.includes(s) && sectionAllowedOnPage(s, "home", "standard")) {
                mergedSecs.push(s);
              }
            }
          }
          if (homePage && homePage.sections.mode === "auto") {
            homePage.sections.value = mergedSecs.sort(
              (a, b) => (catalog[a]?.rank ?? 99) - (catalog[b]?.rank ?? 99)
            );
          }
          issues.push({
            code: "S04",
            severity: "repair",
            path: "pages.items",
            message: "Merged non-home auto pages into Home for Single Page mode.",
          });
        }
      } else {
        issues.push({
          code: "S04",
          severity: "block",
          path: "identity.site_size",
          message: `Site size '${targetSize}' does not match ${enabledContent.length} enabled content pages.`,
        });
      }
    }
  }

  // S02: Hard cap of 12 HTML files
  const enabledAll = c.pages.items.filter((p) => p.enabled.value);
  if (enabledAll.length > MAX_TOTAL_FILES) {
    issues.push({
      code: "S02",
      severity: "block",
      path: "pages.items",
      message: `${enabledAll.length} pages selected; the maximum is ${MAX_TOTAL_FILES}. Turn one off.`,
    });
  }

  // D06: Disallowed sections on pages
  for (const p of c.pages.items) {
    if (!p.enabled.value) continue;
    const badSecs = p.sections.value.filter((s) => !sectionAllowedOnPage(s, p.id, p.kind));
    if (badSecs.length > 0) {
      if (p.sections.mode === "auto") {
        p.sections.value = p.sections.value.filter((s) => !badSecs.includes(s));
      } else {
        issues.push({
          code: "D06",
          severity: "block",
          path: `pages.items[${p.id}].sections`,
          message: `Section(s) ${badSecs.join(", ")} are not allowed on ${p.title.value}.`,
        });
      }
    }
  }

  // D01: Header CTA target
  const cta = c.header.cta.value;
  if (cta.enabled) {
    const targetP = pagesById.get(cta.target_page_id);
    if (!targetP || !targetP.enabled.value) {
      if (c.header.cta.mode === "auto") {
        const formHost = c.pages.items.find(
          (p) => p.enabled.value && p.sections.value.includes("contact_form")
        );
        if (formHost) {
          cta.target_page_id = formHost.id;
          cta.target_section = "contact_form";
          issues.push({
            code: "D01",
            severity: "repair",
            path: "header.cta",
            message: `Header CTA retargeted to ${formHost.title.value} (#contact_form).`,
          });
        } else {
          cta.enabled = false;
          issues.push({
            code: "D01",
            severity: "repair",
            path: "header.cta",
            message: "Disabled auto Header CTA because its target page is off.",
          });
        }
      } else {
        issues.push({
          code: "D01",
          severity: "block",
          path: "header.cta",
          message: `Your CTA points to '${cta.target_page_id}', which is off. Re-enable it or retarget.`,
        });
      }
    }
  }

  // D03 & G03 & G04: Legal links & cookie banner
  if (c.theme.cookie_banner.mode === "locked" && c.theme.cookie_banner.value) {
    if (
      c.footer.legal_links.mode === "auto" &&
      !c.footer.legal_links.value.includes("cookie_settings")
    ) {
      c.footer.legal_links.value = [...c.footer.legal_links.value, "cookie_settings"];
      issues.push({
        code: "G04",
        severity: "info",
        path: "footer.legal_links",
        message: "Added Cookie Settings link to footer for the cookie banner.",
      });
    }
  }
  if (!c.theme.cookie_banner.value && c.footer.legal_links.value.includes("cookie_settings")) {
    if (c.footer.legal_links.mode === "auto") {
      c.footer.legal_links.value = c.footer.legal_links.value.filter(
        (x) => x !== "cookie_settings"
      );
    } else {
      issues.push({
        code: "G03",
        severity: "block",
        path: "footer.legal_links",
        message: "Cookie Settings needs the cookie banner on.",
      });
    }
  }

  const legalPage = pagesById.get("legal");
  const pageLegalLinks = c.footer.legal_links.value.filter((x) => x !== "cookie_settings");
  if (pageLegalLinks.length > 0 && legalPage && !legalPage.enabled.value) {
    if (legalPage.enabled.mode === "auto") {
      legalPage.enabled.value = true;
      issues.push({
        code: "D03",
        severity: "repair",
        path: "pages.items[legal].enabled",
        message: "Enabled Legal page for footer legal links.",
      });
    } else if (c.footer.legal_links.mode === "auto") {
      c.footer.legal_links.value = c.footer.legal_links.value.filter(
        (x) => x === "cookie_settings"
      );
    } else {
      issues.push({
        code: "D03",
        severity: "block",
        path: "footer.legal_links",
        message: "Legal links need the Legal page.",
      });
    }
  }

  // D07: Gallery style vs gallery section
  const hasGallery = c.pages.items.some(
    (p) => p.enabled.value && (p.id === "gallery" || p.sections.value.includes("gallery"))
  );
  if (hasGallery && c.layout.gallery_style.value === "none") {
    if (c.layout.gallery_style.mode === "auto") {
      c.layout.gallery_style.value = "carousel_lightbox";
    } else {
      issues.push({
        code: "D07",
        severity: "block",
        path: "layout.gallery_style",
        message: "Gallery is on but the gallery style is None.",
      });
    }
  }

  // G01: Minimal footer vs newsletter
  if (c.footer.layout.value === "minimal_row" && c.footer.newsletter.value.enabled) {
    if (c.footer.newsletter.mode === "auto") {
      c.footer.newsletter.value.enabled = false;
    } else if (c.footer.layout.mode === "auto") {
      c.footer.layout.value = "three_col";
      issues.push({
        code: "G01",
        severity: "repair",
        path: "footer.layout",
        message: "Upgraded footer layout from minimal_row to three_col to fit the newsletter.",
      });
    } else {
      issues.push({
        code: "G01",
        severity: "block",
        path: "footer.layout",
        message: "Newsletter signup needs a 3-column or 4-column footer.",
      });
    }
  }

  // Ensure domDef referenced for lint cleanliness
  void domDef;

  return { resolved: c, issues };
}

export function selectVaultSlugsFromConfig(config: WebsiteStudioConfig): VaultSelection {
  const vp = STUDIO_REGISTRY.vault_precedence;
  const catalog = getSectionCatalog();
  const slugs: string[] = [];
  const addSlug = (s: string | null | undefined) => {
    if (s && !slugs.includes(s)) slugs.push(s);
  };

  // P1: Core shell
  for (const s of vp.core_shell as string[]) addSlug(s);

  const enabledPages = config.pages.items.filter((p) => p.enabled.value);
  const embedded: Record<string, string[]> = {};
  const directives: VaultDirective[] = [];

  // P2 & P3: Page packs + verified embeds
  const pagePacks: Record<string, string> = vp.page_packs;
  const embedsMap: Record<string, string[]> = vp.embeds;
  const activePagePacks = new Set<string>();

  for (const p of enabledPages) {
    const pack = pagePacks[p.id];
    if (pack) {
      addSlug(pack);
      activePagePacks.add(pack);
      const emb = embedsMap[pack] || [];
      if (emb.length > 0) embedded[pack] = [...emb];
    }
  }

  // P3b: Contact hub form directive
  const contactPage = enabledPages.find((p) => p.id === "contact");
  if (contactPage) {
    const hasContactForm = contactPage.sections.value.includes("contact_form");
    if (hasContactForm) {
      addSlug("ui-validated-contact-form");
      directives.push({
        slug: "page-contact-hub",
        page: "contact",
        params: { form: "ui-validated-contact-form" },
      });
    } else {
      directives.push({
        slug: "page-contact-hub",
        page: "contact",
        params: { form: "fallback" },
      });
    }
  }

  // A3: Legal docs allergens_tab directive (emitted for every domain)
  const legalPage = enabledPages.find((p) => p.id === "legal");
  if (legalPage) {
    const isRestAllergen =
      config.domain.selection.id.value === "restaurant" &&
      Boolean(config.domain.extras.allergen_notice?.value);
    directives.push({
      slug: "page-legal-docs",
      page: "legal",
      params: { allergens_tab: isRestAllergen },
    });
  }

  // P4: Section-level packs (suppressed only if embedded by an active page pack on that page)
  for (const p of enabledPages) {
    const pack = pagePacks[p.id];
    const suppressed = new Set(pack ? embedsMap[pack] || [] : []);
    for (const sec of p.sections.value) {
      if (suppressed.has(sec)) continue;
      if (sec === "contact_form" && p.id === "contact") continue;
      const vSlug = catalog[sec]?.vault_slug;
      addSlug(vSlug);
    }
  }

  // P5: Cookie banner
  if (config.theme.cookie_banner.value) {
    addSlug("ui-cookie-consent");
  }

  // P6: Domain extra vault slugs
  const domId = config.domain.selection.id.value;
  for (const fdef of getDomainFields(domId)) {
    const fv = config.domain.extras[fdef.key];
    if (!fv) continue;
    for (const imp of fdef.implies ?? []) {
      if (whenMatches(imp.when, fv.value)) {
        for (const s of imp.vault_slugs ?? []) addSlug(s);
      }
    }
  }

  // P7: KPI cards
  if (config.layout.kpi_cards.value.enabled) {
    addSlug("ui-stats-counter");
  }

  void activePagePacks;
  return { slugs, embedded, directives };
}

export function compileStudioConfigToBrief(
  config: WebsiteStudioConfig,
  issues: StudioIssue[] = []
): CompiledBrief {
  const vault = selectVaultSlugsFromConfig(config);
  const enabledPages = config.pages.items.filter((p) => p.enabled.value);

  const pagePlan: ResolvedPage[] = enabledPages.map((p) => ({
    id: p.id,
    file: p.slug.endsWith(".html") ? p.slug : `${p.slug}.html`,
    title: p.title.value,
    sections: [...p.sections.value],
  }));

  const lines: string[] = ["# Project Studio Specification", ""];
  const domLabel = getDomainDef(config.domain.selection.id.value).label;
  lines.push(
    `- **Domain**: ${domLabel} (\`${config.domain.selection.id.value}\`, ${config.domain.selection.id.mode})`
  );
  if (config.identity.brand_name.value.trim()) {
    lines.push(`- **Brand**: ${config.identity.brand_name.value.trim()}`);
  }
  if (config.identity.tagline.value.trim()) {
    lines.push(`- **Tagline**: ${config.identity.tagline.value.trim()}`);
  }
  if (config.identity.audience.value.trim()) {
    lines.push(`- **Audience**: ${config.identity.audience.value.trim()}`);
  }
  lines.push(
    `- **Site Size**: ${config.identity.site_size.value} (${pagePlan.length} HTML files) · **Tone**: ${config.identity.tone.value} · **Locale**: ${config.identity.locale.value}`
  );
  lines.push("");

  // Pages
  lines.push("## Page Plan");
  for (const rp of pagePlan) {
    const secs = rp.sections.length ? rp.sections.join(", ") : "page pack layout";
    lines.push(`- \`${rp.file}\` (${rp.title}): ${secs}`);
  }
  lines.push("");

  // Chrome & Layout (emit locked + structural essentials concisely)
  lines.push("## Navigation, Layout & Footer");
  lines.push(
    `- **Header**: nav=\`${config.header.nav_style.value}\`, sticky_glass=${config.header.sticky_glass.value}, theme_switcher=\`${config.header.theme_switcher.value}\`, back_to_home=${config.header.back_to_home.value}`
  );
  if (config.header.cta.value.enabled) {
    lines.push(
      `- **Header CTA**: "${config.header.cta.value.label}" → \`${config.header.cta.value.target_page_id}\`${config.header.cta.value.target_section ? `#${config.header.cta.value.target_section}` : ""}`
    );
  }
  lines.push(
    `- **Layout**: width=\`${config.layout.container_width.value}\`, cards=\`${config.layout.card_style.value}\`, corners=\`${config.layout.corner_radius.value}\`, gallery=\`${config.layout.gallery_style.value}\`, bento=\`${config.layout.bento_layout.value}\``
  );
  if (config.layout.kpi_cards.value.enabled && config.layout.kpi_cards.value.metrics.length > 0) {
    const kpiStr = config.layout.kpi_cards.value.metrics
      .map((m) => `${m.value} ${m.label}`.trim())
      .join(" | ");
    lines.push(`- **KPI Strip**: ${kpiStr}`);
  }
  lines.push(
    `- **Footer**: layout=\`${config.footer.layout.value}\`, newsletter=${config.footer.newsletter.value.enabled}, legal_links=[${config.footer.legal_links.value.join(", ")}]`
  );
  const contactBits = [
    config.footer.address.value && `address: ${config.footer.address.value}`,
    config.footer.phone.value && `phone: ${config.footer.phone.value}`,
    config.footer.email.value && `email: ${config.footer.email.value}`,
    config.footer.hours_summary.value && `hours: ${config.footer.hours_summary.value}`,
  ].filter(Boolean);
  if (contactBits.length > 0) {
    lines.push(`- **Footer Contact**: ${contactBits.join(" · ")}`);
  }
  lines.push("");

  // Theme & Domain Extras
  lines.push("## Theme & Domain Extras");
  lines.push(
    `- **Theme**: preset=\`${config.theme.preset.value}\` (${config.theme.preset.mode}), color_mode=\`${config.theme.color_mode.value}\`, typography=\`${config.theme.typography.value}\`, photos=\`${config.theme.photo_mode.value}\`, cookie_banner=${config.theme.cookie_banner.value}, seo_og=${config.theme.seo_og.value}`
  );
  const domFields = getDomainFields(config.domain.selection.id.value);
  const extraBits: string[] = [];
  for (const fdef of domFields) {
    const fv = config.domain.extras[fdef.key];
    if (!fv) continue;
    if (fv.mode === "locked" || (typeof fv.value === "boolean" && fv.value)) {
      const displayVal = Array.isArray(fv.value) ? fv.value.join(", ") : String(fv.value);
      extraBits.push(`${fdef.label}=${displayVal}`);
    }
  }
  if (extraBits.length > 0) {
    lines.push(`- **Domain Features**: ${extraBits.join(" · ")}`);
  }
  lines.push("");

  // Vault Plan
  lines.push("## Vault Pack Plan");
  lines.push(`- **Slugs (${vault.slugs.length})**: ${vault.slugs.map((s) => `\`${s}\``).join(", ")}`);
  if (vault.directives.length > 0) {
    const dirStr = vault.directives
      .map((d) => {
        const pStr = Object.entries(d.params)
          .map(([k, v]) => `${k}=${String(v)}`)
          .join(",");
        return `\`${d.slug}${d.page ? `@${d.page}` : ""}{${pStr}}\``;
      })
      .join(" ");
    lines.push(`- **Pack Params**: ${dirStr}`);
  }

  const markdown = lines.join("\n");
  const tokenEstimate = Math.ceil(markdown.length / 4);

  return {
    markdown,
    page_plan: pagePlan,
    vault,
    issues,
    token_estimate: tokenEstimate,
  };
}

export function countLockedFields(config: WebsiteStudioConfig): number {
  let count = 0;
  const walk = (node: unknown) => {
    if (!node || typeof node !== "object") return;
    if (Array.isArray(node)) {
      for (const item of node) walk(item);
      return;
    }
    const obj = node as Record<string, unknown>;
    if ("mode" in obj && "source" in obj && "value" in obj) {
      if (obj.mode === "locked") count += 1;
      return;
    }
    for (const v of Object.values(obj)) walk(v);
  };
  walk(config);
  return count;
}
