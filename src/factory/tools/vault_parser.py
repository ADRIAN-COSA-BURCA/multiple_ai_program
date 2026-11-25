"""YAML Frontmatter & Markdown Blueprint Auto-Parser for Vault v2.

Accepts Markdown blueprints containing a lightweight YAML frontmatter block:

```markdown
---
id: ui-pricing-table-01
name: Responsive Pricing Table
category: frontend_ui
tier: static
stack: [html5, css3, vanilla-js]
dependencies: none
tokens_used: [--bg-surface, --accent-glow, --text-primary]
adaptable_slots: [currency_symbol, billing_toggle_discount, plan_array]
tags: [pricing, cards, billing, saas]
---

## Styles (`frontend/css/pricing.css`)
```css
.pricing-grid { display: grid; }
```
```

Extracts the structured ``VaultMetadata``, target code files, and auto-generates
a concise slot-aware ``interface_contract`` for Builder Agents.
"""

from __future__ import annotations

import re

import yaml

from factory.schemas.vault import VaultEntryCreate, VaultMetadata

_FRONTMATTER_RE = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|\Z)", re.DOTALL)
_FENCED_BLOCK_RE = re.compile(
    r"```([a-zA-Z0-9_+-]*)(?:[ \t]+([^\r\n]*))?\r?\n(.*?)```",
    re.DOTALL,
)
_HEADING_PATH_RE = re.compile(r"`([a-zA-Z0-9_./-]+\.[a-zA-Z0-9]+)`")
_TITLE_ATTR_RE = re.compile(r'(?:title|file|path)=["\']?([a-zA-Z0-9_./-]+\.[a-zA-Z0-9]+)["\']?')
_EXT_BY_LANG: dict[str, str] = {
    "html": "html",
    "html5": "html",
    "css": "css",
    "css3": "css",
    "js": "js",
    "javascript": "js",
    "ts": "ts",
    "typescript": "ts",
    "py": "py",
    "python": "py",
    "php": "php",
    "sql": "sql",
    "svg": "svg",
    "json": "json",
    "yaml": "yml",
    "yml": "yml",
}


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", value.strip().lower()).strip("-_")
    if len(slug) < 3:
        slug = f"vault-{slug or 'pack'}"
    return slug[:118]


def _default_path_for(slug: str, lang: str, index: int) -> str:
    ext = _EXT_BY_LANG.get(lang.lower(), "txt")
    if ext == "css":
        return f"frontend/assets/css/{slug}.css"
    if ext in ("js", "ts"):
        return f"frontend/assets/js/{slug}.{ext}"
    if ext == "html":
        return f"frontend/partials/{slug}.html"
    if ext == "svg":
        return f"frontend/assets/images/{slug}.svg"
    if ext == "php":
        return f"partials/{slug}.php"
    if ext == "py":
        return f"app/modules/{slug.replace('-', '_')}.py"
    return f"assets/{slug}_{index}.{ext}"


def _build_slot_contract(
    name: str,
    files: dict[str, str],
    meta: VaultMetadata,
    custom_contract: str | None = None,
) -> str:
    if custom_contract and custom_contract.strip():
        return custom_contract.strip()

    lines = [f"Pre-built Vault asset '{name}' injected into workspace:"]
    lines.append(f"- Files: {', '.join(sorted(files.keys()))}")
    if meta.stack:
        lines.append(f"- Stack: {', '.join(meta.stack)} (tier: {meta.tier})")
    if meta.dependencies:
        lines.append(f"- Dependencies: {', '.join(meta.dependencies)}")
    if meta.tokens_used:
        lines.append(f"- Design tokens used (preserve/theme via :root): {', '.join(meta.tokens_used)}")
    if meta.adaptable_slots:
        lines.append(
            f"- Adaptable slots (customize these for this project): {', '.join(meta.adaptable_slots)}"
        )
    return "\n".join(lines)


def parse_blueprint_markdown(raw_markdown: str) -> VaultEntryCreate:
    """Parse a Markdown blueprint with YAML frontmatter into a ``VaultEntryCreate`` payload."""
    match = _FRONTMATTER_RE.match(raw_markdown.lstrip("\ufeff"))
    if not match:
        raise ValueError(
            "Blueprint markdown must begin with a YAML frontmatter block delimited by '---'."
        )

    fm_raw = match.group(1)
    body = raw_markdown.lstrip("\ufeff")[match.end() :]

    parsed_fm = yaml.safe_load(fm_raw)
    if not isinstance(parsed_fm, dict):
        raise ValueError("YAML frontmatter must be a key-value mapping.")

    raw_id = str(parsed_fm.get("id") or parsed_fm.get("slug") or "").strip()
    if not raw_id:
        raise ValueError("YAML frontmatter requires an 'id' (or 'slug') field.")
    slug = _slugify(raw_id)

    # Extract H1 title from body if name not provided
    h1_match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    name = str(
        parsed_fm.get("name")
        or parsed_fm.get("title")
        or (h1_match.group(1).strip() if h1_match else slug.replace("-", " ").title())
    )[:200]

    meta = VaultMetadata(
        tier=str(parsed_fm.get("tier") or "universal").lower(),  # type: ignore[arg-type]
        stack=parsed_fm.get("stack"),
        dependencies=parsed_fm.get("dependencies"),
        tokens_used=parsed_fm.get("tokens_used"),
        adaptable_slots=parsed_fm.get("adaptable_slots"),
        exclude_stacks=parsed_fm.get("exclude_stacks"),
        priority=int(parsed_fm.get("priority", 50)),
    )

    category = _slugify(str(parsed_fm.get("category") or ("frontend_ui" if meta.tier in ("static", "frontend") else "backend_util")))[:50]
    default_lang = meta.stack[0].lower() if meta.stack else "mixed"
    language = re.sub(r"[^a-z0-9_+-]+", "", str(parsed_fm.get("language") or default_lang).lower()) or "mixed"

    raw_tags = parsed_fm.get("tags") or []
    if isinstance(raw_tags, str):
        tags = [t.strip().lower() for t in raw_tags.split(",") if t.strip()]
    else:
        tags = [str(t).strip().lower() for t in raw_tags if str(t).strip()]
    # Auto-enrich tags with stack & adaptable slot names for better recall
    for extra in (*meta.stack, *meta.adaptable_slots):
        cleaned = extra.strip().lower()
        if cleaned and cleaned not in tags:
            tags.append(cleaned)

    description = str(parsed_fm.get("description") or "").strip()
    if not description:
        # Take first non-heading paragraph from body
        for para in re.split(r"\r?\n\s*\r?\n", body):
            stripped = para.strip()
            if stripped and not stripped.startswith(("#", "```", "|", "---")):
                description = stripped[:500]
                break
        if not description:
            description = f"Reusable Vault blueprint '{name}' ({meta.tier} tier)."

    # Extract fenced code blocks into target file paths
    files: dict[str, str] = {}
    for idx, block in enumerate(_FENCED_BLOCK_RE.finditer(body), start=1):
        lang = (block.group(1) or "").strip().lower()
        info = (block.group(2) or "").strip()
        code = block.group(3)
        if not code.strip() or lang in ("text", "plaintext", "markdown", "md", ""):
            continue

        # 1. Explicit attribute on code fence: ```css title="frontend/css/pricing.css"
        path: str | None = None
        attr_m = _TITLE_ATTR_RE.search(info)
        if attr_m:
            path = attr_m.group(1)
        elif info and "/" in info and "." in info and " " not in info:
            path = info

        # 2. Preceding heading/line mentioning a backticked path like ## Styles (`assets/css/foo.css`)
        if not path:
            preceding = body[max(0, block.start() - 260) : block.start()]
            path_matches = _HEADING_PATH_RE.findall(preceding)
            if path_matches:
                path = path_matches[-1]

        if not path:
            path = _default_path_for(slug, lang, idx)

        norm_path = path.replace("\\", "/").lstrip("/")
        if norm_path in files:
            base, _, ext = norm_path.rpartition(".")
            norm_path = f"{base}_{idx}.{ext}" if base else f"{norm_path}_{idx}"
        files[norm_path] = code

    if not files:
        raise ValueError(
            "Blueprint markdown contains no fenced code blocks (css, html, js, py, php, etc.)."
        )

    interface_contract = _build_slot_contract(
        name,
        files,
        meta,
        custom_contract=parsed_fm.get("interface_contract"),
    )

    return VaultEntryCreate(
        name=name,
        slug=slug,
        category=category,
        language=language,
        tags=tags,
        description=description,
        interface_contract=interface_contract,
        files=files,
        metadata=meta,
        is_active=True,
    )
