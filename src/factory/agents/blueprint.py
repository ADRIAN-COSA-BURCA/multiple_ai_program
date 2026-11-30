"""Engineering blueprints injected into the factory's AI coding agents.

Each constant is a focused, self-contained prompt section. ``select_blueprint``
composes only the sections relevant to a project to keep prompts token-efficient.
"""

from __future__ import annotations

import re

__all__ = [
    "ANDROID_MOBILE_BLUEPRINT",
    "DATABASE_BLUEPRINT",
    "ENGINEERING_BLUEPRINT",
    "FASTAPI_BLUEPRINT",
    "HOSTING_AWS_BLUEPRINT",
    "HOSTING_AZURE_BLUEPRINT",
    "HOSTING_BLUEPRINT",
    "HOSTING_LOCAL_BLUEPRINT",
    "INTERACTIVE_ANIMATED_BLUEPRINT",
    "JAVA_SPRING_BLUEPRINT",
    "MODERN_WEB_UI_BLUEPRINT",
    "NODE_TS_BLUEPRINT",
    "PHP_MYSQL_BLUEPRINT",
    "STATIC_SITE_BLUEPRINT",
    "select_blueprint",
]

ENGINEERING_BLUEPRINT = """\
## Engineering Blueprint (Clean Architecture)

### 3-Tier / 4-Tier Separation
- Presentation Tier -> API / Controller Tier -> Service / Business Logic Tier
  -> Data Access / Repository Tier. Dependencies point inward only.
- Controllers: parse, validate, delegate, shape responses. No business rules.
- Services: business rules and orchestration. No HTTP or SQL details.
- Repositories: all persistence. Return domain models, never raw rows.
- Small apps may merge API and Service into 3 tiers; keep the boundaries explicit.

### OOP & SOLID
- Single-responsibility classes; no god-files; target < 300 lines per module.
- Dependency injection via constructors/providers; depend on interfaces
  (Protocol / abstract base / interface), not concrete classes.
- Typed DTOs/schemas at every boundary; never pass raw dicts between tiers.
- Folder layout: `config/`, `models/`, `schemas/`, `repositories/`, `services/`,
  `routes/` (or `controllers/`), `utils/`, `tests/`.

### Security & Reliability
- Validate and sanitize all input at the boundary; reject unknown fields.
- Parameterized queries or ORM only; never build SQL from strings.
- CORS allowlist of explicit origins; never `*` with credentials.
- No hardcoded secrets: read env vars, ship `.env.example`, git-ignore `.env`.
- Centralized error handling: stable error JSON, no stack traces to clients.
- Structured logging (JSON or key=value) with request IDs; never log secrets/PII.
- Automated tests: happy path, validation failures, edge cases, auth failures.
- `README.md`: purpose, setup, run, test, env vars, project structure.
- Provide a `/health` endpoint for any long-running service.
"""

STATIC_SITE_BLUEPRINT = """\
## Static Website Blueprint
- Strictly NO backend and NO database. Plain files deployable to any static host.
- Semantic HTML5: `<header>`, `<nav>`, `<main>`, `<section>`, `<article>`,
  `<footer>`; one `<h1>` per page; logical heading order.
- Mobile-first responsive CSS using Grid and Flexbox; fluid type with `clamp()`.
- CSS Custom Properties as design tokens (color, spacing, type scale, radius,
  shadow) declared once in `:root`; no magic numbers.
- WCAG AA: contrast >= 4.5:1, visible focus states, full keyboard navigation,
  skip link, meaningful `alt` text, ARIA only where native HTML falls short.
- SEO: unique `<title>` and meta description, canonical link, OpenGraph and
  Twitter tags, `robots.txt`, `sitemap.xml`, JSON-LD where relevant.
- Core Web Vitals: responsive images with `srcset`, `loading="lazy"`, explicit
  width/height (no CLS), preload critical font/CSS, `font-display: swap`,
  minimal blocking JS (`defer`).
- Classic Vanilla JS (IIFE + `defer`, NO `<script type="module">` on static
  sites so pages work identically via `file://` double-click and Live Preview).
- Layout: `frontend/index.html`, `frontend/assets/{css,js,images,fonts}/`, and
  `frontend/css/` split into tokens, base, layout, components.
"""

INTERACTIVE_ANIMATED_BLUEPRINT = """\
## Interactive & Animated Website Blueprint
- Animate only GPU-composited properties: `transform` and `opacity`. Never
  animate `top`, `left`, `width`, `height` or `box-shadow` in hot paths.
- Scroll reveals via `IntersectionObserver` (unobserve after reveal); no
  scroll-position polling.
- Choose the lightest tool: CSS `@keyframes`/transitions first, then the View
  Transitions API for page/state changes, then GSAP for timelines, and
  Canvas or SVG for micro-interactions and generative visuals.
- Mandatory fallback:
  `@media (prefers-reduced-motion: reduce) { * { animation: none !important;
  transition: none !important; scroll-behavior: auto !important; } }`
  and a JS check via `matchMedia` before starting any motion.
- Performance budget: 60fps (16.6ms/frame); use `requestAnimationFrame`;
  debounce `resize`/`input`, throttle `scroll`/`pointermove`; passive listeners;
  `will-change` only briefly; pause off-screen and hidden-tab animation.
- Architecture: animation controllers (classes/modules) are separate from DOM
  state; they take elements via constructor, expose `start/stop/destroy`, and
  clean up listeners and observers.
- Interactive content stays usable without motion and with keyboard only.
"""

MODERN_WEB_UI_BLUEPRINT = """\
## Modern Frontend / SPA / SSR Blueprint
- Stack: Next.js (App Router) + React 19 + TypeScript `strict: true`, or
  Vite + React for pure SPAs. Prefer Server Components; add `"use client"`
  only where interactivity requires it.
- Feature-based structure: `src/features/<feature>/{components,hooks,api,types}`,
  shared UI in `src/components/ui`, shared code in `src/lib`.
- Typed API client layer: one module wraps `fetch`, base URL from env, typed
  request/response, error normalization, abort/timeout. No fetch in components.
- Every data view renders explicit `loading`, `error`, `empty` and `success`
  states; errors are actionable and retryable.
- Forms: schema validation (Zod) shared with the API contract, inline field
  errors, disabled submit while pending, accessible labels and `aria-live`.
- State: local state first; server state via TanStack Query or RSC fetching;
  global client state only when truly shared (Context or Zustand).
- Quality: ESLint + Prettier, error boundaries, no `any`, accessible
  components, Vitest + Testing Library, Playwright for critical flows.
"""

FASTAPI_BLUEPRINT = """\
## Python / FastAPI Blueprint
- Python 3.12, FastAPI, Pydantic v2 (`BaseModel`, `model_config`, `Field`).
- SQLAlchemy 2.0 typed style (`Mapped`, `mapped_column`), async engine or a
  clean per-request session via `Depends`; Alembic for every schema change.
- Layout: `app/{main.py,config.py,deps.py,models/,schemas/,repositories/,
  services/,routers/}`. Routers stay thin.
- Service and Repository classes receive their session/repo by injection;
  Pydantic schemas separate Create/Update/Read; never return ORM models.
- Settings via `pydantic-settings` from env; `lifespan` for startup/shutdown.
- Global exception handlers return a consistent error schema; `/health` route.
- Tests: `pytest` + `httpx` `TestClient`/`AsyncClient`, dependency overrides,
  in-memory SQLite fixtures. Tooling: Ruff, mypy.
"""

NODE_TS_BLUEPRINT = """\
## Node.js / TypeScript Blueprint
- Strict TypeScript (`strict`, `noUncheckedIndexedAccess`), ESM, Node 22 LTS.
- Framework: Express, Fastify or NestJS (keep the one the project uses).
- Zod validates body, query and params at the edge; infer types from schemas.
- ORM: Prisma or Drizzle with versioned migrations; no raw string SQL.
- Layering: Controller -> Service -> Repository; wire dependencies in a
  composition root (or Nest modules); no singletons importing each other.
- Config via validated env (Zod); central error middleware; pino logging;
  `/health` endpoint; graceful shutdown on SIGTERM.
- Tests: Vitest or Jest, supertest for routes, mocked repositories for services.
"""

PHP_MYSQL_BLUEPRINT = """\
## PHP 8.3+ / MySQL Blueprint
- Every file starts with `declare(strict_types=1);`; typed properties, enums,
  `readonly` classes, constructor promotion.
- PSR-4 autoloading in `composer.json` (e.g. `"App\\\\": "src/"`); no manual
  `require` chains beyond the front controller.
- Layout: `public/index.php` (only web-exposed dir), `src/{Controllers,Services,
  Repositories,Models,Http,Config}`, `tests/`, `.env.example`.
- OOP Controllers -> Services -> Repositories; inject via constructors or a
  small PSR-11 container.
- PDO with prepared statements ONLY, `ERRMODE_EXCEPTION`, `utf8mb4`; never
  interpolate user input into SQL.
- JSON API responses with correct status codes and a uniform error shape;
  escape output (`htmlspecialchars`) for any HTML.
- Sessions/cookies: `HttpOnly`, `Secure`, `SameSite`; passwords via
  `password_hash`. Tests: PHPUnit.
"""

JAVA_SPRING_BLUEPRINT = """\
## Java 21+ / Spring Boot Blueprint
- Java 21, Spring Boot 3.x, Maven or Gradle (Kotlin DSL).
- DTOs as `record` types; Bean Validation (`@Valid`, `@NotBlank`, `@Size`);
  map entities to DTOs explicitly (MapStruct or hand-written).
- Layers: `@RestController` -> `@Service` -> `@Repository` (Spring Data JPA).
  Constructor injection only; `@Transactional` on service methods.
- Packages by feature: `com.example.app.<feature>.{web,service,repo,domain}`.
- Schema via Flyway or Liquibase; `spring.jpa.hibernate.ddl-auto=validate`.
- `@RestControllerAdvice` for uniform errors (RFC 7807 `ProblemDetail`);
  Actuator `/actuator/health`; config in `application.yml` with profiles.
- Tests: JUnit 5, Mockito, `MockMvc`, Testcontainers when a DB is needed.
"""

DATABASE_BLUEPRINT = """\
## Database & Persistence Blueprint
- Pick the profile from requirements:
  - Stateless / no-DB mode: if nothing must persist, use no database at all.
  - Local dev: SQLite (file or in-memory for tests).
  - Production: MySQL 8.4 (`utf8mb4`, `utf8mb4_0900_ai_ci`) or PostgreSQL 16+.
- Keep the schema portable; access it only through the Repository tier.
- All schema changes via migrations (Alembic, Prisma/Drizzle, Flyway,
  Liquibase, or versioned SQL); never hand-edit production schema.
- Define primary keys, foreign keys with explicit `ON DELETE` behavior,
  `NOT NULL` and `UNIQUE` constraints, and indexes for every FK and filter/sort column.
- Store timestamps in UTC (`created_at`, `updated_at`); convert at the edge.
- Money as integer minor units or `DECIMAL`; never floats.
- Pooling configured explicitly; transactions wrap multi-step writes;
  seed data in a separate script; back up before destructive migrations.
"""

HOSTING_LOCAL_BLUEPRINT = """\
## Hosting: Local / Docker Compose
- Multi-stage `Dockerfile`: build stage then slim runtime; pinned base image
  tags; non-root `USER`; `HEALTHCHECK`; only runtime artifacts copied.
- `docker-compose.yml`: app + db services, named volumes, `depends_on` with
  `condition: service_healthy`, healthchecks on every service, env via
  `env_file`.
- Ship `.env.example` and `.dockerignore` (`.git`, `node_modules`, `.env`,
  caches, tests artifacts).
- One command to run: `docker compose up --build`; document it in the README.
"""

HOSTING_AZURE_BLUEPRINT = """\
## Hosting: Microsoft Azure
- Static/SPA: Azure Static Web Apps (`staticwebapp.config.json` for routes).
- APIs/containers: Azure App Service or Azure Container Apps; image from
  Azure Container Registry.
- Data: Azure Database for MySQL/PostgreSQL Flexible Server, private
  networking where possible, TLS enforced.
- Secrets: Managed Identity + Azure Key Vault references; no secrets in
  code, images or pipelines.
- Expose `/health` and wire it as the readiness/liveness probe.
- Infrastructure as code: `azure.yaml` (azd) or Bicep modules; Application
  Insights for logs and traces; GitHub Actions for CI/CD.
"""

HOSTING_AWS_BLUEPRINT = """\
## Hosting: AWS
- Static/SPA: S3 (private bucket) + CloudFront with Origin Access Control,
  HTTPS only, SPA fallback to `index.html`.
- APIs/containers: ECS Fargate or App Runner from an ECR image behind an ALB.
- Data: Amazon RDS (MySQL/PostgreSQL), private subnets, encryption at rest,
  automated backups.
- Security: IAM least-privilege task roles; secrets in AWS Secrets Manager or
  SSM Parameter Store; no long-lived access keys.
- Expose `/health` for ALB/App Runner health checks.
- IaC via CDK, Terraform or CloudFormation; CloudWatch logs and alarms.
"""

HOSTING_CLOUD_EDGE_BLUEPRINT = """\
## Hosting: Cloud Edge & Serverless (Cloudflare / Vercel / Netlify / Supabase / Firebase)
- Static/JAMstack & SSR: Cloudflare Pages (`wrangler.toml`), Vercel (`vercel.json`),
  or Netlify (`netlify.toml`) with clean redirects, security headers, and preview deploys.
- Serverless APIs / BaaS: Cloudflare Workers, Vercel Functions, Supabase (Postgres + Auth +
  Storage + RLS policies), or Firebase (Auth + Firestore + Security Rules).
- Secrets & config: never embed service-role keys or API secrets in client bundles; ship
  `.env.example` clearly separating public client vars (`NEXT_PUBLIC_*`/`VITE_*`) from server
  secrets.
"""

HOSTING_BLUEPRINT = "\n\n".join(
    (
        HOSTING_LOCAL_BLUEPRINT,
        HOSTING_AZURE_BLUEPRINT,
        HOSTING_AWS_BLUEPRINT,
        HOSTING_CLOUD_EDGE_BLUEPRINT,
    )
)

ANDROID_MOBILE_BLUEPRINT = """\
## Android Mobile Blueprint
- Kotlin + Jetpack Compose + Material 3; single-activity, Navigation Compose.
- MVVM + Clean Architecture:
  UI (Composable Screens) -> ViewModel exposing `StateFlow<UiState>`
  -> UseCases -> Repository -> Room (local) / Retrofit + OkHttp (remote).
- Layout: `ui/<feature>`, `domain/{model,usecase,repository}`,
  `data/{local,remote,repository}`, `di/`.
- Hilt for dependency injection; interfaces in `domain`, implementations in `data`.
- UI state is one immutable sealed/data class per screen
  (`Loading`, `Error`, `Empty`, `Success`); collect with
  `collectAsStateWithLifecycle`; hoist state; one-way data flow.
- Offline-first: Room is the single source of truth; the repository syncs
  remote -> local and the UI observes local `Flow`.
- Gradle Kotlin DSL (`build.gradle.kts`) with a version catalog
  (`libs.versions.toml`); R8 minification on release.
- Tests: JUnit + Turbine + MockK for ViewModels/UseCases; Compose UI tests
  with `createComposeRule`. No secrets in the APK; use `local.properties`.
"""

REACT_NATIVE_MOBILE_BLUEPRINT = """\
## Cross-Platform Mobile Blueprint (React Native + Expo + TypeScript)
- Expo SDK + React Native + strict TypeScript (`tsconfig.json`), Expo Router (file-based
  navigation under `app/`) or React Navigation.
- Layered structure: `app/` (screens/layouts), `src/features/<feature>/{components,hooks,api}`,
  `src/services/` (typed fetch/API client), `src/store/` (Zustand or Context), `src/theme/`.
- Persistence & security: `expo-secure-store` for tokens/secrets, `AsyncStorage` or SQLite
  for non-sensitive offline cache; never store secrets in AsyncStorage.
- Responsive layouts with `SafeAreaView`, FlatList virtualization, accessible labels
  (`accessibilityLabel`, `accessibilityRole`), and explicit loading/error/empty states.
- Ship `package.json`, `app.json`, `tsconfig.json`, `.env.example`, Jest + Testing Library
  tests, and `README.md` with `npx expo start` instructions.
"""

FLUTTER_MOBILE_BLUEPRINT = """\
## Cross-Platform Mobile Blueprint (Flutter + Dart)
- Flutter 3 + Dart 3 (null-safe) with Material 3 theming (`ThemeData.from` / light & dark).
- Clean Architecture per feature: `lib/features/<feature>/{data,domain,presentation}` plus
  `lib/core/{network,theme,router,storage}`.
- State management: Riverpod (`AsyncValue` for loading/error/data) or Bloc; declarative
  routing with `go_router`.
- Persistence & security: `flutter_secure_storage` for credentials/tokens, `dio` for typed
  HTTP requests, `shared_preferences` or `drift`/`hive` for local cache.
- Ship `pubspec.yaml`, `lib/main.dart`, widget/unit tests under `test/`, and `README.md`
  with `flutter pub get`, `flutter test`, and `flutter run` instructions.
"""

_STATIC_HINTS = (
    r"\bstatic\b",
    r"\blanding\b",
    r"\bportfolio\b",
    r"\bbrochure\b",
    r"\bmarketing\b",
    r"\bblog\b",
    r"\bhtml\b",
)
_ANIM_HINTS = (
    r"\banim",
    r"\binteractive\b",
    r"\bgames?\b",
    r"\bcanvas\b",
    r"\bgsap\b",
    r"\b3d\b",
    r"\bmotion\b",
    r"\bparallax\b",
)
_UI_HINTS = (
    r"\bnext\.?js\b",
    r"\breact\b",
    r"\bspa\b",
    r"\bssr\b",
    r"\bvite\b",
    r"\bfrontend\b",
    r"\bweb ?app\b",
    r"\bdashboard\b",
)
_ANDROID_HINTS = (r"\bandroid\b", r"\bkotlin\b", r"\bjetpack\b")
_REACT_NATIVE_HINTS = (r"\breact[\s-]?native\b", r"\bexpo\b")
_FLUTTER_HINTS = (r"\bflutter\b", r"\bdart\b")
_CLOUD_EDGE_HINTS = (
    r"\bcloudflare\b",
    r"\bvercel\b",
    r"\bnetlify\b",
    r"\bsupabase\b",
    r"\bfirebase\b",
)
_PY_HINTS = (r"\bfastapi\b", r"\bpython\b", r"\bpydantic\b", r"\bsqlalchemy\b")
_NODE_HINTS = (
    r"\bnode(\.?js)?\b",
    r"\bexpress\b",
    r"\bfastify\b",
    r"\bnestjs\b",
    r"\bprisma\b",
    r"\bdrizzle\b",
)
_PHP_HINTS = (r"\bphp\b", r"\blaravel\b", r"\bcomposer\b")
_JAVA_HINTS = (r"\bjava\b", r"\bspring boot\b", r"\bspring\b")
_STATELESS_HINTS = (r"\bstateless\b", r"\bno[ -]?db\b", r"\bno database\b")
_LOCAL_HOST_HINTS = (r"\blocal\b", r"\bdocker\b", r"\bcompose\b")
_AZURE_HOST_HINTS = (r"\bazure\b",)
_AWS_HOST_HINTS = (r"\baws\b", r"\bamazon\b")


def _has(text: str, hints: tuple[str, ...]) -> bool:
    """Return True if any word-boundary regex hint matches ``text``."""
    return any(re.search(hint, text, re.IGNORECASE) for hint in hints)


def _hosting_sections(host: str) -> list[str]:
    """Map a hosting string to the matching hosting blueprint sections."""
    sections: list[str] = []
    if _has(host, _AZURE_HOST_HINTS):
        sections.append(HOSTING_AZURE_BLUEPRINT)
    if _has(host, _AWS_HOST_HINTS):
        sections.append(HOSTING_AWS_BLUEPRINT)
    if _has(host, _CLOUD_EDGE_HINTS):
        sections.append(HOSTING_CLOUD_EDGE_BLUEPRINT)
    if not sections or _has(host, _LOCAL_HOST_HINTS):
        sections.insert(0, HOSTING_LOCAL_BLUEPRINT)
    return sections


def select_blueprint(app_type: str = "", stack: str = "", hosting: str = "local") -> str:
    """Compose only the blueprint sections relevant to the given project."""
    app = (app_type or "").lower()
    stk = (stack or "").lower()
    host = (hosting or "local").lower()
    text = f"{app} {stk}"

    has_py = _has(text, _PY_HINTS)
    has_php = _has(text, _PHP_HINTS)
    has_java = _has(text, _JAVA_HINTS)
    has_node = _has(text, _NODE_HINTS) and not (has_py or has_php or has_java)
    has_backend = has_py or has_php or has_java or has_node

    mobile_section: str | None = None
    if _has(text, _REACT_NATIVE_HINTS):
        mobile_section = REACT_NATIVE_MOBILE_BLUEPRINT
    elif _has(text, _FLUTTER_HINTS):
        mobile_section = FLUTTER_MOBILE_BLUEPRINT
    elif _has(text, _ANDROID_HINTS):
        mobile_section = ANDROID_MOBILE_BLUEPRINT

    if mobile_section is not None and not has_backend:
        return "\n\n".join((ENGINEERING_BLUEPRINT, mobile_section))

    has_ui = _has(text, _UI_HINTS)
    wants_anim = _has(text, _ANIM_HINTS)
    is_static = _has(text, _STATIC_HINTS) or (wants_anim and not has_backend and not has_ui)
    is_static = is_static and not has_backend and mobile_section is None

    sections: list[str] = [ENGINEERING_BLUEPRINT]
    if mobile_section is not None:
        sections.append(mobile_section)
    if is_static:
        sections.append(STATIC_SITE_BLUEPRINT)
    if wants_anim:
        sections.append(INTERACTIVE_ANIMATED_BLUEPRINT)
    if has_ui and not is_static:
        sections.append(MODERN_WEB_UI_BLUEPRINT)
    if has_py:
        sections.append(FASTAPI_BLUEPRINT)
    if has_node:
        sections.append(NODE_TS_BLUEPRINT)
    if has_php:
        sections.append(PHP_MYSQL_BLUEPRINT)
    if has_java:
        sections.append(JAVA_SPRING_BLUEPRINT)

    stateless = _has(text, _STATELESS_HINTS)
    if (has_backend or "database" in text) and not is_static and not stateless:
        sections.append(DATABASE_BLUEPRINT)

    sections.extend(_hosting_sections(host))
    return "\n\n".join(dict.fromkeys(sections)) + "\n"
