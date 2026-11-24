"""Polyglot repository scanner, AST/regex symbol mapper, and Markdown repo-map renderer."""

import ast
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from factory.ingestion.intake import IGNORED_DIRS

EXT_LANGUAGE: dict[str, str] = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".mts": "TypeScript",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".php": "PHP",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".dart": "Dart",
    ".swift": "Swift",
    ".sql": "SQL",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "CSS",
    ".sass": "CSS",
    ".xml": "XML",
    ".gradle": "Gradle",
    ".properties": "Properties",
    ".md": "Markdown",
    ".json": "JSON",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".toml": "TOML",
    ".sh": "Shell",
    ".ps1": "PowerShell",
}

KEY_FILENAMES: frozenset[str] = frozenset(
    {
        "pyproject.toml",
        "requirements.txt",
        "package.json",
        "tsconfig.json",
        "next.config.js",
        "next.config.mjs",
        "next.config.ts",
        "vite.config.js",
        "vite.config.ts",
        "composer.json",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "settings.gradle",
        "settings.gradle.kts",
        "libs.versions.toml",
        "androidmanifest.xml",
        "pubspec.yaml",
        "app.json",
        "app.config.js",
        "app.config.ts",
        "podfile",
        "dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "staticwebapp.config.json",
        "vercel.json",
        "netlify.toml",
        "wrangler.toml",
        "readme.md",
    }
)

_BINARY_EXTS: frozenset[str] = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".zip",
        ".gz",
        ".tar",
        ".woff",
        ".woff2",
        ".ttf",
        ".otf",
        ".eot",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".apk",
        ".aab",
        ".ipa",
        ".jar",
        ".pyc",
        ".db",
        ".sqlite3",
    }
)

# Generic / JS / TS / React / Node patterns
_JS_IMPORT_RE = re.compile(
    r"""^\s*import\s+(?:[^'"]+\s+from\s+)?['"]([^'"]+)['"]""", re.MULTILINE
)
_JS_REQUIRE_RE = re.compile(r"""require\(\s*['"]([^'"]+)['"]\s*\)""")
_CLASS_RE = re.compile(
    r"^\s*(?:export\s+(?:default\s+)?)?(?:public\s+|private\s+|protected\s+|internal\s+)?"
    r"(?:abstract\s+|final\s+|sealed\s+|data\s+|open\s+)?(?:class|interface|record|trait|enum)\s+"
    r"([A-Za-z_]\w*)",
    re.MULTILINE,
)
_FUNC_RE = re.compile(
    r"^\s*(?:export\s+(?:default\s+)?)?(?:public\s+|private\s+|protected\s+)?(?:static\s+)?"
    r"(?:async\s+)?function\s+([A-Za-z_]\w*)",
    re.MULTILINE,
)
_JS_ARROW_RE = re.compile(
    r"^\s*(?:export\s+(?:default\s+)?)?(?:const|let)\s+([A-Za-z_]\w*)\s*=\s*"
    r"(?:async\s*)?(?:\([^)]*\)|[A-Za-z_]\w*)\s*(?::[^=]+)?=>",
    re.MULTILINE,
)
_JS_ROUTE_RE = re.compile(
    r"""(?:app|router|fastify)\.(get|post|put|patch|delete|all)\(\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)
_NEXT_ROUTE_RE = re.compile(
    r"^\s*export\s+(?:async\s+)?function\s+(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b",
    re.MULTILINE,
)

# PHP patterns
_PHP_USE_RE = re.compile(r"^\s*use\s+([A-Za-z0-9_\\]+)", re.MULTILINE)
_PHP_ROUTE_RE = re.compile(
    r"""Route::(get|post|put|patch|delete|any)\(\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)

# Kotlin / Android patterns
_KT_IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z0-9_.]+)", re.MULTILINE)
_KT_CLASS_RE = re.compile(
    r"^\s*(?:public\s+|private\s+|internal\s+)?(?:data\s+|sealed\s+|abstract\s+|open\s+|enum\s+)?"
    r"(?:class|interface|object)\s+([A-Za-z_]\w*)",
    re.MULTILINE,
)
_KT_FUN_RE = re.compile(
    r"^\s*(?:@Composable\s+)?(?:override\s+|private\s+|public\s+|internal\s+|suspend\s+)*"
    r"fun\s+(?:<[^>]+>\s*)?(?:[A-Za-z_]\w*\.)?([A-Za-z_]\w*)\s*\(",
    re.MULTILINE,
)

# Dart / Flutter patterns
_DART_IMPORT_RE = re.compile(r"""^\s*import\s+['"]([^'"]+)['"]""", re.MULTILINE)
_DART_CLASS_RE = re.compile(
    r"^\s*(?:abstract\s+|base\s+|sealed\s+|final\s+|interface\s+)?(?:class|mixin|enum)\s+"
    r"([A-Za-z_]\w*)",
    re.MULTILINE,
)
_DART_FUNC_RE = re.compile(
    r"^\s*(?:Future<[^>]+>|Widget|void|String|int|double|bool|dynamic)\s+([A-Za-z_]\w*)\s*\(",
    re.MULTILINE,
)

# Swift / iOS patterns
_SWIFT_IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z_]\w*)", re.MULTILINE)
_SWIFT_TYPE_RE = re.compile(
    r"^\s*(?:public\s+|private\s+|internal\s+|open\s+|final\s+)?"
    r"(?:struct|class|enum|protocol|actor)\s+([A-Za-z_]\w*)",
    re.MULTILINE,
)
_SWIFT_FUNC_RE = re.compile(
    r"^\s*(?:@MainActor\s+)?(?:public\s+|private\s+|internal\s+|override\s+|static\s+)*"
    r"func\s+([A-Za-z_]\w*)\s*\(",
    re.MULTILINE,
)

# HTML patterns
_HTML_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_HTML_ASSET_RE = re.compile(
    r"""<(?:link|script)\b[^>]*\b(?:href|src)=['"]([^'"]+)['"]""",
    re.IGNORECASE,
)
_HTML_FORM_RE = re.compile(r"""<form\b[^>]*\baction=['"]([^'"]+)['"]""", re.IGNORECASE)


@dataclass(slots=True)
class FileSummary:
    path: str
    language: str
    lines: int
    size_bytes: int
    imports: list[str] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)
    routes: list[str] = field(default_factory=list)
    parse_error: str | None = None


@dataclass(slots=True)
class RepoScan:
    root: Path
    total_files: int
    skipped_files: int
    language_files: dict[str, int]
    language_lines: dict[str, int]
    files: list[FileSummary]
    key_configs: dict[str, str]


def _detect_language(path: Path) -> str:
    if path.name.lower() == "dockerfile":
        return "Dockerfile"
    return EXT_LANGUAGE.get(path.suffix.lower(), "Other")


def _is_binary(raw: bytes, path: Path) -> bool:
    if path.suffix.lower() in _BINARY_EXTS:
        return True
    return b"\x00" in raw[:4096]


def _analyze_python(text: str, summary: FileSummary) -> None:
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        summary.parse_error = f"SyntaxError at line {exc.lineno}: {exc.msg}"
        return

    imports: list[str] = []
    routes: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            imports.append(mod if mod else ".")
        elif isinstance(node, ast.ClassDef):
            methods = [
                n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            label = f"{node.name}({', '.join(methods[:8])})" if methods else node.name
            summary.classes.append(label)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args if a.arg != "self"]
            prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
            summary.functions.append(f"{prefix}{node.name}({', '.join(args[:6])})")
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and dec.func.attr.lower() in {"get", "post", "put", "patch", "delete", "route"}
                    and dec.args
                    and isinstance(dec.args[0], ast.Constant)
                    and isinstance(dec.args[0].value, str)
                ):
                    routes.append(f"{dec.func.attr.upper()} {dec.args[0].value}")

    summary.imports = sorted(set(imports))[:20]
    summary.routes = sorted(set(routes))[:20]


def _analyze_js_ts(text: str, summary: FileSummary) -> None:
    imports = _JS_IMPORT_RE.findall(text) + _JS_REQUIRE_RE.findall(text)
    funcs = _FUNC_RE.findall(text) + _JS_ARROW_RE.findall(text)
    routes = [f"{m.upper()} {p}" for m, p in _JS_ROUTE_RE.findall(text)]
    for method in _NEXT_ROUTE_RE.findall(text):
        routes.append(f"{method} ({summary.path})")
    summary.imports = sorted(set(imports))[:20]
    summary.classes = sorted(set(_CLASS_RE.findall(text)))[:20]
    summary.functions = sorted(set(funcs))[:25]
    summary.routes = sorted(set(routes))[:20]


def _analyze_php(text: str, summary: FileSummary) -> None:
    summary.imports = sorted(set(_PHP_USE_RE.findall(text)))[:20]
    summary.classes = sorted(set(_CLASS_RE.findall(text)))[:20]
    summary.functions = sorted(set(_FUNC_RE.findall(text)))[:25]
    summary.routes = sorted({f"{m.upper()} {p}" for m, p in _PHP_ROUTE_RE.findall(text)})[:20]


def _analyze_kotlin(text: str, summary: FileSummary) -> None:
    summary.imports = sorted(set(_KT_IMPORT_RE.findall(text)))[:20]
    summary.classes = sorted(set(_KT_CLASS_RE.findall(text)))[:20]
    summary.functions = sorted(set(_KT_FUN_RE.findall(text)))[:25]


def _analyze_dart(text: str, summary: FileSummary) -> None:
    summary.imports = sorted(set(_DART_IMPORT_RE.findall(text)))[:20]
    summary.classes = sorted(set(_DART_CLASS_RE.findall(text)))[:20]
    summary.functions = sorted(set(_DART_FUNC_RE.findall(text)))[:25]


def _analyze_swift(text: str, summary: FileSummary) -> None:
    summary.imports = sorted(set(_SWIFT_IMPORT_RE.findall(text)))[:20]
    summary.classes = sorted(set(_SWIFT_TYPE_RE.findall(text)))[:20]
    summary.functions = sorted(set(_SWIFT_FUNC_RE.findall(text)))[:25]


def _analyze_html(text: str, summary: FileSummary) -> None:
    assets = _HTML_ASSET_RE.findall(text)
    forms = _HTML_FORM_RE.findall(text)
    summary.imports = sorted(set(assets))[:20]
    title_match = _HTML_TITLE_RE.search(text)
    if title_match:
        title = re.sub(r"\s+", " ", title_match.group(1)).strip()
        if title:
            summary.classes = [f"title:{title[:80]}"]
    if forms:
        summary.routes = sorted({f"FORM {action}" for action in forms})[:10]


def _analyze_regex_symbols(text: str, summary: FileSummary) -> None:
    summary.classes = sorted(set(_CLASS_RE.findall(text)))[:20]
    summary.functions = sorted(set(_FUNC_RE.findall(text)))[:20]


def scan_repository(
    root: Path,
    *,
    max_files: int = 300,
    max_file_bytes: int = 200_000,
    max_config_chars: int = 2_500,
) -> RepoScan:
    """Walk a repository directory and extract structure, languages, and code symbols."""
    root = root.resolve()
    lang_files: Counter[str] = Counter()
    lang_lines: Counter[str] = Counter()
    summaries: list[FileSummary] = []
    key_configs: dict[str, str] = {}
    skipped = 0

    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        if not path.is_file() or path.is_symlink():
            continue
        if len(summaries) >= max_files:
            skipped += 1
            continue

        try:
            size = path.stat().st_size
            if size > max_file_bytes:
                skipped += 1
                continue
            raw = path.read_bytes()
        except OSError:
            skipped += 1
            continue

        if _is_binary(raw, path):
            skipped += 1
            continue

        text = raw.decode("utf-8", errors="replace")
        line_count = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
        rel_posix = rel.as_posix()
        lang = _detect_language(path)

        lang_files[lang] += 1
        lang_lines[lang] += line_count

        summary = FileSummary(
            path=rel_posix,
            language=lang,
            lines=line_count,
            size_bytes=size,
        )
        if lang == "Python":
            _analyze_python(text, summary)
        elif lang in {"TypeScript", "JavaScript", "Vue", "Svelte"}:
            _analyze_js_ts(text, summary)
        elif lang == "PHP":
            _analyze_php(text, summary)
        elif lang == "Kotlin":
            _analyze_kotlin(text, summary)
        elif lang == "Dart":
            _analyze_dart(text, summary)
        elif lang == "Swift":
            _analyze_swift(text, summary)
        elif lang == "HTML":
            _analyze_html(text, summary)
        elif lang == "Java":
            _analyze_regex_symbols(text, summary)

        summaries.append(summary)

        if path.name.lower() in KEY_FILENAMES and len(key_configs) < 12:
            snippet = text[:max_config_chars].strip()
            if len(text) > max_config_chars:
                snippet += "\n... (truncated)"
            key_configs[rel_posix] = snippet

    return RepoScan(
        root=root,
        total_files=len(summaries),
        skipped_files=skipped,
        language_files=dict(lang_files.most_common()),
        language_lines=dict(lang_lines.most_common()),
        files=summaries,
        key_configs=key_configs,
    )


def render_repo_map(scan: RepoScan) -> str:
    """Render a RepoScan into a concise Markdown document for downstream agents."""
    lines = [
        "# Repository Map",
        "",
        f"- **Scanned files:** {scan.total_files} (skipped: {scan.skipped_files})",
        "",
        "## Language Breakdown",
        "| Language | Files | Lines |",
        "|---|---:|---:|",
    ]
    for lang, count in scan.language_files.items():
        lines.append(f"| {lang} | {count} | {scan.language_lines.get(lang, 0)} |")

    lines.extend(["", "## File Tree"])
    for f in scan.files:
        lines.append(f"- `{f.path}` ({f.language}, {f.lines} lines)")

    symbol_files = [
        f
        for f in scan.files
        if f.classes or f.functions or f.imports or f.routes or f.parse_error
    ]
    if symbol_files:
        lines.extend(["", "## Code Structure (AST & Symbols)"])
        for f in symbol_files:
            lines.append(f"### `{f.path}`")
            if f.parse_error:
                lines.append(f"- Parse error: {f.parse_error}")
            if f.imports:
                lines.append(f"- Imports/Assets: {', '.join(f'`{i}`' for i in f.imports)}")
            if f.classes:
                lines.append(f"- Types/Classes: {', '.join(f'`{c}`' for c in f.classes)}")
            if f.functions:
                fns = ", ".join(f"`{fn}`" for fn in f.functions)
                lines.append(f"- Functions/Components: {fns}")
            if f.routes:
                lines.append(f"- Routes/Endpoints: {', '.join(f'`{r}`' for r in f.routes)}")

    if scan.key_configs:
        lines.extend(["", "## Key Project Files"])
        for path, snippet in scan.key_configs.items():
            lines.extend([f"### `{path}`", "```", snippet, "```"])

    return "\n".join(lines) + "\n"
