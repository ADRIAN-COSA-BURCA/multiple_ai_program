/**
 * Multi-Workspace Profile Registry (Architecture v2.0).
 *
 * Maps each Launcher Hub card & scoped creation route to its purpose-built composer,
 * allowed RunInspector tabs, draft storage key, and role visibility.
 */

import type { RunSummary } from "./api";

export type WorkspaceProfileId =
  | "static-web"
  | "dynamic-web"
  | "backend-api"
  | "mobile-app"
  | "database-studio"
  | "repo-refactor"
  | "code-inspector"
  | "master";

export type WorkspaceCategory = "build" | "tool" | "admin";

export type ComposerKind =
  | "static_studio"
  | "fullstack_studio"
  | "fullstack_api"
  | "mobile_composer"
  | "database_studio"
  | "repo_refactor"
  | "code_inspector"
  | "master";

export interface RunViewConfig {
  showPreviewTab: boolean;
  showIterateTab: boolean;
  showDatabaseTab: boolean;
  showDockerExport: boolean;
  showGitHubPush: boolean;
  showArtifactsTab: boolean;
  showDiffTab: boolean;
  showCheckpointsTab: boolean;
  defaultTab: "overview" | "preview" | "files" | "artifacts" | "diff" | "iterate";
}

export interface WorkspaceProfile {
  id: WorkspaceProfileId;
  title: string;
  shortTitle: string;
  tagline: string;
  description: string;
  badge: string;
  icon: string;
  category: WorkspaceCategory;
  composer: ComposerKind;
  route: string;
  accentHex: string;
  requiresAdmin?: boolean;
  draftStorageKey: string;
  runViewConfig: RunViewConfig;
  highlights: string[];
}

export const WORKSPACE_PROFILES: Record<WorkspaceProfileId, WorkspaceProfile> = {
  "static-web": {
    id: "static-web",
    title: "Static Website",
    shortTitle: "Static Web",
    tagline: "Marketing sites, portfolios, restaurants & landing pages",
    description:
      "Design bespoke multi-page static websites with curated palettes, typography, hero layouts, bento grids, and live instant preview.",
    badge: "Website Studio",
    icon: "🌐",
    category: "build",
    composer: "static_studio",
    route: "/create/static-web",
    accentHex: "#38bdf8",
    draftStorageKey: "factory:draft:static-web",
    runViewConfig: {
      showPreviewTab: true,
      showIterateTab: true,
      showDatabaseTab: false,
      showDockerExport: false,
      showGitHubPush: true,
      showArtifactsTab: true,
      showDiffTab: true,
      showCheckpointsTab: true,
      defaultTab: "preview",
    },
    highlights: ["Multi-page layouts", "Curated themes & fonts", "Instant live preview", "Visual polish & iterate"],
  },

  "dynamic-web": {
    id: "dynamic-web",
    title: "Dynamic Full-Stack App",
    shortTitle: "Full-Stack App",
    tagline: "Complete web apps with API, database, auth & admin panel",
    description:
      "Architect and generate full-stack applications with a live SQL database, RBAC authentication, public frontend, admin CRUD dashboard, and Docker stack.",
    badge: "Full-Stack Studio",
    icon: "⚡",
    category: "build",
    composer: "fullstack_studio",
    route: "/create/dynamic-web",
    accentHex: "#818cf8",
    draftStorageKey: "factory:draft:dynamic-web",
    runViewConfig: {
      showPreviewTab: true,
      showIterateTab: true,
      showDatabaseTab: true,
      showDockerExport: true,
      showGitHubPush: true,
      showArtifactsTab: true,
      showDiffTab: true,
      showCheckpointsTab: true,
      defaultTab: "overview",
    },
    highlights: ["4 Backend stacks", "Attach or generate SQL DB", "RBAC & Admin CRUD", "Docker Compose ready"],
  },

  "backend-api": {
    id: "backend-api",
    title: "Backend API Service",
    shortTitle: "Backend API",
    tagline: "REST & GraphQL microservices with database, auth & OpenAPI",
    description:
      "Generate production-hardened backend APIs (FastAPI, Express, NestJS, Django) wired to PostgreSQL/MySQL/SQLite, migrations, tests, and OpenAPI docs.",
    badge: "API Studio",
    icon: "⚙️",
    category: "build",
    composer: "fullstack_api",
    route: "/create/backend-api",
    accentHex: "#34d399",
    draftStorageKey: "factory:draft:backend-api",
    runViewConfig: {
      showPreviewTab: false,
      showIterateTab: true,
      showDatabaseTab: true,
      showDockerExport: true,
      showGitHubPush: true,
      showArtifactsTab: true,
      showDiffTab: true,
      showCheckpointsTab: true,
      defaultTab: "overview",
    },
    highlights: ["OpenAPI / Swagger", "JWT / API Key Auth", "SQL migrations & seeds", "Pytest / Jest test suite"],
  },

  "mobile-app": {
    id: "mobile-app",
    title: "Mobile App",
    shortTitle: "Mobile App",
    tagline: "Android (Kotlin), Flutter, and React Native / Expo apps",
    description:
      "Scaffold cross-platform or native mobile applications with clean navigation, state management, design tokens, and API integration.",
    badge: "Mobile Studio",
    icon: "📱",
    category: "build",
    composer: "mobile_composer",
    route: "/create/mobile-app",
    accentHex: "#f472b6",
    draftStorageKey: "factory:draft:mobile-app",
    runViewConfig: {
      showPreviewTab: false,
      showIterateTab: true,
      showDatabaseTab: false,
      showDockerExport: false,
      showGitHubPush: true,
      showArtifactsTab: true,
      showDiffTab: true,
      showCheckpointsTab: true,
      defaultTab: "overview",
    },
    highlights: ["Kotlin / Compose", "Flutter / Dart", "React Native / Expo", "Structured screens & nav"],
  },

  "database-studio": {
    id: "database-studio",
    title: "Database Studio",
    shortTitle: "Databases",
    tagline: "Visual ER schema designer, SQL DDL & seed data generator",
    description:
      "Design normalized MySQL, PostgreSQL, or SQLite schemas visually or from natural language, export DDL/migrations, and attach directly to Full-Stack apps.",
    badge: "Schema Tool",
    icon: "🗄️",
    category: "tool",
    composer: "database_studio",
    route: "/databases",
    accentHex: "#f59e0b",
    draftStorageKey: "factory:draft:database-studio",
    runViewConfig: {
      showPreviewTab: false,
      showIterateTab: false,
      showDatabaseTab: true,
      showDockerExport: false,
      showGitHubPush: false,
      showArtifactsTab: true,
      showDiffTab: false,
      showCheckpointsTab: false,
      defaultTab: "overview",
    },
    highlights: ["Interactive ER Diagram", "MySQL / Postgres / SQLite", "SQL DDL & Seed Export", "Reusable DB Contracts"],
  },

  "repo-refactor": {
    id: "repo-refactor",
    title: "Refactor Existing Repo",
    shortTitle: "Refactor",
    tagline: "Ingest local or Git repositories for AI audit & safe patching",
    description:
      "Analyze an existing codebase, generate a prioritized gap report, review proposed unified diffs at a human gate, and apply verified fixes.",
    badge: "Ingest & Patch",
    icon: "🔧",
    category: "tool",
    composer: "repo_refactor",
    route: "/refactor",
    accentHex: "#fb923c",
    draftStorageKey: "factory:draft:repo-refactor",
    runViewConfig: {
      showPreviewTab: false,
      showIterateTab: true,
      showDatabaseTab: false,
      showDockerExport: false,
      showGitHubPush: true,
      showArtifactsTab: true,
      showDiffTab: true,
      showCheckpointsTab: true,
      defaultTab: "diff",
    },
    highlights: ["Git URL or local path", "Gap analysis gate", "Scoped unified diffs", "Automated test verify"],
  },

  "code-inspector": {
    id: "code-inspector",
    title: "Code Inspector",
    shortTitle: "Inspector",
    tagline: "Instant single-file security, bug & performance audit",
    description:
      "Paste or upload any source file for specialist static analysis, health scoring, security diagnostics, and a one-click improved rewrite.",
    badge: "Quick Audit",
    icon: "🔍",
    category: "tool",
    composer: "code_inspector",
    route: "/inspector",
    accentHex: "#22d3ee",
    draftStorageKey: "factory:draft:code-inspector",
    runViewConfig: {
      showPreviewTab: false,
      showIterateTab: false,
      showDatabaseTab: false,
      showDockerExport: false,
      showGitHubPush: false,
      showArtifactsTab: false,
      showDiffTab: true,
      showCheckpointsTab: false,
      defaultTab: "diff",
    },
    highlights: ["Multi-language specialists", "Security & bug findings", "Health score 0–100", "Unified diff rewrite"],
  },

  master: {
    id: "master",
    title: "Master Operations",
    shortTitle: "Admin Master",
    tagline: "Unrestricted control plane, Docker fleet, Vault & all runs",
    description:
      "Full administrative workspace with unrestricted access to all runs, Docker container management, Knowledge Vault, LLM providers, and system settings.",
    badge: "Admin Only",
    icon: "🛡️",
    category: "admin",
    composer: "master",
    route: "/admin/master",
    accentHex: "#a855f7",
    requiresAdmin: true,
    draftStorageKey: "factory:draft:master",
    runViewConfig: {
      showPreviewTab: true,
      showIterateTab: true,
      showDatabaseTab: true,
      showDockerExport: true,
      showGitHubPush: true,
      showArtifactsTab: true,
      showDiffTab: true,
      showCheckpointsTab: true,
      defaultTab: "overview",
    },
    highlights: ["All workspaces & runs", "Docker Fleet Manager", "Knowledge Vault", "System & RBAC controls"],
  },
};

export const BUILD_PROFILES: WorkspaceProfile[] = [
  WORKSPACE_PROFILES["static-web"],
  WORKSPACE_PROFILES["dynamic-web"],
  WORKSPACE_PROFILES["backend-api"],
  WORKSPACE_PROFILES["mobile-app"],
];

export const TOOL_PROFILES: WorkspaceProfile[] = [
  WORKSPACE_PROFILES["database-studio"],
  WORKSPACE_PROFILES["repo-refactor"],
  WORKSPACE_PROFILES["code-inspector"],
];

export function isValidWorkspaceProfileId(value: string | null | undefined): value is WorkspaceProfileId {
  return Boolean(value && value in WORKSPACE_PROFILES);
}

/**
 * Resolve the best matching WorkspaceProfile for any historical or newly created Run.
 * Uses the persisted `workspace_profile` column first, then gracefully infers from `mode`.
 */
export function resolveProfileForRun(run: Pick<RunSummary, "workspace_profile" | "mode">): WorkspaceProfile {
  if (isValidWorkspaceProfileId(run.workspace_profile)) {
    return WORKSPACE_PROFILES[run.workspace_profile];
  }
  if (run.mode === "ingest_existing") {
    return WORKSPACE_PROFILES["repo-refactor"];
  }
  return WORKSPACE_PROFILES["static-web"];
}
