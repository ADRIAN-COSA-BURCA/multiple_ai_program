"""Repository scanner, Python AST mapper, and Markdown repo-map renderer."""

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
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".php": "PHP",
    ".java": "Java",
    ".sql": "SQL",
    ".html": "HTML",
    ".css": "CSS",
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
        "composer.json",
        "pom.xml",
        "build.gradle",
        "dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "readme.md",
    }
)

_BINARY_EXTS: frozenset[str] = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".ico",
        ".pdf",
        ".zip",
        ".gz",
        ".tar",
        ".woff",
        ".woff2",
        ".ttf",
        ".exe",
        ".dll",
        ".so",
        ".pyc",
        ".db",
        ".sqlite3",
    }
)

_CLASS_RE = re.compile(
    r"^\s*(?:export\s+|public\s+|private\s+|protected\s+)?(?:abstract\s+|final\s+)?"
    r"(?:class|interface|record)\s+([A-Za-z_]\w*)",
    re.MULTILINE,
)
_FUNC_RE = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)", re.MULTILINE)


@dataclass(slots=True)
class FileSummary:
    path: str
    language: str
    lines: int
    size_bytes: int
    imports: list[str] = field(default_factory=list)
    classes: list[str] = field(default_factory=list)
    functions: list[str] = field(default_factory=list)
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

    summary.imports = sorted(set(imports))[:20]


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
        elif lang in {"TypeScript", "JavaScript", "PHP", "Java"}:
            _analyze_regex_symbols(text, summary)

        summaries.append(summary)

        if path.name.lower() in KEY_FILENAMES and len(key_configs) < 8:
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

    symbol_files = [f for f in scan.files if f.classes or f.functions or f.imports or f.parse_error]
    if symbol_files:
        lines.extend(["", "## Code Structure (AST & Symbols)"])
        for f in symbol_files:
            lines.append(f"### `{f.path}`")
            if f.parse_error:
                lines.append(f"- Parse error: {f.parse_error}")
            if f.imports:
                lines.append(f"- Imports: {', '.join(f'`{i}`' for i in f.imports)}")
            if f.classes:
                lines.append(f"- Classes: {', '.join(f'`{c}`' for c in f.classes)}")
            if f.functions:
                lines.append(f"- Functions: {', '.join(f'`{fn}`' for fn in f.functions)}")

    if scan.key_configs:
        lines.extend(["", "## Key Project Files"])
        for path, snippet in scan.key_configs.items():
            lines.extend([f"### `{path}`", "```", snippet, "```"])

    return "\n".join(lines) + "\n"
