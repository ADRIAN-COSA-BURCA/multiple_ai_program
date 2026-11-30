================================================================================
PERSONAL AI SOFTWARE FACTORY - PROJECT OVERVIEW & PROGRESS
================================================================================

A local-first, autonomous multi-agent software engineering platform built as a
modular monolith (FastAPI, SQLAlchemy 2 async, MySQL 8.4, and LangGraph) with an
isolated disposable test runner and a Next.js 15 dashboard.

For full architecture diagrams, detailed schema references, and API documentation,
please see the primary documentation file:
  README.md


--------------------------------------------------------------------------------
RECENT MAJOR PROGRESS & MILESTONES COMPLETED
--------------------------------------------------------------------------------

1. DEDICATED FULL-STACK STUDIO (PHASES FS-1 THROUGH FS-5):
   - Standalone top-level "Full-Stack Studio" tab with 6-step interactive wizard
     (Brief & Domain, Backend & API, Database, Auth & RBAC, UI & Admin, Verify & Deploy).
   - 10 full-stack domain archetypes and 4 backend stacks:
     Python FastAPI + SQLAlchemy 2, PHP 8.3+ Strict PDO, Node.js 22 TS, Java 21 Spring Boot.
   - Deep Database Studio integration: attach any verified Database Studio project
     (1:1 db_contract.json binding) OR generate & verify a new DB inline as Step 0.
   - 3 zero-token Full-Stack Vault packs: js-api-client, ui-auth-portal, ui-admin-dashboard.
   - Turnkey Docker Desktop auto-seeding (docker/Dockerfile.db + initdb.d).
   - Dedicated REST API: GET /fullstack/registry, POST /fullstack/analyze, POST /fullstack/build.

2. DYNAMIC, DOMAIN-AWARE PROJECT STUDIO (STUDIO S1-S3):
   - 5-step visual guided configuration wizard (Identity, Archetypes, Design,
     Technical Stack, Blueprint & Review).
   - 10 full-stack-ready domain archetypes in a balanced 5x2 responsive grid
     (Restaurant, Travel, Fitness, SaaS, Portfolio, Local Business, E-Commerce,
     Event, Education, Custom).
   - Deterministic Vault blueprint resolver (resolve_studio_blueprints) with
     Auto/Locked controls and live Blueprint Compilation Rail.
   - Form state autosave in localStorage (factory_studio_draft_v2).
   - Horizontal layout overhaul eliminating dashboard overflow with "+ New Project".

2. DEDICATED DATABASE STUDIO (PHASES DB-1, DB-2, DB-3):
   - Standalone top-level tab in dashboard for independent database engineering.
   - 6 SQL and NoSQL engines supported:
     MySQL 8.4, PostgreSQL 16, SQLite 3, MariaDB 11, SQL Server, MongoDB 7.0.
   - 8 rich production domain presets:
     E-Commerce, SaaS Multi-Tenancy, Healthcare, Logistics, Social, FinTech,
     Real Estate, Education/LMS.
   - 7 enterprise DBA feature toggles:
     Audit Logs, 3NF Normalization, Auth Tables (Users/Roles/RBAC), Soft Deletes,
     Automatic Timestamps, Strict Foreign Keys, Performance Indexes.
   - Specialized AI DBA Agents:
     * DatabaseAnalystAgent (pre-flight prompt analysis & 3NF strategy)
     * DatabaseArchitectAgent (production DDL, seed data, contract generation)
   - Real-Execution DatabaseVerifier Engine:
     * Live execution against disposable MySQL 8.4 temp DB in Docker
     * In-memory SQLite execution
     * Multi-engine SQL linter & Mongo JSON validator
     * Up to 2 self-healing auto-repair cycles on syntax/FK errors
   - Standardized db_contract.json canonical manifest ready for the upcoming
     Full-Stack Dynamic Web App Mode (PHP / FastAPI / Node / Java + MySQL/Postgres).
   - Full REST API (/databases) and .zip package export.

3. BLUEPRINT & UI DESIGN SYSTEM OVERHAULS:
   - Centered, equal-width stacked Contact Hub (page-contact-hub).
   - One-click Google Maps auto-fallback embed in Location & Hours (ui-location-hours).
   - Streamlined, non-redundant footer in ui-static-header-footer.
   - Full-width 1200px legal reader in page-legal-docs (eliminated 68ch constraint).

4. UNIVERSAL CODE & ASSET VAULT (V2) & 3-TIER MEDIA ENGINE:
   - 18+ battle-tested blueprints and WCAG 2.1 AA theme preset switcher.
   - 3-tier visual media system (Tier 1 zero-token SVGs, Tier 2 curated photos,
     Tier 3 on-demand Imagen generation with fallback).

5. ADVERSARIAL CODE REVIEW & POLICY-AS-CODE SMART APPROVAL GATES:
   - 3-lens review (OWASP/Security, API contracts, Logic) with auto-fix.
   - Zero-token policy evaluator (.factory/approvals.yml).

6. ISOLATED TEST RUNNER & INGEST-TO-REFACTOR:
   - Hardened isolated runner (runner_net, read-only, no internet) for
     Python (pytest), TypeScript (tsc), PHP (php -l), and Java (JUnit 5).
   - Forensic repository ingestion and interactive Git Diff viewer.


--------------------------------------------------------------------------------
RUNNING CONTAINER SERVICES & LOCAL PORTS
--------------------------------------------------------------------------------

- Web Dashboard:     http://localhost:3000   (ai-factory-web-1)
- API Gateway:       http://localhost:8000   (ai-factory-api-1, docs: /docs)
- Isolated Runner:   internal port 8090      (ai-factory-runner-1)
- MySQL 8.4 DB:      localhost:3307          (ai-factory-mysql-1)


--------------------------------------------------------------------------------
QUICK START COMMANDS (WINDOWS POWERSHELL)
--------------------------------------------------------------------------------

Start stack:
  .\scripts\up.ps1

Run tests:
  docker compose exec api pytest -v

Typecheck frontend:
  docker compose exec web npm run typecheck

Stop stack:
  .\scripts\down.ps1
================================================================================
