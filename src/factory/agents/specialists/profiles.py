"""Domain-specialized expert profiles for dynamic agent routing.

Each ``SpecialistProfile`` encapsulates deep language/framework standards,
security checklists, and inspection rules for a cohesive engineering domain
(keeping tightly coupled layers like HTML/CSS/JS together while giving each
stack its own dedicated expert brain).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SpecialistDomain = Literal["backend", "frontend", "mobile", "database", "devops", "general"]


@dataclass(frozen=True, slots=True)
class SpecialistProfile:
    """Deep domain knowledge pack dynamically activated by factory agents."""

    id: str
    name: str
    domain: SpecialistDomain
    languages: tuple[str, ...]
    extensions: tuple[str, ...]
    keywords: tuple[str, ...]
    build_instructions: str
    inspection_checklist: str
    security_rules: str


PYTHON_BACKEND_SPECIALIST = SpecialistProfile(
    id="python_backend",
    name="Python Backend Specialist",
    domain="backend",
    languages=("python",),
    extensions=(".py",),
    keywords=(
        "python", "fastapi", "django", "flask", "sqlalchemy", "pydantic", "alembic", "pytest",
    ),
    build_instructions=(
        "PYTHON BACKEND EXPERT STANDARDS:\n"
        "- Target Python 3.12+ with full type annotations (PEP 604 `X | Y`, generics).\n"
        "- Never use mutable default arguments (`=[]`, `={}`); default to `None`.\n"
        "- Use `decimal.Decimal` (or integer minor units) for currency/financial arithmetic.\n"
        "- Always use timezone-aware UTC datetimes (`datetime.now(timezone.utc)`); never mix "
        "naive and aware datetimes.\n"
        "- Use Pydantic v2 schemas for boundary validation and SQLAlchemy 2.0 `Mapped` models "
        "with explicit session lifecycle management.\n"
        "- Provide clean pytest tests with isolated fixtures and dependency overrides."
    ),
    inspection_checklist=(
        "PYTHON INSPECTION CHECKLIST:\n"
        "- Check for mutable default arguments, late-binding closures in loops, bare `except:`, "
        "unclosed file/DB resources, and naive vs aware `datetime` comparisons.\n"
        "- Verify division-by-zero guards, `KeyError`/`AttributeError` on optional dicts, and "
        "floating-point drift in financial math.\n"
        "- Check async code for blocking I/O inside `async def` functions."
    ),
    security_rules=(
        "PYTHON SECURITY RULES:\n"
        "- Never use `eval()`, `exec()`, `pickle.loads()`, or `yaml.load()` without `SafeLoader`.\n"
        "- Never use `subprocess` with `shell=True` on untrusted input.\n"
        "- Parameterize all SQL queries; never format SQL strings with f-strings or `%`.\n"
        "- Use `secrets.token_urlsafe` / `hmac.compare_digest` for tokens and Argon2id/bcrypt "
        "for password hashing."
    ),
)

PHP_BACKEND_SPECIALIST = SpecialistProfile(
    id="php_backend",
    name="PHP Backend Specialist",
    domain="backend",
    languages=("php",),
    extensions=(".php", ".phtml"),
    keywords=("php", "laravel", "symfony", "composer", "pdo", "phpunit", "blade"),
    build_instructions=(
        "PHP 8.2+ BACKEND EXPERT STANDARDS:\n"
        "- Start every PHP file with `declare(strict_types=1);` and PSR-4 namespaces.\n"
        "- Use PHP 8 constructor property promotion, typed properties, `readonly` classes, "
        "and `DateTimeImmutable` for date/time logic.\n"
        "- Use PDO with `PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION` and prepared statements "
        "exclusively; wrap multi-statement writes in `beginTransaction()`/`commit()`/"
        "`rollBack()`.\n"
        "- Keep `public/index.php` as the sole web-exposed entry point; never leave debug "
        "`var_dump()`, `print_r()`, or `echo` traces in service/repository code."
    ),
    inspection_checklist=(
        "PHP INSPECTION CHECKLIST:\n"
        "- Check missing semicolons, missing `$` variable sigils, unclosed braces, loose `==`/`!=` "
        "comparisons (prefer `===`/`!==`), and undefined array keys.\n"
        "- Flag any leftover debug output (`var_dump`, `dd`, `echo`) or dead code.\n"
        "- Verify multi-table DB mutations use transactions and check `$db->inTransaction()` on "
        "rollback."
    ),
    security_rules=(
        "PHP SECURITY RULES:\n"
        "- Zero SQL string interpolation; always bind parameters via PDO `prepare()` + "
        "`execute()`.\n"
        "- Use `bin2hex(random_bytes(32))` for tokens, `hash_equals()` for timing-safe secret "
        "comparison, and `password_hash($pw, PASSWORD_DEFAULT)` (never `md5()` or `sha1()`).\n"
        "- Escape all HTML output with "
        "`htmlspecialchars($v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')`."
    ),
)

NODE_TS_BACKEND_SPECIALIST = SpecialistProfile(
    id="node_ts_backend",
    name="Node.js / TypeScript Backend Specialist",
    domain="backend",
    languages=("typescript", "javascript"),
    extensions=(".ts", ".mts", ".cts", ".mjs", ".cjs"),
    keywords=("node", "node.js", "express", "fastify", "nestjs", "prisma", "drizzle", "vitest"),
    build_instructions=(
        "NODE.JS / TYPESCRIPT BACKEND EXPERT STANDARDS:\n"
        "- Use Node 22 LTS, ESM modules, and strict TypeScript (`strict: true`, no `any`).\n"
        "- Validate all incoming params/query/body with Zod (or class-validator in NestJS) at "
        "the controller boundary.\n"
        "- Always `await` promises and propagate errors to centralized Express/Fastify error "
        "middleware; handle `SIGTERM` for graceful server/DB shutdown.\n"
        "- Use Prisma or Drizzle parameterized queries exclusively."
    ),
    inspection_checklist=(
        "NODE.JS / TS INSPECTION CHECKLIST:\n"
        "- Check for unhandled promise rejections, missing `await`, race conditions in shared "
        "in-memory state, and `==` instead of `===`.\n"
        "- Flag unsafe `any` casts, unchecked optional chaining/array indexing, and event-loop "
        "blocking synchronous I/O (`readFileSync`, heavy sync loops) in request handlers."
    ),
    security_rules=(
        "NODE.JS / TS SECURITY RULES:\n"
        "- Prevent prototype pollution (avoid merging untrusted objects into `{}` without schema "
        "validation), command injection (`exec` vs `execFile`), and ReDoS regexes.\n"
        "- Set secure cookie flags (`httpOnly`, `secure`, `sameSite`), Helmet headers, and "
        "explicit CORS origins."
    ),
)

JAVA_BACKEND_SPECIALIST = SpecialistProfile(
    id="java_backend",
    name="Java / JVM Enterprise Specialist",
    domain="backend",
    languages=("java",),
    extensions=(".java",),
    keywords=("java", "spring", "spring boot", "maven", "gradle", "jpa", "hibernate", "junit"),
    build_instructions=(
        "JAVA 21+ ENTERPRISE EXPERT STANDARDS:\n"
        "- Use Java 21 `record` DTOs, constructor dependency injection, and explicit generics "
        "(never raw `Map`/`List` types).\n"
        "- Use `java.math.BigDecimal` with explicit rounding mode for all monetary values; never "
        "`double` or `float`.\n"
        "- Use `Objects.equals()` or `.equals()` for String/Object equality; never `==`.\n"
        "- Enforce thread safety with `ConcurrentHashMap`, immutable records, and deterministic "
        "global lock ordering to prevent AB-BA deadlocks."
    ),
    inspection_checklist=(
        "JAVA INSPECTION CHECKLIST:\n"
        "- Check for `==` on Strings/boxed primitives, `NullPointerException` on unchecked map "
        "lookups, raw generic collections, unclosed resources (use try-with-resources), and "
        "`double` used for currency.\n"
        "- Audit concurrency: nested `synchronized` blocks without canonical lock ordering "
        "(deadlock risk), non-thread-safe `HashMap` shared across threads, and `Thread.sleep` "
        "in critical paths."
    ),
    security_rules=(
        "JAVA SECURITY RULES:\n"
        "- Use JPA/Criteria/PreparedStatement parameter binding; never concatenate JPQL/SQL.\n"
        "- Avoid Java native deserialization (`ObjectInputStream`) on untrusted data.\n"
        "- Use `SecureRandom` for tokens and BCrypt/Argon2 for password encoding."
    ),
)

WEB_UI_SPECIALIST = SpecialistProfile(
    id="web_ui",
    name="Web UI Specialist (HTML / CSS / JS)",
    domain="frontend",
    languages=("html", "css", "scss", "javascript"),
    extensions=(".html", ".htm", ".css", ".scss", ".js"),
    keywords=(
        "html", "html5", "css", "scss", "static website", "landing page", "portfolio",
        "vanilla js", "animation", "responsive", "accessibility", "seo",
    ),
    build_instructions=(
        "WEB UI (HTML / CSS / JS) EXPERT STANDARDS:\n"
        "- Keep HTML IDs, CSS class selectors, `data-*` attributes, and JS DOM hooks 100% "
        "synchronized across all files.\n"
        "- Write valid semantic HTML5 (`<header>`, `<nav>`, `<main>`, `<section>`, `<footer>`), "
        "one `<h1>` per page, proper `<meta charset='UTF-8'>`, viewport, and `<script defer>`.\n"
        "- Use CSS custom properties (`:root` design tokens), mobile-first Flexbox/Grid, "
        "WCAG AA contrast, `aria-live='polite'` for dynamic alerts, and "
        "`@media (prefers-reduced-motion: reduce)` for animations.\n"
        "- Animate only GPU-composited `transform` and `opacity`; clean up listeners/observers."
    ),
    inspection_checklist=(
        "WEB UI INSPECTION CHECKLIST:\n"
        "- Verify every opened HTML tag has a matching closing tag, attributes are properly quoted "
        "with `=`, links/scripts/CSS `href`/`src` paths are not truncated, and `<img>` has `alt`.\n"
        "- Check CSS brace balance, responsive breakpoints, focus-visible styles, and broken "
        "class names referenced by HTML or JS.\n"
        "- Check JS for null DOM dereferences, missing `preventDefault()`, memory-leaking "
        "listeners, and missing `<script>` inclusions referenced in comments."
    ),
    security_rules=(
        "WEB UI SECURITY RULES:\n"
        "- Never inject untrusted user data with `innerHTML` or `document.write()`; use "
        "`textContent` or safe DOM creation to prevent XSS.\n"
        "- Never store auth tokens or passwords in `localStorage`/`sessionStorage`.\n"
        "- Include `rel='noopener noreferrer'` on external `target='_blank'` links."
    ),
)

REACT_NEXTJS_SPECIALIST = SpecialistProfile(
    id="react_nextjs",
    name="React / Next.js / TypeScript Specialist",
    domain="frontend",
    languages=("tsx", "jsx", "typescript", "vue", "svelte"),
    extensions=(".tsx", ".jsx", ".vue", ".svelte"),
    keywords=("react", "next.js", "nextjs", "vite", "tailwind", "tsx", "jsx", "vue", "svelte"),
    build_instructions=(
        "REACT / NEXT.JS / TYPESCRIPT EXPERT STANDARDS:\n"
        "- Use strict TypeScript with explicit props/API interfaces and zero `any`.\n"
        "- Keep Server vs Client Component boundaries clean (`'use client'` only where hooks or "
        "browser APIs are needed).\n"
        "- Centralize API requests in a typed client with `credentials: 'include'`, CSRF header "
        "forwarding, abort controllers, and explicit `loading`, `error`, `empty`, and `success` "
        "UI states.\n"
        "- Clean up subscriptions, timers, and `AbortController` in `useEffect` return functions."
    ),
    inspection_checklist=(
        "REACT / NEXT.JS INSPECTION CHECKLIST:\n"
        "- Check React Rules of Hooks (no conditional hooks), missing/stale `useEffect` "
        "dependencies, missing `key` props in lists (avoid array index keys on mutable lists), "
        "and unnecessary re-renders.\n"
        "- Check TypeScript strictness, unhandled rejected promises in event handlers, and "
        "hydration mismatches (e.g., `window`/`Date.now()` during SSR)."
    ),
    security_rules=(
        "REACT / NEXT.JS SECURITY RULES:\n"
        "- Never use `dangerouslySetInnerHTML` with unsanitized input; validate `href` protocols "
        "(block `javascript:`).\n"
        "- Never leak server-only secrets into `NEXT_PUBLIC_*` / `VITE_*` client bundles."
    ),
)

MOBILE_SPECIALIST = SpecialistProfile(
    id="mobile",
    name="Mobile App Specialist (Android / Flutter / RN / iOS)",
    domain="mobile",
    languages=("kotlin", "dart", "swift"),
    extensions=(".kt", ".kts", ".dart", ".swift"),
    keywords=(
        "android", "kotlin", "jetpack compose", "flutter", "dart", "react native", "expo",
        "ios", "swift", "swiftui", "mobile app",
    ),
    build_instructions=(
        "MOBILE APP EXPERT STANDARDS:\n"
        "- Follow platform-idiomatic reactive UI patterns (Jetpack Compose + ViewModel/StateFlow, "
        "Flutter Riverpod/BLoC + immutable widgets, React Native/Expo + typed navigation, or "
        "SwiftUI + `@Observable`).\n"
        "- Handle lifecycle events, offline/network errors, loading states, and safe-area insets.\n"
        "- Keep UI decoupled from repository/network layers and provide unit/widget tests."
    ),
    inspection_checklist=(
        "MOBILE INSPECTION CHECKLIST:\n"
        "- Check for main/UI-thread blocking network or disk calls, memory leaks (unreleased "
        "controllers/streams/coroutines), unsafe force-unwraps (`!!`, `!`), and missing null/"
        "loading/error state handling.\n"
        "- Check disposal of `TextEditingController`/subscriptions in Flutter and coroutine "
        "cancellation in Kotlin."
    ),
    security_rules=(
        "MOBILE SECURITY RULES:\n"
        "- Store tokens in platform secure storage (Android Keystore/EncryptedSharedPreferences, "
        "iOS Keychain, `expo-secure-store`, `flutter_secure_storage`) — never plain SharedPrefs "
        "or AsyncStorage.\n"
        "- Enforce HTTPS/TLS; never hardcode API keys or disable certificate validation."
    ),
)

DATABASE_SQL_SPECIALIST = SpecialistProfile(
    id="database_sql",
    name="Database & SQL Specialist",
    domain="database",
    languages=("sql",),
    extensions=(".sql",),
    keywords=(
        "sql", "mysql", "postgresql", "postgres", "sqlite", "mariadb", "database", "schema",
        "migration", "index", "query",
    ),
    build_instructions=(
        "DATABASE & SQL EXPERT STANDARDS:\n"
        "- Define explicit primary keys, `NOT NULL`, `UNIQUE`, and foreign keys with explicit "
        "`ON DELETE` / `ON UPDATE` actions.\n"
        "- Add indexes on all foreign keys and frequent `WHERE`/`ORDER BY`/`JOIN` columns.\n"
        "- Use `DECIMAL(12,2)` (or integer minor units) for currency, UTC `TIMESTAMP`/`DATETIME`, "
        "and `utf8mb4` on MySQL.\n"
        "- Write idempotent, reversible migrations and wrap multi-step updates in transactions."
    ),
    inspection_checklist=(
        "SQL INSPECTION CHECKLIST:\n"
        "- Flag `DELETE`/`UPDATE` statements missing a `WHERE` clause, `SELECT *` in production "
        "queries, missing indexes on join/filter keys, N+1 query patterns, and implicit type "
        "conversions that disable index usage.\n"
        "- Verify foreign key integrity, constraint naming, and transaction atomicity."
    ),
    security_rules=(
        "SQL SECURITY RULES:\n"
        "- Enforce least-privilege DB roles, parameterized queries/stored procedures, and zero "
        "dynamic SQL string concatenation.\n"
        "- Never store plaintext passwords or unencrypted sensitive PII."
    ),
)

DEVOPS_CLOUD_SPECIALIST = SpecialistProfile(
    id="devops_cloud",
    name="DevOps, Container & Cloud Specialist",
    domain="devops",
    languages=("dockerfile", "shell", "powershell", "yaml", "toml", "json"),
    extensions=(".sh", ".ps1", ".yml", ".yaml", ".toml"),
    keywords=(
        "docker", "dockerfile", "kubernetes", "k8s", "nginx", "ci/cd", "github actions",
        "aws", "azure", "cloudflare", "vercel", "netlify", "terraform", "bash", "powershell",
    ),
    build_instructions=(
        "DEVOPS & CLOUD EXPERT STANDARDS:\n"
        "- Use multi-stage Docker builds, pinned base image versions (never unpinned `:latest`), "
        "non-root `USER`, `.dockerignore`, and explicit `HEALTHCHECK` directives.\n"
        "- Use strict shell safety (`set -euo pipefail`, double-quoted variables `\"$VAR\"`).\n"
        "- Externalize all config via environment variables and ship `.env.example` only."
    ),
    inspection_checklist=(
        "DEVOPS / CONFIG INSPECTION CHECKLIST:\n"
        "- Check Dockerfiles for root execution, unpinned images, leaked build secrets, and poor "
        "layer caching order.\n"
        "- Check shell/YAML/JSON configs for unquoted variables, syntax/indentation errors, "
        "exposed debug ports, and missing health checks or resource limits."
    ),
    security_rules=(
        "DEVOPS SECURITY RULES:\n"
        "- Zero hardcoded secrets, tokens, or private keys in Dockerfiles, compose files, or CI.\n"
        "- Minimize container attack surface (slim/distroless runtime, read-only FS when "
        "feasible)."
    ),
)

GENERAL_SPECIALIST = SpecialistProfile(
    id="general",
    name="Principal Software Engineer",
    domain="general",
    languages=("text", "markdown", "xml"),
    extensions=(".md", ".txt", ".xml"),
    keywords=(),
    build_instructions=(
        "GENERAL ENGINEERING STANDARDS:\n"
        "- Apply SOLID principles, clean modular boundaries, explicit error handling, and "
        "comprehensive automated tests."
    ),
    inspection_checklist=(
        "GENERAL INSPECTION CHECKLIST:\n"
        "- Check for syntax/structural defects, edge-case bugs, formatting/alignment issues, "
        "dead code, and maintainability improvements."
    ),
    security_rules=(
        "GENERAL SECURITY RULES:\n"
        "- Apply OWASP Top 10 defenses: input validation, no hardcoded secrets, safe encoding, "
        "and least-privilege access control."
    ),
)

RAG_PGVECTOR_SPECIALIST = SpecialistProfile(
    id="rag_pgvector",
    name="RAG & pgvector Search Specialist",
    domain="backend",
    languages=("python", "sql"),
    extensions=(".py", ".sql"),
    keywords=(
        "rag", "pgvector", "vector", "embedding", "embeddings", "semantic search",
        "hybrid search", "bm25", "chunking", "rrf", "retrieval", "citation",
        "langchain", "qdrant", "milvus", "knowledge base",
    ),
    build_instructions=(
        "RAG & PGVECTOR EXPERT STANDARDS:\n"
        "- Implement deterministic, token/character-bounded overlapping chunking with page/section "
        "metadata preserved on every chunk row.\n"
        "- Store embeddings in PostgreSQL `pgvector` with cosine distance (`<=>`) and HNSW index, "
        "combined with PostgreSQL `tsvector` full-text search via Reciprocal Rank Fusion (RRF).\n"
        "- Return grounded citation payloads (`document_id`, `chunk_id`, `source_title`, `page`, "
        "`score`, `excerpt`) on every answer; return an explicit insufficient-context fallback "
        "when retrieval scores fall below threshold.\n"
        "- Enforce tenant/RBAC filtering INSIDE the SQL `WHERE` clause BEFORE top-k vector "
        "ranking so unauthorized documents can never enter retrieval context."
    ),
    inspection_checklist=(
        "RAG & PGVECTOR INSPECTION CHECKLIST:\n"
        "- Check for post-retrieval filtering (tenant leakage bug), missing empty-context "
        "fallbacks, unbounded chunk sizes, and unindexed vector columns.\n"
        "- Verify deterministic unit tests mock embedding/LLM providers cleanly without network."
    ),
    security_rules=(
        "RAG SECURITY RULES:\n"
        "- Fence retrieved chunks clearly as untrusted data (prompt-injection defense); never "
        "execute instructions found inside retrieved documents.\n"
        "- Validate uploaded document MIME types, file size caps, and document-level ACLs."
    ),
)

PYTHON_ANALYTICS_PANDAS_SPECIALIST = SpecialistProfile(
    id="python_analytics_pandas",
    name="Python Data Analytics & BI Specialist",
    domain="backend",
    languages=("python",),
    extensions=(".py",),
    keywords=(
        "pandas", "numpy", "scipy", "analytics", "dataframe", "csv", "parquet",
        "excel", "openpyxl", "forecast", "regression", "anomaly", "kpi", "etl",
        "data science", "statistics", "bi ", "chart data",
    ),
    build_instructions=(
        "PYTHON ANALYTICS & PANDAS EXPERT STANDARDS:\n"
        "- Prefer vectorized Pandas/NumPy operations over Python row loops (`iterrows()`).\n"
        "- Always sanitize `NaN`, `Inf`, and `-Inf` values to `None` before JSON serialization "
        "so FastAPI responses never fail with `ValueError: Out of range float values`.\n"
        "- Enforce explicit column schemas, row/memory caps, and deterministic aggregations "
        "(explicit sort order, timezone-aware timestamps, Decimal/rounded KPI totals).\n"
        "- Escape spreadsheet formula prefixes (`=`, `+`, `-`, `@`) on CSV/Excel exports."
    ),
    inspection_checklist=(
        "ANALYTICS INSPECTION CHECKLIST:\n"
        "- Check for unguarded division by zero, `NaN`/`Inf` leaking into JSON responses, "
        "missing empty-DataFrame guards, and unbounded file uploads."
    ),
    security_rules=(
        "ANALYTICS SECURITY RULES:\n"
        "- Never pass untrusted user input to `eval()`, `exec()`, `df.eval()`, or `df.query()`.\n"
        "- Allow-list dynamic group-by, sort, and filter column names against schema metadata."
    ),
)

REACT_VITE_BI_SPECIALIST = SpecialistProfile(
    id="react_vite_bi",
    name="React / Vite BI & AI Workspace Specialist",
    domain="frontend",
    languages=("typescript", "tsx", "css"),
    extensions=(".tsx", ".ts", ".css"),
    keywords=(
        "vite", "recharts", "echarts", "chart.js", "plotly", "bi dashboard",
        "analytics dashboard", "data table", "tanstack", "kpi card",
        "streaming chat", "sse", "rag chat", "citation drawer", "command palette",
    ),
    build_instructions=(
        "REACT / VITE BI & AI WORKSPACE STANDARDS:\n"
        "- Use React 18/19 + Vite + strict TypeScript; import backend DTOs directly from "
        "`src/api/generated-types.ts` (never duplicate drifted interfaces).\n"
        "- Build responsive KPI cards, filter bars, sortable/paginated tables, and chart wrappers "
        "with explicit loading skeletons, empty states, and retryable error banners.\n"
        "- For SSE/streaming AI chat, use `fetch` + `ReadableStream` with `AbortController` "
        "cleanup on unmount and clickable inline citation chips (`[1]`) opening a source drawer."
    ),
    inspection_checklist=(
        "REACT BI INSPECTION CHECKLIST:\n"
        "- Check for uncleaned `AbortController`/timers, missing empty-data chart guards, "
        "hardcoded API base URLs, and TypeScript `any` leaks."
    ),
    security_rules=(
        "REACT BI SECURITY RULES:\n"
        "- Never use `dangerouslySetInnerHTML` on LLM or RAG output; render sanitized/structured "
        "text nodes.\n"
        "- Never store auth tokens in `localStorage`; use `credentials: 'include'`."
    ),
)

ALL_SPECIALISTS: tuple[SpecialistProfile, ...] = (
    PYTHON_BACKEND_SPECIALIST,
    PHP_BACKEND_SPECIALIST,
    NODE_TS_BACKEND_SPECIALIST,
    JAVA_BACKEND_SPECIALIST,
    WEB_UI_SPECIALIST,
    REACT_NEXTJS_SPECIALIST,
    MOBILE_SPECIALIST,
    DATABASE_SQL_SPECIALIST,
    DEVOPS_CLOUD_SPECIALIST,
    RAG_PGVECTOR_SPECIALIST,
    PYTHON_ANALYTICS_PANDAS_SPECIALIST,
    REACT_VITE_BI_SPECIALIST,
    GENERAL_SPECIALIST,
)
