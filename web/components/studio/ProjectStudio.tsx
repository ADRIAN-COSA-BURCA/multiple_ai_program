"use client";

import React, { useMemo, useState } from "react";
import "./studio.css";
import type { PromptAnalysis } from "@/lib/api";
import {
  STUDIO_REGISTRY,
  compileStudioConfigToBrief,
  countLockedFields,
  getDomainDef,
  getDomainFields,
  getSectionCatalog,
  resolveStudioConfig,
  sectionAllowedOnPage,
} from "@/lib/studio-compiler";
import type { StudioAction, StudioState } from "@/lib/studio-reducer";
import type {
  BentoLayout,
  CardStyle,
  ColorMode,
  ContainerWidth,
  CornerRadius,
  DomainId,
  FieldValue,
  FooterLayout,
  GalleryStyle,
  LegalLinkId,
  NavStyle,
  PhotoMode,
  RegistryFieldDef,
  SectionId,
  SiteSize,
  ThemePresetId,
  ThemeSwitcher,
  Tone,
  Typography,
  WebsiteStudioConfig,
} from "@/lib/studio-types";

const STEP_LABELS = [
  "Goal & Domain",
  "Pages & Sections",
  "Header, Cards & Footer",
  "Style & Domain Extras",
  "AI Review & Launch",
] as const;

const DOMAIN_META: Array<{ id: DomainId; icon: string; blurb: string }> = [
  { id: "restaurant", icon: "🍽️", blurb: "Menus, dietary tags, gallery, reservations & allergens" },
  { id: "travel", icon: "🗺️", blurb: "Destinations, regions, itineraries, tips & photo stories" },
  { id: "fitness", icon: "🏋️", blurb: "Class schedule, trainers, membership tiers & trial CTA" },
  { id: "saas", icon: "⚡", blurb: "Feature grid, pricing matrix, KPIs, waitlist & docs" },
  { id: "portfolio", icon: "🎨", blurb: "Case studies, creative process, gallery & client inquiries" },
  { id: "local_service", icon: "🏥", blurb: "Services & prices, specialists, booking & opening hours" },
  { id: "ecommerce", icon: "🛍️", blurb: "Filterable product catalog, prices, lookbook & checkout mode" },
  { id: "event", icon: "🎟️", blurb: "Countdown, multi-track agenda, speakers, tickets & venue" },
  { id: "education", icon: "🎓", blurb: "Course curriculum, articles with TOC, instructors & enrollment" },
  { id: "custom", icon: "✨", blurb: "Clean flexible blueprint for any brand or custom project" },
];

const THEME_PRESETS: Array<{
  id: ThemePresetId;
  name: string;
  mode: "dark" | "light";
  swatches: string[];
}> = [
  { id: "nebula-glass", name: "Nebula Glass", mode: "dark", swatches: ["#0b1020", "#6366f1", "#22d3ee"] },
  { id: "arctic-saas", name: "Arctic SaaS", mode: "light", swatches: ["#f8fafc", "#2563eb", "#0ea5e9"] },
  { id: "warm-editorial", name: "Warm Editorial", mode: "light", swatches: ["#faf6f0", "#b45309", "#9f1239"] },
  { id: "emerald-studio", name: "Emerald Studio", mode: "dark", swatches: ["#071712", "#10b981", "#f59e0b"] },
  { id: "sunset-coral", name: "Sunset Coral", mode: "dark", swatches: ["#160c14", "#fb7185", "#f97316"] },
  { id: "ocean-enterprise", name: "Ocean Enterprise", mode: "light", swatches: ["#f0f7ff", "#0369a1", "#14b8a6"] },
  { id: "cyber-neon", name: "Cyber Neon", mode: "dark", swatches: ["#09090b", "#ec4899", "#06b6d4"] },
  { id: "minimal-mono", name: "Minimal Mono", mode: "light", swatches: ["#ffffff", "#18181b", "#71717a"] },
];

const SECTION_LABELS: Record<SectionId, string> = {
  hero_bento: "Hero & Bento",
  intro: "Editorial Intro",
  stats: "Stats Counter",
  feature_cards: "Feature Cards",
  service_menu: "Menu / Services List",
  filterable_grid: "Filterable Grid",
  comparison_table: "Comparison / Pricing Table",
  timeline: "Timeline / Process",
  gallery: "Photo Gallery",
  team_cards: "Team Cards",
  testimonials: "Testimonials",
  countdown_waitlist: "Countdown / Waitlist",
  faq: "FAQ Accordion",
  article_toc: "Article TOC",
  contact_form: "Contact Form",
  cta_band: "CTA Band",
  location_hours: "Location & Hours",
};

const LEGAL_LINK_OPTIONS: Array<{ id: LegalLinkId; label: string }> = [
  { id: "privacy", label: "Privacy Policy" },
  { id: "terms", label: "Terms of Service" },
  { id: "cookie_settings", label: "Cookie Settings" },
  { id: "disclaimer", label: "Disclaimer" },
  { id: "allergen", label: "Allergen Notice" },
];

function LockChip({
  field,
  onReset,
}: {
  field: FieldValue<unknown>;
  onReset: () => void;
}) {
  if (field.mode === "locked") {
    return (
      <button
        type="button"
        className="studio-lock-chip locked"
        onClick={onReset}
        title="Click to reset back to Auto"
      >
        Locked ×
      </button>
    );
  }
  return (
    <span className={`studio-lock-chip ${field.source === "ai" ? "ai" : ""}`}>
      {field.source === "ai" ? "AI Auto" : "Auto"}
    </span>
  );
}

export interface ProjectStudioProps {
  state: StudioState;
  dispatch: React.Dispatch<StudioAction>;
  prompt: string;
  onPromptChange: (next: string) => void;
  analysis: PromptAnalysis | null;
  analyzing: boolean;
  answers: Record<string, string>;
  onAnswerChange: (questionId: string, value: string) => void;
  onAnalyze: () => void;
  onLaunch: () => void;
  busy: boolean;
  onResetAll: () => void;
}

export function ProjectStudio({
  state,
  dispatch,
  prompt,
  onPromptChange,
  analysis,
  analyzing,
  answers,
  onAnswerChange,
  onAnalyze,
  onLaunch,
  busy,
  onResetAll,
}: ProjectStudioProps) {
  const [step, setStep] = useState<number>(0);
  const [railTab, setRailTab] = useState<"plan" | "brief" | "vault" | "issues">("plan");
  const [expandedPageId, setExpandedPageId] = useState<string | null>("home");
  const [newPageTitle, setNewPageTitle] = useState("");
  const [newPageSlug, setNewPageSlug] = useState("");
  const [kpiLabel, setKpiLabel] = useState("");
  const [kpiValue, setKpiValue] = useState("");

  const { resolved, issues } = useMemo(
    () => resolveStudioConfig(state.config),
    [state.config]
  );
  const compiled = useMemo(
    () => compileStudioConfigToBrief(resolved, issues),
    [resolved, issues]
  );

  const lockedCount = useMemo(() => countLockedFields(state.config), [state.config]);
  const blockers = useMemo(() => issues.filter((i) => i.severity === "block"), [issues]);
  const domId = resolved.domain.selection.id.value;
  const domDef = getDomainDef(domId);
  const domFields = getDomainFields(domId);
  const allSectionIds = Object.keys(getSectionCatalog()) as SectionId[];
  const enabledPages = resolved.pages.items.filter((p) => p.enabled.value);

  const tokenPct = Math.min(100, Math.round((compiled.token_estimate / 2000) * 100));
  const tokenClass =
    compiled.token_estimate > 1600
      ? "danger"
      : compiled.token_estimate > 600
        ? "warn"
        : "";

  const handleAddCustomPage = () => {
    if (!newPageTitle.trim()) return;
    const slug =
      newPageSlug.trim() ||
      newPageTitle
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-+|-+$/g, "");
    dispatch({ type: "ADD_CUSTOM_PAGE", title: newPageTitle, slug });
    setNewPageTitle("");
    setNewPageSlug("");
  };

  const handleAddKpi = () => {
    if (!kpiLabel.trim() || !kpiValue.trim()) return;
    const cur = resolved.layout.kpi_cards.value;
    dispatch({
      type: "SET_FIELD",
      path: "layout.kpi_cards",
      value: {
        enabled: true,
        metrics: [...cur.metrics, { label: kpiLabel.trim(), value: kpiValue.trim() }],
      },
    });
    setKpiLabel("");
    setKpiValue("");
  };

  const renderDomainExtraField = (fdef: RegistryFieldDef) => {
    const fv = resolved.domain.extras[fdef.key];
    if (!fv) return null;

    return (
      <div key={fdef.key} className="studio-field">
        <div className="studio-field-head">
          <label className="studio-field-label">{fdef.label}</label>
          <LockChip
            field={fv}
            onReset={() => dispatch({ type: "SET_EXTRA_AUTO", key: fdef.key })}
          />
        </div>

        {fdef.control === "toggle" && (
          <div className="studio-chip-row">
            <button
              type="button"
              className={`studio-chip ${Boolean(fv.value) ? "active" : ""}`}
              onClick={() => dispatch({ type: "SET_EXTRA", key: fdef.key, value: true })}
            >
              On
            </button>
            <button
              type="button"
              className={`studio-chip ${!Boolean(fv.value) ? "active" : ""}`}
              onClick={() => dispatch({ type: "SET_EXTRA", key: fdef.key, value: false })}
            >
              Off
            </button>
          </div>
        )}

        {fdef.control === "segmented" && fdef.options && (
          <div className="studio-chip-row">
            {fdef.options.map((opt) => (
              <button
                key={opt}
                type="button"
                className={`studio-chip ${String(fv.value) === opt ? "active" : ""}`}
                onClick={() => dispatch({ type: "SET_EXTRA", key: fdef.key, value: opt })}
              >
                {opt.replace(/_/g, " ")}
              </button>
            ))}
          </div>
        )}

        {fdef.control === "textarea" && (
          <textarea
            className="input"
            rows={3}
            value={String(fv.value ?? "")}
            onChange={(e) =>
              dispatch({ type: "SET_EXTRA", key: fdef.key, value: e.target.value })
            }
          />
        )}

        {fdef.control === "select" && fdef.options && (
          <select
            className="input"
            value={String(fv.value)}
            onChange={(e) =>
              dispatch({ type: "SET_EXTRA", key: fdef.key, value: e.target.value })
            }
          >
            {fdef.options.map((opt) => (
              <option key={opt} value={opt}>
                {opt.replace(/_/g, " ")}
              </option>
            ))}
          </select>
        )}

        {fdef.control === "number" && (
          <input
            type="number"
            className="input"
            min={fdef.min ?? 0}
            max={fdef.max ?? 99}
            value={Number(fv.value)}
            onChange={(e) =>
              dispatch({
                type: "SET_EXTRA",
                key: fdef.key,
                value: Number(e.target.value || 0),
              })
            }
          />
        )}

        {fdef.control === "text" && (
          <input
            type="text"
            className="input"
            value={String(fv.value ?? "")}
            onChange={(e) =>
              dispatch({ type: "SET_EXTRA", key: fdef.key, value: e.target.value })
            }
          />
        )}

        {fdef.control === "chips" && fdef.options && (
          <div className="studio-chip-row">
            {fdef.options.map((opt) => {
              const arr = Array.isArray(fv.value) ? (fv.value as string[]) : [];
              const active = arr.includes(opt);
              return (
                <button
                  key={opt}
                  type="button"
                  className={`studio-chip ${active ? "active" : ""}`}
                  onClick={() => {
                    const next = active ? arr.filter((x) => x !== opt) : [...arr, opt];
                    dispatch({ type: "SET_EXTRA", key: fdef.key, value: next });
                  }}
                >
                  {opt}
                </button>
              );
            })}
          </div>
        )}

        {fdef.control === "tags" && (
          <input
            type="text"
            className="input"
            placeholder="Comma-separated items..."
            value={Array.isArray(fv.value) ? (fv.value as string[]).join(", ") : ""}
            onChange={(e) => {
              const items = e.target.value
                .split(",")
                .map((s) => s.trim())
                .filter(Boolean);
              dispatch({ type: "SET_EXTRA", key: fdef.key, value: items });
            }}
          />
        )}
      </div>
    );
  };

  return (
    <div className="studio-root">
      {/* Top Studio Bar */}
      <div className="studio-topbar">
        <div className="studio-title-row">
          <h2 className="studio-title">Project Studio</h2>
          <span className="studio-pill">{domDef.label}</span>
          <span className={`studio-pill ${lockedCount > 0 ? "locked" : ""}`}>
            {lockedCount} locked · Auto fills the rest
          </span>
          {blockers.length > 0 ? (
            <span className="studio-pill block">{blockers.length} blocker(s)</span>
          ) : (
            <span className="studio-pill ok">Valid · {enabledPages.length}/12 pages</span>
          )}
        </div>
        <div className="row" style={{ gap: 8 }}>
          <button
            type="button"
            className="btn secondary"
            onClick={onResetAll}
            disabled={busy}
          >
            Reset Studio
          </button>
          <button
            type="button"
            className="btn secondary"
            onClick={() => {
              setStep(4);
              onAnalyze();
            }}
            disabled={analyzing || busy || !prompt.trim()}
          >
            {analyzing ? "Analyzing..." : "Analyze with AI"}
          </button>
          <button
            type="button"
            className="btn primary"
            onClick={onLaunch}
            disabled={busy || blockers.length > 0 || !prompt.trim()}
            title={blockers.length > 0 ? "Resolve blocking issues first" : "Create & Start Run"}
          >
            {busy ? "Launching..." : "Use Smart Defaults & Launch"}
          </button>
        </div>
      </div>

      {/* Undo Domain Switch Banner */}
      {state.undoSnapshot && (
        <div className="studio-undo-bar">
          <span>
            Switched archetype to <strong>{domDef.label}</strong> (your locked choices were
            preserved).
          </span>
          <div className="row" style={{ gap: 6 }}>
            <button
              type="button"
              className="btn secondary"
              style={{ padding: "4px 10px", fontSize: 12 }}
              onClick={() => dispatch({ type: "UNDO_SWITCH" })}
            >
              Undo Switch
            </button>
            <button
              type="button"
              className="btn secondary"
              style={{ padding: "4px 8px", fontSize: 12 }}
              onClick={() => dispatch({ type: "DISMISS_UNDO" })}
            >
              ×
            </button>
          </div>
        </div>
      )}

      {/* 5-Step Navigation Bar */}
      <div className="studio-stepper" role="tablist" aria-label="Project Studio Steps">
        {STEP_LABELS.map((label, idx) => (
          <button
            key={label}
            type="button"
            role="tab"
            aria-selected={step === idx}
            className={`studio-step-btn ${step === idx ? "active" : ""}`}
            onClick={() => setStep(idx)}
          >
            <span className="studio-step-num">{idx + 1}</span>
            <span className="studio-step-label">{label}</span>
          </button>
        ))}
      </div>

      {/* Main 2-Column Body: Step Canvas + Live Brief Rail */}
      <div className="studio-grid">
        <div className="studio-canvas">
          {/* STEP 1: GOAL & DOMAIN */}
          {step === 0 && (
            <>
              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">1. Describe Your Website</h3>
                    <p className="studio-card-sub">
                      Tell the factory what you are building. Everything you leave on Auto is
                      chosen intelligently for your domain.
                    </p>
                  </div>
                  <button
                    type="button"
                    className="btn secondary"
                    style={{ fontSize: 12, padding: "5px 10px" }}
                    onClick={() => dispatch({ type: "SYNC_PROMPT_DOMAIN", prompt })}
                    disabled={!prompt.trim()}
                  >
                    Auto-Detect Domain
                  </button>
                </div>
                <textarea
                  className="input"
                  rows={4}
                  value={prompt}
                  onChange={(e) => {
                    onPromptChange(e.target.value);
                  }}
                  onBlur={() => dispatch({ type: "SYNC_PROMPT_DOMAIN", prompt })}
                  placeholder="Example: Build a warm Spanish tapas restaurant & sherry bar in London called Casa Solera, with wood-fired paellas, dietary tags, photo gallery, and reservation inquiry form..."
                  style={{ width: "100%", resize: "vertical" }}
                />
              </div>

              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">Website Archetype</h3>
                    <p className="studio-card-sub">
                      Tailors default pages, sections, Vault blueprints, and Step 4 domain extras.
                    </p>
                  </div>
                  <LockChip
                    field={resolved.domain.selection.id}
                    onReset={() => dispatch({ type: "SWITCH_DOMAIN", domainId: "custom", lock: false })}
                  />
                </div>
                <div className="studio-domain-grid">
                  {DOMAIN_META.map((d) => {
                    const label = STUDIO_REGISTRY.domains[d.id]?.label || d.id;
                    const active = domId === d.id;
                    return (
                      <button
                        key={d.id}
                        type="button"
                        className={`studio-domain-card ${active ? "selected" : ""}`}
                        onClick={() =>
                          dispatch({ type: "SWITCH_DOMAIN", domainId: d.id, lock: true })
                        }
                      >
                        <div style={{ fontSize: 18 }}>{d.icon}</div>
                        <div style={{ fontWeight: 700, fontSize: 13 }}>{label}</div>
                        <div style={{ fontSize: 11, color: "var(--muted)", lineHeight: 1.35 }}>
                          {d.blurb}
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">Brand Identity & Size</h3>
                    <p className="studio-card-sub">
                      Optional explicit overrides — leave blank/Auto if already in your prompt.
                    </p>
                  </div>
                </div>
                <div className="studio-field-grid">
                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Brand / Site Name</label>
                      <LockChip
                        field={resolved.identity.brand_name}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "identity.brand_name" })}
                      />
                    </div>
                    <input
                      className="input"
                      placeholder="e.g. Casa Solera"
                      value={resolved.identity.brand_name.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "identity.brand_name",
                          value: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Tagline / Subtitle</label>
                      <LockChip
                        field={resolved.identity.tagline}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "identity.tagline" })}
                      />
                    </div>
                    <input
                      className="input"
                      placeholder="e.g. Wood-fired paella & sherry bodega"
                      value={resolved.identity.tagline.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "identity.tagline",
                          value: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Target Audience</label>
                      <LockChip
                        field={resolved.identity.audience}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "identity.audience" })}
                      />
                    </div>
                    <input
                      className="input"
                      placeholder="e.g. Local diners, travelers, B2B buyers..."
                      value={resolved.identity.audience.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "identity.audience",
                          value: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Locale / Region</label>
                      <LockChip
                        field={resolved.identity.locale}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "identity.locale" })}
                      />
                    </div>
                    <input
                      className="input"
                      value={resolved.identity.locale.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "identity.locale",
                          value: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Voice & Tone</label>
                      <LockChip
                        field={resolved.identity.tone}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "identity.tone" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(["editorial", "playful", "luxury", "minimal", "corporate"] as Tone[]).map(
                        (t) => (
                          <button
                            key={t}
                            type="button"
                            className={`studio-chip ${resolved.identity.tone.value === t ? "active" : ""}`}
                            onClick={() =>
                              dispatch({ type: "SET_FIELD", path: "identity.tone", value: t })
                            }
                          >
                            {t}
                          </button>
                        )
                      )}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Site Size Band</label>
                      <LockChip
                        field={resolved.identity.site_size}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "identity.site_size" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(
                        [
                          { id: "single", label: "Single Page (1)" },
                          { id: "standard", label: "Standard (2–5)" },
                          { id: "extended", label: "Extended (6–12)" },
                        ] as Array<{ id: SiteSize; label: string }>
                      ).map((sz) => (
                        <button
                          key={sz.id}
                          type="button"
                          className={`studio-chip ${resolved.identity.site_size.value === sz.id ? "active" : ""}`}
                          onClick={() =>
                            dispatch({
                              type: "SET_FIELD",
                              path: "identity.site_size",
                              value: sz.id,
                            })
                          }
                        >
                          {sz.label}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}

          {/* STEP 2: PAGES & SECTIONS */}
          {step === 1 && (
            <div className="studio-card">
              <div className="studio-card-header">
                <div>
                  <h3 className="studio-card-title">2. Pages & Per-Page Sections</h3>
                  <p className="studio-card-sub">
                    Toggle pages on/off, rename them, and pick the exact Vault-backed sections on
                    each page. Cap: 12 HTML files total.
                  </p>
                </div>
                <span className="studio-pill">{enabledPages.length} / 12 enabled</span>
              </div>

              <div className="studio-page-list">
                {resolved.pages.items.map((p) => {
                  const isExpanded = expandedPageId === p.id;
                  const allowedSecs = allSectionIds.filter((s) =>
                    sectionAllowedOnPage(s, p.id, p.kind)
                  );
                  return (
                    <div
                      key={p.id}
                      className={`studio-page-row ${p.enabled.value ? "" : "disabled"}`}
                    >
                      <div className="studio-page-top">
                        <div className="row" style={{ gap: 8, alignItems: "center" }}>
                          <input
                            type="checkbox"
                            checked={p.enabled.value}
                            disabled={p.id === "home"}
                            onChange={(e) =>
                              dispatch({
                                type: "TOGGLE_PAGE",
                                pageId: p.id,
                                enabled: e.target.checked,
                              })
                            }
                          />
                          <input
                            className="input"
                            style={{ width: 170, padding: "4px 8px", fontSize: 13 }}
                            value={p.title.value}
                            onChange={(e) =>
                              dispatch({
                                type: "SET_PAGE_TITLE",
                                pageId: p.id,
                                title: e.target.value,
                              })
                            }
                          />
                          <code style={{ fontSize: 11, color: "var(--muted)" }}>
                            {p.slug.endsWith(".html") ? p.slug : `${p.slug}.html`}
                          </code>
                        </div>
                        <div className="row" style={{ gap: 6, alignItems: "center" }}>
                          <span className="studio-pill">
                            {p.sections.value.length} section(s)
                          </span>
                          <LockChip
                            field={p.enabled}
                            onReset={() => dispatch({ type: "SET_PAGE_AUTO", pageId: p.id })}
                          />
                          {p.enabled.value && allowedSecs.length > 0 && (
                            <button
                              type="button"
                              className="btn secondary"
                              style={{ padding: "3px 8px", fontSize: 11 }}
                              onClick={() =>
                                setExpandedPageId(isExpanded ? null : p.id)
                              }
                            >
                              {isExpanded ? "Hide Sections" : "Edit Sections"}
                            </button>
                          )}
                          {p.kind === "custom" && (
                            <button
                              type="button"
                              className="btn secondary"
                              style={{ padding: "3px 8px", fontSize: 11, color: "#fca5a5" }}
                              onClick={() =>
                                dispatch({ type: "REMOVE_CUSTOM_PAGE", pageId: p.id })
                              }
                            >
                              Remove
                            </button>
                          )}
                        </div>
                      </div>

                      {isExpanded && p.enabled.value && allowedSecs.length > 0 && (
                        <div style={{ paddingTop: 6, borderTop: "1px solid var(--border)" }}>
                          <div
                            className="studio-field-head"
                            style={{ marginBottom: 6 }}
                          >
                            <span style={{ fontSize: 11, color: "var(--muted)" }}>
                              Allowed sections for {p.title.value}:
                            </span>
                            <LockChip
                              field={p.sections}
                              onReset={() => dispatch({ type: "SET_PAGE_AUTO", pageId: p.id })}
                            />
                          </div>
                          <div className="studio-chip-row">
                            {allowedSecs.map((sec) => {
                              const active = p.sections.value.includes(sec);
                              return (
                                <button
                                  key={sec}
                                  type="button"
                                  className={`studio-chip ${active ? "active" : ""}`}
                                  onClick={() => {
                                    const next = active
                                      ? p.sections.value.filter((x) => x !== sec)
                                      : [...p.sections.value, sec];
                                    dispatch({
                                      type: "SET_PAGE_SECTIONS",
                                      pageId: p.id,
                                      sections: next,
                                    });
                                  }}
                                >
                                  {SECTION_LABELS[sec] || sec}
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Add custom page */}
              <div
                style={{
                  marginTop: 14,
                  paddingTop: 12,
                  borderTop: "1px solid var(--border)",
                  display: "flex",
                  flexWrap: "wrap",
                  gap: 8,
                  alignItems: "center",
                }}
              >
                <input
                  className="input"
                  style={{ flex: "1 1 160px" }}
                  placeholder="Add custom page title (e.g. Events)"
                  value={newPageTitle}
                  onChange={(e) => setNewPageTitle(e.target.value)}
                />
                <input
                  className="input"
                  style={{ flex: "1 1 130px" }}
                  placeholder="Slug (e.g. events)"
                  value={newPageSlug}
                  onChange={(e) => setNewPageSlug(e.target.value)}
                />
                <button
                  type="button"
                  className="btn secondary"
                  onClick={handleAddCustomPage}
                  disabled={!newPageTitle.trim()}
                >
                  + Add Custom Page
                </button>
              </div>
            </div>
          )}

          {/* STEP 3: HEADER, CARDS & FOOTER */}
          {step === 2 && (
            <>
              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">3A. Header & Navigation</h3>
                    <p className="studio-card-sub">
                      Choose regular topbar vs hamburger menu, sticky glass bar, theme switcher, and
                      primary CTA button.
                    </p>
                  </div>
                </div>
                <div className="studio-field-grid">
                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Navigation Style</label>
                      <LockChip
                        field={resolved.header.nav_style}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "header.nav_style" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(
                        [
                          { id: "topbar_drawer", label: "Regular + Mobile Hamburger" },
                          { id: "centered_split", label: "Centered Brand Split" },
                          { id: "hamburger_only", label: "Hamburger Only" },
                        ] as Array<{ id: NavStyle; label: string }>
                      ).map((opt) => (
                        <button
                          key={opt.id}
                          type="button"
                          className={`studio-chip ${resolved.header.nav_style.value === opt.id ? "active" : ""}`}
                          onClick={() =>
                            dispatch({
                              type: "SET_FIELD",
                              path: "header.nav_style",
                              value: opt.id,
                            })
                          }
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Theme Switcher</label>
                      <LockChip
                        field={resolved.header.theme_switcher}
                        onReset={() =>
                          dispatch({ type: "SET_AUTO", path: "header.theme_switcher" })
                        }
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(
                        [
                          { id: "three_state", label: "Light / Dark / System" },
                          { id: "two_state", label: "Light / Dark Toggle" },
                          { id: "disabled", label: "Disabled" },
                        ] as Array<{ id: ThemeSwitcher; label: string }>
                      ).map((opt) => (
                        <button
                          key={opt.id}
                          type="button"
                          className={`studio-chip ${resolved.header.theme_switcher.value === opt.id ? "active" : ""}`}
                          onClick={() =>
                            dispatch({
                              type: "SET_FIELD",
                              path: "header.theme_switcher",
                              value: opt.id,
                            })
                          }
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Sticky Glass Header</label>
                      <LockChip
                        field={resolved.header.sticky_glass}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "header.sticky_glass" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      <button
                        type="button"
                        className={`studio-chip ${resolved.header.sticky_glass.value ? "active" : ""}`}
                        onClick={() =>
                          dispatch({ type: "SET_FIELD", path: "header.sticky_glass", value: true })
                        }
                      >
                        Sticky Glass
                      </button>
                      <button
                        type="button"
                        className={`studio-chip ${!resolved.header.sticky_glass.value ? "active" : ""}`}
                        onClick={() =>
                          dispatch({ type: "SET_FIELD", path: "header.sticky_glass", value: false })
                        }
                      >
                        Static Header
                      </button>
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Header CTA Button</label>
                      <LockChip
                        field={resolved.header.cta}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "header.cta" })}
                      />
                    </div>
                    <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
                      <button
                        type="button"
                        className={`studio-chip ${resolved.header.cta.value.enabled ? "active" : ""}`}
                        onClick={() =>
                          dispatch({
                            type: "SET_FIELD",
                            path: "header.cta",
                            value: {
                              ...resolved.header.cta.value,
                              enabled: !resolved.header.cta.value.enabled,
                            },
                          })
                        }
                      >
                        {resolved.header.cta.value.enabled ? "CTA On" : "CTA Off"}
                      </button>
                      {resolved.header.cta.value.enabled && (
                        <>
                          <input
                            className="input"
                            style={{ flex: "1 1 110px", padding: "4px 8px", fontSize: 12 }}
                            value={resolved.header.cta.value.label}
                            placeholder="CTA label"
                            onChange={(e) =>
                              dispatch({
                                type: "SET_FIELD",
                                path: "header.cta",
                                value: { ...resolved.header.cta.value, label: e.target.value },
                              })
                            }
                          />
                          <select
                            className="input"
                            style={{ width: 120, padding: "4px 6px", fontSize: 12 }}
                            value={resolved.header.cta.value.target_page_id}
                            onChange={(e) =>
                              dispatch({
                                type: "SET_FIELD",
                                path: "header.cta",
                                value: {
                                  ...resolved.header.cta.value,
                                  target_page_id: e.target.value,
                                },
                              })
                            }
                          >
                            {enabledPages.map((ep) => (
                              <option key={ep.id} value={ep.id}>
                                → {ep.title.value}
                              </option>
                            ))}
                          </select>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">3B. Cards, Mini KPI Strip & Gallery</h3>
                    <p className="studio-card-sub">
                      Control surface style, corner radius, bento grid, and optional highlight KPI
                      mini cards.
                    </p>
                  </div>
                </div>
                <div className="studio-field-grid">
                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Card Style</label>
                      <LockChip
                        field={resolved.layout.card_style}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "layout.card_style" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(
                        [
                          { id: "glass", label: "Glass" },
                          { id: "elevated", label: "Elevated" },
                          { id: "outlined_flat", label: "Outlined Flat" },
                        ] as Array<{ id: CardStyle; label: string }>
                      ).map((cs) => (
                        <button
                          key={cs.id}
                          type="button"
                          className={`studio-chip ${resolved.layout.card_style.value === cs.id ? "active" : ""}`}
                          onClick={() =>
                            dispatch({ type: "SET_FIELD", path: "layout.card_style", value: cs.id })
                          }
                        >
                          {cs.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Corner Radius</label>
                      <LockChip
                        field={resolved.layout.corner_radius}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "layout.corner_radius" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(["sharp", "rounded", "pill"] as CornerRadius[]).map((cr) => (
                        <button
                          key={cr}
                          type="button"
                          className={`studio-chip ${resolved.layout.corner_radius.value === cr ? "active" : ""}`}
                          onClick={() =>
                            dispatch({
                              type: "SET_FIELD",
                              path: "layout.corner_radius",
                              value: cr,
                            })
                          }
                        >
                          {cr}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Container Width</label>
                      <LockChip
                        field={resolved.layout.container_width}
                        onReset={() =>
                          dispatch({ type: "SET_AUTO", path: "layout.container_width" })
                        }
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(
                        [
                          { id: "editorial_1080", label: "Editorial 1080px" },
                          { id: "standard_1200", label: "Standard 1200px" },
                          { id: "wide_1360", label: "Wide 1360px" },
                        ] as Array<{ id: ContainerWidth; label: string }>
                      ).map((cw) => (
                        <button
                          key={cw.id}
                          type="button"
                          className={`studio-chip ${resolved.layout.container_width.value === cw.id ? "active" : ""}`}
                          onClick={() =>
                            dispatch({
                              type: "SET_FIELD",
                              path: "layout.container_width",
                              value: cw.id,
                            })
                          }
                        >
                          {cw.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Gallery Style</label>
                      <LockChip
                        field={resolved.layout.gallery_style}
                        onReset={() =>
                          dispatch({ type: "SET_AUTO", path: "layout.gallery_style" })
                        }
                      />
                    </div>
                    <select
                      className="input"
                      value={resolved.layout.gallery_style.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "layout.gallery_style",
                          value: e.target.value as GalleryStyle,
                        })
                      }
                    >
                      <option value="carousel_lightbox">Carousel + Lightbox</option>
                      <option value="masonry_lightbox">Masonry + Lightbox</option>
                      <option value="captioned_priced">Captioned / Priced Grid</option>
                      <option value="none">None</option>
                    </select>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Bento Grid Layout</label>
                      <LockChip
                        field={resolved.layout.bento_layout}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "layout.bento_layout" })}
                      />
                    </div>
                    <select
                      className="input"
                      value={resolved.layout.bento_layout.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "layout.bento_layout",
                          value: e.target.value as BentoLayout,
                        })
                      }
                    >
                      <option value="balanced">Balanced</option>
                      <option value="feature_left">Feature Left</option>
                      <option value="feature_top">Feature Top</option>
                    </select>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Mini KPI Cards Strip</label>
                      <LockChip
                        field={resolved.layout.kpi_cards}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "layout.kpi_cards" })}
                      />
                    </div>
                    <div className="studio-chip-row" style={{ marginBottom: 6 }}>
                      <button
                        type="button"
                        className={`studio-chip ${resolved.layout.kpi_cards.value.enabled ? "active" : ""}`}
                        onClick={() =>
                          dispatch({
                            type: "SET_FIELD",
                            path: "layout.kpi_cards",
                            value: {
                              ...resolved.layout.kpi_cards.value,
                              enabled: !resolved.layout.kpi_cards.value.enabled,
                            },
                          })
                        }
                      >
                        {resolved.layout.kpi_cards.value.enabled ? "KPI Cards On" : "KPI Cards Off"}
                      </button>
                    </div>
                    {resolved.layout.kpi_cards.value.enabled && (
                      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                        {resolved.layout.kpi_cards.value.metrics.map((m, idx) => (
                          <div key={idx} className="row" style={{ gap: 6, fontSize: 12 }}>
                            <span className="studio-pill">
                              <strong>{m.value}</strong> {m.label}
                            </span>
                            <button
                              type="button"
                              className="btn secondary"
                              style={{ padding: "1px 6px", fontSize: 11 }}
                              onClick={() =>
                                dispatch({
                                  type: "SET_FIELD",
                                  path: "layout.kpi_cards",
                                  value: {
                                    enabled: true,
                                    metrics: resolved.layout.kpi_cards.value.metrics.filter(
                                      (_, i) => i !== idx
                                    ),
                                  },
                                })
                              }
                            >
                              ×
                            </button>
                          </div>
                        ))}
                        <div className="row" style={{ gap: 6 }}>
                          <input
                            className="input"
                            style={{ width: 80, padding: "4px 6px", fontSize: 12 }}
                            placeholder="15+"
                            value={kpiValue}
                            onChange={(e) => setKpiValue(e.target.value)}
                          />
                          <input
                            className="input"
                            style={{ flex: 1, padding: "4px 6px", fontSize: 12 }}
                            placeholder="Years Experience"
                            value={kpiLabel}
                            onChange={(e) => setKpiLabel(e.target.value)}
                          />
                          <button
                            type="button"
                            className="btn secondary"
                            style={{ padding: "4px 8px", fontSize: 12 }}
                            onClick={handleAddKpi}
                          >
                            +
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">3C. Footer Content & Links</h3>
                    <p className="studio-card-sub">
                      Specify exact contact details, newsletter signup, and footer legal links so
                      agents never invent placeholder info.
                    </p>
                  </div>
                </div>
                <div className="studio-field-grid">
                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Footer Layout</label>
                      <LockChip
                        field={resolved.footer.layout}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "footer.layout" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(
                        [
                          { id: "four_col", label: "4 Columns" },
                          { id: "three_col", label: "3 Columns" },
                          { id: "minimal_row", label: "Minimal Row" },
                        ] as Array<{ id: FooterLayout; label: string }>
                      ).map((fl) => (
                        <button
                          key={fl.id}
                          type="button"
                          className={`studio-chip ${resolved.footer.layout.value === fl.id ? "active" : ""}`}
                          onClick={() =>
                            dispatch({ type: "SET_FIELD", path: "footer.layout", value: fl.id })
                          }
                        >
                          {fl.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Newsletter Signup Box</label>
                      <LockChip
                        field={resolved.footer.newsletter}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "footer.newsletter" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      <button
                        type="button"
                        className={`studio-chip ${resolved.footer.newsletter.value.enabled ? "active" : ""}`}
                        onClick={() =>
                          dispatch({
                            type: "SET_FIELD",
                            path: "footer.newsletter",
                            value: {
                              ...resolved.footer.newsletter.value,
                              enabled: !resolved.footer.newsletter.value.enabled,
                            },
                          })
                        }
                      >
                        {resolved.footer.newsletter.value.enabled ? "Newsletter On" : "Newsletter Off"}
                      </button>
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Footer Address</label>
                      <LockChip
                        field={resolved.footer.address}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "footer.address" })}
                      />
                    </div>
                    <input
                      className="input"
                      placeholder="e.g. 42 Soho Square, London W1D 3Q"
                      value={resolved.footer.address.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "footer.address",
                          value: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Phone & Email</label>
                      <LockChip
                        field={resolved.footer.email}
                        onReset={() => {
                          dispatch({ type: "SET_AUTO", path: "footer.phone" });
                          dispatch({ type: "SET_AUTO", path: "footer.email" });
                        }}
                      />
                    </div>
                    <div className="row" style={{ gap: 6 }}>
                      <input
                        className="input"
                        style={{ flex: 1 }}
                        placeholder="Phone"
                        value={resolved.footer.phone.value}
                        onChange={(e) =>
                          dispatch({
                            type: "SET_FIELD",
                            path: "footer.phone",
                            value: e.target.value,
                          })
                        }
                      />
                      <input
                        className="input"
                        style={{ flex: 1 }}
                        placeholder="hello@brand.com"
                        value={resolved.footer.email.value}
                        onChange={(e) =>
                          dispatch({
                            type: "SET_FIELD",
                            path: "footer.email",
                            value: e.target.value,
                          })
                        }
                      />
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Opening Hours Summary</label>
                      <LockChip
                        field={resolved.footer.hours_summary}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "footer.hours_summary" })}
                      />
                    </div>
                    <input
                      className="input"
                      placeholder="e.g. Tue–Sun 12:00–23:00"
                      value={resolved.footer.hours_summary.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "footer.hours_summary",
                          value: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Footer Legal Links</label>
                      <LockChip
                        field={resolved.footer.legal_links}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "footer.legal_links" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {LEGAL_LINK_OPTIONS.filter(
                        (opt) => opt.id !== "allergen" || domId === "restaurant"
                      ).map((opt) => {
                        const active = resolved.footer.legal_links.value.includes(opt.id);
                        return (
                          <button
                            key={opt.id}
                            type="button"
                            className={`studio-chip ${active ? "active" : ""}`}
                            onClick={() => {
                              const next = active
                                ? resolved.footer.legal_links.value.filter((x) => x !== opt.id)
                                : [...resolved.footer.legal_links.value, opt.id];
                              dispatch({
                                type: "SET_FIELD",
                                path: "footer.legal_links",
                                value: next,
                              });
                            }}
                          >
                            {opt.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}

          {/* STEP 4: STYLE & DOMAIN EXTRAS */}
          {step === 3 && (
            <>
              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">4A. Visual Theme, Typography & Media</h3>
                    <p className="studio-card-sub">
                      Pick a WCAG-checked visual preset or keep it on Auto.
                    </p>
                  </div>
                  <LockChip
                    field={resolved.theme.preset}
                    onReset={() => dispatch({ type: "SET_AUTO", path: "theme.preset" })}
                  />
                </div>
                <div className="studio-theme-grid" style={{ marginBottom: 14 }}>
                  {THEME_PRESETS.map((tp) => {
                    const active = resolved.theme.preset.value === tp.id;
                    return (
                      <button
                        key={tp.id}
                        type="button"
                        className={`studio-theme-card ${active ? "active" : ""}`}
                        onClick={() =>
                          dispatch({ type: "SET_FIELD", path: "theme.preset", value: tp.id })
                        }
                      >
                        <div className="row" style={{ justifyContent: "space-between", width: "100%" }}>
                          <span style={{ fontWeight: 700, fontSize: 12 }}>{tp.name}</span>
                          <span style={{ fontSize: 10, color: "var(--muted)" }}>
                            {tp.mode.toUpperCase()}
                          </span>
                        </div>
                        <div className="studio-swatches">
                          {tp.swatches.map((hex) => (
                            <span
                              key={hex}
                              className="studio-swatch"
                              style={{ background: hex }}
                            />
                          ))}
                        </div>
                      </button>
                    );
                  })}
                </div>

                <div className="studio-field-grid">
                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Default Color Mode</label>
                      <LockChip
                        field={resolved.theme.color_mode}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "theme.color_mode" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(["dark", "light", "system"] as ColorMode[]).map((cm) => (
                        <button
                          key={cm}
                          type="button"
                          className={`studio-chip ${resolved.theme.color_mode.value === cm ? "active" : ""}`}
                          onClick={() =>
                            dispatch({ type: "SET_FIELD", path: "theme.color_mode", value: cm })
                          }
                        >
                          {cm}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Typography Pairing</label>
                      <LockChip
                        field={resolved.theme.typography}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "theme.typography" })}
                      />
                    </div>
                    <select
                      className="input"
                      value={resolved.theme.typography.value}
                      onChange={(e) =>
                        dispatch({
                          type: "SET_FIELD",
                          path: "theme.typography",
                          value: e.target.value as Typography,
                        })
                      }
                    >
                      <option value="modern_sans">Modern Sans</option>
                      <option value="editorial_serif_sans">Editorial Serif + Sans</option>
                      <option value="geometric_display">Geometric Display</option>
                    </select>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Photo Asset Mode</label>
                      <LockChip
                        field={resolved.theme.photo_mode}
                        onReset={() => dispatch({ type: "SET_AUTO", path: "theme.photo_mode" })}
                      />
                    </div>
                    <div className="studio-chip-row">
                      {(
                        [
                          { id: "auto_download", label: "Auto-Download Real Photos" },
                          { id: "placeholders", label: "Clean Local Placeholders" },
                        ] as Array<{ id: PhotoMode; label: string }>
                      ).map((pm) => (
                        <button
                          key={pm.id}
                          type="button"
                          className={`studio-chip ${resolved.theme.photo_mode.value === pm.id ? "active" : ""}`}
                          onClick={() =>
                            dispatch({ type: "SET_FIELD", path: "theme.photo_mode", value: pm.id })
                          }
                        >
                          {pm.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="studio-field">
                    <div className="studio-field-head">
                      <label className="studio-field-label">Compliance & SEO</label>
                      <LockChip
                        field={resolved.theme.cookie_banner}
                        onReset={() => {
                          dispatch({ type: "SET_AUTO", path: "theme.cookie_banner" });
                          dispatch({ type: "SET_AUTO", path: "theme.seo_og" });
                        }}
                      />
                    </div>
                    <div className="studio-chip-row">
                      <button
                        type="button"
                        className={`studio-chip ${resolved.theme.cookie_banner.value ? "active" : ""}`}
                        onClick={() =>
                          dispatch({
                            type: "SET_FIELD",
                            path: "theme.cookie_banner",
                            value: !resolved.theme.cookie_banner.value,
                          })
                        }
                      >
                        Cookie Banner: {resolved.theme.cookie_banner.value ? "On" : "Off"}
                      </button>
                      <button
                        type="button"
                        className={`studio-chip ${resolved.theme.seo_og.value ? "active" : ""}`}
                        onClick={() =>
                          dispatch({
                            type: "SET_FIELD",
                            path: "theme.seo_og",
                            value: !resolved.theme.seo_og.value,
                          })
                        }
                      >
                        SEO & OpenGraph: {resolved.theme.seo_og.value ? "On" : "Off"}
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              {/* Data-driven domain extras */}
              <div className="studio-card">
                <div className="studio-card-header">
                  <div>
                    <h3 className="studio-card-title">4B. {domDef.label} Extras</h3>
                    <p className="studio-card-sub">
                      Domain-specific controls generated dynamically for this website type.
                    </p>
                  </div>
                </div>
                {domFields.length === 0 ? (
                  <p style={{ fontSize: 13, color: "var(--muted)", margin: 0 }}>
                    Custom websites have no fixed domain extras — use Step 2 to add any pages and
                    sections you want.
                  </p>
                ) : (
                  <div className="studio-field-grid">{domFields.map(renderDomainExtraField)}</div>
                )}

                {domDef.fullstack_upgrade && (
                  <div
                    style={{
                      marginTop: 14,
                      padding: 12,
                      borderRadius: 10,
                      background: "var(--panel-2)",
                      border: "1px solid var(--border)",
                      fontSize: 12,
                      display: "flex",
                      flexDirection: "column",
                      gap: 5,
                    }}
                  >
                    <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
                      <strong>Full-Stack Upgrade Blueprint (Backend-Ready)</strong>
                      <span className="studio-pill">
                        Suggested Auth: {domDef.fullstack_upgrade.auth_mode_suggestion}
                      </span>
                    </div>
                    <div style={{ color: "var(--muted)" }}>
                      {domDef.fullstack_upgrade.upgrade_notes}
                    </div>
                    <div style={{ color: "var(--muted)" }}>
                      <strong>Entities:</strong>{" "}
                      {(domDef.fullstack_upgrade.recommended_entities as string[]).join(", ")} ·{" "}
                      <strong>API Routes:</strong>{" "}
                      <code>
                        {(domDef.fullstack_upgrade.recommended_endpoints as string[]).join(" | ")}
                      </code>
                    </div>
                  </div>
                )}
              </div>
            </>
          )}

          {/* STEP 5: AI CLARIFICATIONS & LAUNCH */}
          {step === 4 && (
            <div className="studio-card">
              <div className="studio-card-header">
                <div>
                  <h3 className="studio-card-title">5. AI Requirement Review & Launch</h3>
                  <p className="studio-card-sub">
                    Run AI Analysis to check readiness. Questions already answered in Project Studio
                    are automatically suppressed.
                  </p>
                </div>
                <button
                  type="button"
                  className="btn primary"
                  onClick={onAnalyze}
                  disabled={analyzing || busy || !prompt.trim()}
                >
                  {analyzing ? "Analyzing..." : "1. Analyze Requirements"}
                </button>
              </div>

              {blockers.length > 0 && (
                <div style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 14 }}>
                  {blockers.map((b, i) => (
                    <div key={i} className="studio-issue-item block">
                      <strong>[{b.code}]</strong> {b.message}
                    </div>
                  ))}
                </div>
              )}

              {analysis ? (
                <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                  <div
                    style={{
                      display: "flex",
                      flexWrap: "wrap",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 10,
                      padding: 12,
                      borderRadius: 10,
                      background: "var(--panel-2)",
                      border: "1px solid var(--border)",
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 700, fontSize: 14 }}>
                        Readiness Score: {analysis.readiness_score}%{" "}
                        {analysis.is_sufficient ? "✅ Ready to Build" : "⚠️ Needs Clarification"}
                      </div>
                      <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 3 }}>
                        {analysis.understanding}
                      </div>
                    </div>
                    <div style={{ fontSize: 12, color: "var(--muted)" }}>
                      Stack: <strong>{analysis.stack.architecture_tier}</strong> ·{" "}
                      {analysis.stack.frontend}
                    </div>
                  </div>

                  {analysis.questions.length > 0 ? (
                    <div className="studio-field-grid">
                      {analysis.questions.map((q) => {
                        const selected = answers[q.id] || "";
                        return (
                          <div
                            key={q.id}
                            style={{
                              padding: 12,
                              borderRadius: 10,
                              border: "1px solid var(--border)",
                              background: "var(--panel-2)",
                              display: "flex",
                              flexDirection: "column",
                              gap: 8,
                            }}
                          >
                            <div style={{ fontWeight: 700, fontSize: 13 }}>{q.question}</div>
                            <div style={{ fontSize: 11, color: "var(--muted)" }}>{q.why}</div>
                            <div className="studio-chip-row">
                              {q.options.map((opt) => (
                                <button
                                  key={opt}
                                  type="button"
                                  className={`studio-chip ${selected === opt ? "active" : ""}`}
                                  onClick={() => onAnswerChange(q.id, opt)}
                                >
                                  {opt}
                                </button>
                              ))}
                              <button
                                type="button"
                                className="studio-chip"
                                onClick={() => {
                                  const rec = q.recommended || q.options[0] || "Let AI decide";
                                  onAnswerChange(q.id, rec);
                                  if (q.key) dispatch({ type: "DELEGATE_PATH", path: q.key });
                                }}
                              >
                                Let AI decide
                              </button>
                            </div>
                            <input
                              className="input"
                              style={{ fontSize: 12 }}
                              placeholder="Or type a custom answer..."
                              value={selected}
                              onChange={(e) => onAnswerChange(q.id, e.target.value)}
                            />
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="studio-issue-item" style={{ color: "#6ee7b7" }}>
                      No remaining ambiguities — all critical decisions are locked or answered.
                    </div>
                  )}
                </div>
              ) : (
                <p style={{ fontSize: 13, color: "var(--muted)", margin: 0 }}>
                  Click <strong>1. Analyze Requirements</strong> to validate your prompt + Studio
                  configuration with the Prompt Analyst, or click{" "}
                  <strong>Create & Start Run</strong> directly if you are happy with your Studio
                  plan.
                </p>
              )}

              <div
                style={{
                  marginTop: 16,
                  paddingTop: 14,
                  borderTop: "1px solid var(--border)",
                  display: "flex",
                  justifyContent: "flex-end",
                  gap: 10,
                }}
              >
                <button
                  type="button"
                  className="btn primary"
                  onClick={onLaunch}
                  disabled={busy || blockers.length > 0 || !prompt.trim()}
                >
                  {busy ? "Creating & Starting..." : "2. Create & Start Run"}
                </button>
              </div>
            </div>
          )}

          {/* Step Prev / Next Footer */}
          <div className="studio-nav-footer">
            <button
              type="button"
              className="btn secondary"
              disabled={step === 0}
              onClick={() => setStep((s) => Math.max(0, s - 1))}
            >
              ← Previous Step
            </button>
            {step < STEP_LABELS.length - 1 ? (
              <button
                type="button"
                className="btn primary"
                onClick={() => setStep((s) => Math.min(STEP_LABELS.length - 1, s + 1))}
              >
                Next: {STEP_LABELS[step + 1]} →
              </button>
            ) : (
              <button
                type="button"
                className="btn primary"
                onClick={onLaunch}
                disabled={busy || blockers.length > 0 || !prompt.trim()}
              >
                {busy ? "Launching..." : "Launch Build →"}
              </button>
            )}
          </div>
        </div>

        {/* Right Sticky Live Brief Rail */}
        <aside className="studio-rail">
          <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
            <strong style={{ fontSize: 13 }}>Live Compilation</strong>
            <span style={{ fontSize: 11, color: "var(--muted)" }}>
              ~{compiled.token_estimate} / 2000 tok
            </span>
          </div>
          <div className="studio-token-bar" title="Compiled brief token budget">
            <div
              className={`studio-token-fill ${tokenClass}`}
              style={{ width: `${tokenPct}%` }}
            />
          </div>

          <div className="studio-rail-tabs">
            <button
              type="button"
              className={`studio-rail-tab ${railTab === "plan" ? "active" : ""}`}
              onClick={() => setRailTab("plan")}
            >
              Plan ({compiled.page_plan.length})
            </button>
            <button
              type="button"
              className={`studio-rail-tab ${railTab === "brief" ? "active" : ""}`}
              onClick={() => setRailTab("brief")}
            >
              Brief
            </button>
            <button
              type="button"
              className={`studio-rail-tab ${railTab === "vault" ? "active" : ""}`}
              onClick={() => setRailTab("vault")}
            >
              Vault ({compiled.vault.slugs.length})
            </button>
            <button
              type="button"
              className={`studio-rail-tab ${railTab === "issues" ? "active" : ""}`}
              onClick={() => setRailTab("issues")}
            >
              Issues ({issues.length})
            </button>
          </div>

          {railTab === "plan" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {compiled.page_plan.map((rp) => (
                <div
                  key={rp.id}
                  style={{
                    padding: "7px 9px",
                    borderRadius: 8,
                    background: "var(--panel-2)",
                    border: "1px solid var(--border)",
                    fontSize: 12,
                  }}
                >
                  <div style={{ fontWeight: 700 }}>
                    {rp.title}{" "}
                    <code style={{ fontWeight: 400, color: "var(--muted)", fontSize: 11 }}>
                      {rp.file}
                    </code>
                  </div>
                  <div style={{ fontSize: 11, color: "var(--muted)", marginTop: 2 }}>
                    {rp.sections.length ? rp.sections.join(" · ") : "page blueprint layout"}
                  </div>
                </div>
              ))}
            </div>
          )}

          {railTab === "brief" && (
            <pre className="studio-brief-pre">{compiled.markdown}</pre>
          )}

          {railTab === "vault" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <div style={{ fontSize: 11, color: "var(--muted)" }}>
                Pinned zero-token blueprints injected before Architect runs:
              </div>
              <div className="studio-chip-row">
                {compiled.vault.slugs.map((s) => (
                  <span key={s} className="studio-pill">
                    {s}
                  </span>
                ))}
              </div>
              {compiled.vault.directives.length > 0 && (
                <div style={{ marginTop: 6 }}>
                  <div style={{ fontSize: 11, color: "var(--muted)", marginBottom: 4 }}>
                    Pack Directives:
                  </div>
                  {compiled.vault.directives.map((d, i) => (
                    <div
                      key={i}
                      style={{
                        fontSize: 11,
                        fontFamily: "monospace",
                        color: "#7dd3fc",
                        wordBreak: "break-all",
                      }}
                    >
                      {d.slug}
                      {d.page ? `@${d.page}` : ""}
                      {"{"}
                      {Object.entries(d.params)
                        .map(([k, v]) => `${k}=${String(v)}`)
                        .join(",")}
                      {"}"}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {railTab === "issues" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {issues.length === 0 ? (
                <div style={{ fontSize: 12, color: "#6ee7b7" }}>
                  No conflicts or repairs — configuration is clean.
                </div>
              ) : (
                issues.map((iss, idx) => (
                  <div key={idx} className={`studio-issue-item ${iss.severity}`}>
                    <strong>
                      [{iss.code} · {iss.severity}]
                    </strong>{" "}
                    {iss.message}
                  </div>
                ))
              )}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
