/**
 * Project Studio React state reducer: handles Auto/Locked edits, domain switching
 * with 1-level undo, custom pages, and merging AI analysis responses.
 */

import {
  buildDefaultConfig,
  detectDomainFromPrompt,
  resolveStudioConfig,
} from "./studio-compiler";
import {
  DomainFieldValue,
  DomainId,
  PagePlanItem,
  SectionId,
  StudioAnalysis,
  WebsiteStudioConfig,
  autoVal,
  lockedVal,
} from "./studio-types";

export interface StudioState {
  config: WebsiteStudioConfig;
  undoSnapshot: {
    config: WebsiteStudioConfig;
    previousDomain: DomainId;
  } | null;
  lastDetectedPromptDomain: DomainId | null;
}

export type StudioAction =
  | { type: "RESET"; domainId?: DomainId }
  | { type: "LOAD_SAVED"; config: WebsiteStudioConfig }
  | { type: "SYNC_PROMPT_DOMAIN"; prompt: string }
  | { type: "SWITCH_DOMAIN"; domainId: DomainId; lock?: boolean }
  | { type: "UNDO_SWITCH" }
  | { type: "DISMISS_UNDO" }
  | { type: "SET_FIELD"; path: string; value: unknown }
  | { type: "SET_AUTO"; path: string }
  | { type: "SET_EXTRA"; key: string; value: DomainFieldValue }
  | { type: "SET_EXTRA_AUTO"; key: string }
  | { type: "TOGGLE_PAGE"; pageId: string; enabled: boolean }
  | { type: "SET_PAGE_TITLE"; pageId: string; title: string }
  | { type: "SET_PAGE_SECTIONS"; pageId: string; sections: SectionId[] }
  | { type: "SET_PAGE_AUTO"; pageId: string }
  | { type: "ADD_CUSTOM_PAGE"; title: string; slug: string; sections?: SectionId[] }
  | { type: "REMOVE_CUSTOM_PAGE"; pageId: string }
  | { type: "DELEGATE_PATH"; path: string }
  | { type: "APPLY_ANALYSIS"; studio: StudioAnalysis };

function clone<T>(v: T): T {
  return JSON.parse(JSON.stringify(v)) as T;
}

function setByPath(obj: Record<string, unknown>, path: string, nextVal: unknown): void {
  const parts = path.split(".");
  let cur: Record<string, unknown> = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    const key = parts[i];
    if (!(key in cur) || typeof cur[key] !== "object" || cur[key] === null) return;
    cur = cur[key] as Record<string, unknown>;
  }
  cur[parts[parts.length - 1]] = nextVal;
}

function getByPath(obj: Record<string, unknown>, path: string): unknown {
  const parts = path.split(".");
  let cur: unknown = obj;
  for (const key of parts) {
    if (!cur || typeof cur !== "object" || !(key in (cur as Record<string, unknown>))) {
      return undefined;
    }
    cur = (cur as Record<string, unknown>)[key];
  }
  return cur;
}

export function createInitialStudioState(domainId: DomainId = "custom"): StudioState {
  return {
    config: buildDefaultConfig(domainId),
    undoSnapshot: null,
    lastDetectedPromptDomain: null,
  };
}

export function studioReducer(state: StudioState, action: StudioAction): StudioState {
  switch (action.type) {
    case "RESET": {
      return createInitialStudioState(action.domainId ?? "custom");
    }

    case "LOAD_SAVED": {
      return {
        ...state,
        config: clone(action.config),
        undoSnapshot: null,
      };
    }

    case "SYNC_PROMPT_DOMAIN": {
      if (state.config.domain.selection.id.mode === "locked") return state;
      const det = detectDomainFromPrompt(action.prompt);
      if (det.id === "custom" || det.id === state.config.domain.selection.id.value) {
        return state;
      }
      const next = switchDomainPreservingLocks(state.config, det.id, false, det.confidence);
      return {
        ...state,
        config: next,
        lastDetectedPromptDomain: det.id,
      };
    }

    case "SWITCH_DOMAIN": {
      const prevDomain = state.config.domain.selection.id.value;
      const next = switchDomainPreservingLocks(
        state.config,
        action.domainId,
        action.lock !== false,
        null
      );
      return {
        ...state,
        config: next,
        undoSnapshot:
          prevDomain !== action.domainId
            ? { config: clone(state.config), previousDomain: prevDomain }
            : state.undoSnapshot,
      };
    }

    case "UNDO_SWITCH": {
      if (!state.undoSnapshot) return state;
      return {
        ...state,
        config: clone(state.undoSnapshot.config),
        undoSnapshot: null,
      };
    }

    case "DISMISS_UNDO": {
      return { ...state, undoSnapshot: null };
    }

    case "SET_FIELD": {
      const next = clone(state.config);
      setByPath(next as unknown as Record<string, unknown>, action.path, lockedVal(action.value));
      return { ...state, config: next };
    }

    case "SET_AUTO": {
      const next = clone(state.config);
      const def = buildDefaultConfig(
        next.domain.selection.id.value,
        next.identity.locale.value
      );
      const defField = getByPath(def as unknown as Record<string, unknown>, action.path);
      if (defField !== undefined) {
        setByPath(next as unknown as Record<string, unknown>, action.path, clone(defField));
      }
      return { ...state, config: next };
    }

    case "SET_EXTRA": {
      const next = clone(state.config);
      next.domain.extras[action.key] = lockedVal(action.value);
      return { ...state, config: next };
    }

    case "SET_EXTRA_AUTO": {
      const next = clone(state.config);
      const def = buildDefaultConfig(
        next.domain.selection.id.value,
        next.identity.locale.value
      );
      if (action.key in def.domain.extras) {
        next.domain.extras[action.key] = clone(def.domain.extras[action.key]);
      }
      return { ...state, config: next };
    }

    case "TOGGLE_PAGE": {
      const next = clone(state.config);
      const target = next.pages.items.find((p) => p.id === action.pageId);
      if (target) {
        target.enabled = lockedVal(action.enabled);
      }
      return { ...state, config: next };
    }

    case "SET_PAGE_TITLE": {
      const next = clone(state.config);
      const target = next.pages.items.find((p) => p.id === action.pageId);
      if (target) {
        target.title = lockedVal(action.title);
      }
      return { ...state, config: next };
    }

    case "SET_PAGE_SECTIONS": {
      const next = clone(state.config);
      const target = next.pages.items.find((p) => p.id === action.pageId);
      if (target) {
        target.sections = lockedVal([...action.sections]);
      }
      return { ...state, config: next };
    }

    case "SET_PAGE_AUTO": {
      const next = clone(state.config);
      const def = buildDefaultConfig(
        next.domain.selection.id.value,
        next.identity.locale.value
      );
      const idx = next.pages.items.findIndex((p) => p.id === action.pageId);
      const defPage = def.pages.items.find((p) => p.id === action.pageId);
      if (idx >= 0 && defPage) {
        next.pages.items[idx] = clone(defPage);
      }
      return { ...state, config: next };
    }

    case "ADD_CUSTOM_PAGE": {
      const next = clone(state.config);
      const cleanSlug =
        action.slug
          .trim()
          .toLowerCase()
          .replace(/\.html$/i, "")
          .replace(/[^a-z0-9-]+/g, "-")
          .replace(/^-+|-+$/g, "") || `page-${Date.now() % 1000}`;
      const newPage: PagePlanItem = {
        id: `custom_${cleanSlug}`,
        kind: "custom",
        slug: cleanSlug,
        title: lockedVal(action.title.trim() || "Custom Page"),
        purpose: "",
        enabled: lockedVal(true),
        sections: lockedVal(action.sections ?? ["intro", "feature_cards"]),
      };
      next.pages.items.push(newPage);
      return { ...state, config: next };
    }

    case "REMOVE_CUSTOM_PAGE": {
      const next = clone(state.config);
      next.pages.items = next.pages.items.filter(
        (p) => !(p.kind === "custom" && p.id === action.pageId)
      );
      return { ...state, config: next };
    }

    case "DELEGATE_PATH": {
      const next = clone(state.config);
      if (!next.clarifications.delegated_paths.includes(action.path)) {
        next.clarifications.delegated_paths.push(action.path);
      }
      return { ...state, config: next };
    }

    case "APPLY_ANALYSIS": {
      return {
        ...state,
        config: clone(action.studio.config),
      };
    }

    default:
      return state;
  }
}

/**
 * Switch domain while keeping all user-locked universal fields (identity, theme,
 * header, footer, custom pages, locked standard pages) intact.
 */
function switchDomainPreservingLocks(
  prev: WebsiteStudioConfig,
  nextDomain: DomainId,
  lockDomain: boolean,
  confidence: number | null
): WebsiteStudioConfig {
  const fresh = buildDefaultConfig(nextDomain, prev.identity.locale.value);
  fresh.domain.selection.id = lockDomain ? lockedVal(nextDomain) : autoVal(nextDomain, "ai");
  fresh.domain.selection.confidence = confidence;

  // Preserve locked identity, header, layout, footer, theme fields
  const copyLocked = (
    srcGroup: Record<string, unknown>,
    dstGroup: Record<string, unknown>
  ) => {
    for (const [k, v] of Object.entries(srcGroup)) {
      if (v && typeof v === "object" && "mode" in v && (v as { mode: string }).mode === "locked") {
        dstGroup[k] = clone(v);
      }
    }
  };

  copyLocked(
    prev.identity as unknown as Record<string, unknown>,
    fresh.identity as unknown as Record<string, unknown>
  );
  copyLocked(
    prev.header as unknown as Record<string, unknown>,
    fresh.header as unknown as Record<string, unknown>
  );
  copyLocked(
    prev.layout as unknown as Record<string, unknown>,
    fresh.layout as unknown as Record<string, unknown>
  );
  copyLocked(
    prev.footer as unknown as Record<string, unknown>,
    fresh.footer as unknown as Record<string, unknown>
  );
  copyLocked(
    prev.theme as unknown as Record<string, unknown>,
    fresh.theme as unknown as Record<string, unknown>
  );

  // Preserve locked standard page toggles/titles/sections & all custom pages
  for (const prevP of prev.pages.items) {
    if (prevP.kind === "custom") {
      fresh.pages.items.push(clone(prevP));
      continue;
    }
    const freshP = fresh.pages.items.find((p) => p.id === prevP.id);
    if (!freshP) continue;
    if (prevP.enabled.mode === "locked") freshP.enabled = clone(prevP.enabled);
    if (prevP.title.mode === "locked") freshP.title = clone(prevP.title);
    if (prevP.sections.mode === "locked") freshP.sections = clone(prevP.sections);
  }

  fresh.clarifications = clone(prev.clarifications);
  return resolveStudioConfig(fresh).resolved;
}
