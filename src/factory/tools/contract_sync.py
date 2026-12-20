"""Stage E4 — Contract-First OpenAPI -> TypeScript Sync.

Extracts backend API schemas and routes safely (without executing untrusted code) from:
1. An explicit `openapi.json` / `docs/openapi.json` if present in the workspace, OR
2. Python FastAPI + Pydantic v2 source files via `ast.parse` (zero code execution).

Produces:
- `docs/openapi_contract.json` (normalized OpenAPI 3.1-style schema + endpoints summary)
- `frontend/src/api/generated-types.ts` (strict TypeScript interfaces + typed `API_ENDPOINTS`)
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from factory.tools.workspace import WorkspaceTool

_HTTP_METHODS = frozenset({"get", "post", "put", "patch", "delete", "options", "head"})
_PY_TO_TS_PRIMITIVES: dict[str, str] = {
    "str": "string",
    "int": "number",
    "float": "number",
    "Decimal": "number",
    "bool": "boolean",
    "None": "null",
    "Any": "unknown",
    "object": "Record<string, unknown>",
    "datetime": "string",
    "date": "string",
    "time": "string",
    "UUID": "string",
    "bytes": "string",
}
_OPENAPI_TO_TS: dict[str, str] = {
    "string": "string",
    "integer": "number",
    "number": "number",
    "boolean": "boolean",
    "null": "null",
}
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ExtractedField(BaseModel):
    name: str
    ts_type: str
    optional: bool = False


class ExtractedSchema(BaseModel):
    name: str
    fields: list[ExtractedField] = Field(default_factory=list)


class ExtractedEndpoint(BaseModel):
    method: str
    path: str
    operation_name: str
    request_model: str | None = None
    response_model: str | None = None


class ContractSyncResult(BaseModel):
    source: str  # "openapi_json" | "python_ast"
    schemas: list[ExtractedSchema] = Field(default_factory=list)
    endpoints: list[ExtractedEndpoint] = Field(default_factory=list)
    openapi_json: str = ""
    typescript_code: str = ""


def _ast_type_to_ts(node: ast.expr | None) -> tuple[str, bool]:
    """Convert a Python typing AST annotation into `(ts_type, is_optional)`."""
    if node is None:
        return "unknown", False

    if isinstance(node, ast.Constant):
        if node.value is None:
            return "null", True
        if isinstance(node.value, str):
            return _PY_TO_TS_PRIMITIVES.get(node.value, node.value), False
        return json.dumps(node.value), False

    if isinstance(node, ast.Name):
        return _PY_TO_TS_PRIMITIVES.get(node.id, node.id), node.id == "None"

    if isinstance(node, ast.Attribute):
        return _PY_TO_TS_PRIMITIVES.get(node.attr, node.attr), False

    # PEP 604 union: `str | None` or `int | str`
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left_t, left_opt = _ast_type_to_ts(node.left)
        right_t, right_opt = _ast_type_to_ts(node.right)
        parts = [p for p in (left_t, right_t) if p]
        unique = list(dict.fromkeys(parts))
        return " | ".join(unique), (left_opt or right_opt)

    if isinstance(node, ast.Subscript):
        base_name = ""
        if isinstance(node.value, ast.Name):
            base_name = node.value.id
        elif isinstance(node.value, ast.Attribute):
            base_name = node.value.attr

        args = (
            list(node.slice.elts)
            if isinstance(node.slice, ast.Tuple)
            else [node.slice]
        )

        if base_name in ("list", "List", "Sequence", "Iterable", "set", "Set"):
            inner, _ = _ast_type_to_ts(args[0] if args else None)
            if " | " in inner:
                return f"Array<{inner}>", False
            return f"{inner}[]", False

        if base_name in ("dict", "Dict", "Mapping"):
            k_t, _ = _ast_type_to_ts(args[0] if len(args) > 0 else None)
            v_t, _ = _ast_type_to_ts(args[1] if len(args) > 1 else None)
            if k_t not in ("string", "number"):
                k_t = "string"
            return f"Record<{k_t}, {v_t}>", False

        if base_name == "Optional":
            inner, _ = _ast_type_to_ts(args[0] if args else None)
            return f"{inner} | null", True

        if base_name == "Union":
            rendered = [_ast_type_to_ts(a) for a in args]
            types = list(dict.fromkeys(t for t, _ in rendered))
            is_opt = any(opt for _, opt in rendered)
            return " | ".join(types), is_opt

        if base_name == "Literal":
            lits: list[str] = []
            for a in args:
                if isinstance(a, ast.Constant):
                    lits.append(json.dumps(a.value))
            return " | ".join(lits) if lits else "string", False

        if base_name == "Annotated" and args:
            return _ast_type_to_ts(args[0])

    return "unknown", False


def _is_pydantic_base(cls_node: ast.ClassDef, known_models: set[str]) -> bool:
    for base in cls_node.bases:
        name = ""
        if isinstance(base, ast.Name):
            name = base.id
        elif isinstance(base, ast.Attribute):
            name = base.attr
        if name == "BaseModel" or name in known_models:
            return True
    return False


def _extract_str_constant(node: ast.expr | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _extract_router_prefixes(tree: ast.Module) -> dict[str, str]:
    prefixes: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or not isinstance(node.value, ast.Call):
            continue
        func_name = ""
        if isinstance(node.value.func, ast.Name):
            func_name = node.value.func.id
        elif isinstance(node.value.func, ast.Attribute):
            func_name = node.value.func.attr
        if func_name != "APIRouter":
            continue
        for kw in node.value.keywords:
            if kw.arg == "prefix":
                val = _extract_str_constant(kw.value)
                if val is not None:
                    prefixes[target.id] = val.rstrip("/")
    return prefixes


def _render_typescript(
    schemas: list[ExtractedSchema],
    endpoints: list[ExtractedEndpoint],
    source: str,
) -> str:
    lines: list[str] = [
        "/*",
        f" * AUTO-GENERATED API CONTRACT (source: {source}).",
        " * Do not drift from backend Pydantic/OpenAPI schemas.",
        " */",
        "",
    ]
    for schema in schemas:
        if not _IDENT_RE.match(schema.name):
            continue
        lines.append(f"export interface {schema.name} {{")
        if not schema.fields:
            lines.append("  [key: string]: unknown;")
        else:
            for fld in schema.fields:
                opt_mark = "?" if fld.optional else ""
                lines.append(f"  {fld.name}{opt_mark}: {fld.ts_type};")
        lines.append("}")
        lines.append("")

    if endpoints:
        lines.append("export interface ApiEndpointSpec {")
        lines.append("  method: string;")
        lines.append("  path: string;")
        lines.append("  requestModel?: string;")
        lines.append("  responseModel?: string;")
        lines.append("}")
        lines.append("")
        lines.append("export const API_ENDPOINTS: Record<string, ApiEndpointSpec> = {")
        seen_keys: set[str] = set()
        for ep in endpoints:
            key = ep.operation_name
            if not _IDENT_RE.match(key):
                key = re.sub(r"[^A-Za-z0-9_]+", "_", key).strip("_") or "endpoint"
            if key in seen_keys:
                key = f"{ep.method.lower()}_{key}"
            seen_keys.add(key)
            parts = [
                f"method: {json.dumps(ep.method)}",
                f"path: {json.dumps(ep.path)}",
            ]
            if ep.request_model:
                parts.append(f"requestModel: {json.dumps(ep.request_model)}")
            if ep.response_model:
                parts.append(f"responseModel: {json.dumps(ep.response_model)}")
            lines.append(f"  {key}: {{ {', '.join(parts)} }},")
        lines.append("};")
        lines.append("")

    return "\n".join(lines)


def _render_openapi_summary(
    schemas: list[ExtractedSchema],
    endpoints: list[ExtractedEndpoint],
) -> str:
    paths: dict[str, dict[str, Any]] = {}
    for ep in endpoints:
        entry: dict[str, Any] = {"operationId": ep.operation_name}
        if ep.request_model:
            entry["requestBodyModel"] = ep.request_model
        if ep.response_model:
            entry["responseModel"] = ep.response_model
        paths.setdefault(ep.path, {})[ep.method.lower()] = entry

    doc = {
        "openapi": "3.1.0",
        "info": {"title": "Generated Factory API Contract", "version": "1.0.0"},
        "paths": paths,
        "components": {
            "schemas": {
                s.name: {
                    "type": "object",
                    "properties": {
                        f.name: {"tsType": f.ts_type, "optional": f.optional}
                        for f in s.fields
                    },
                }
                for s in schemas
            }
        },
    }
    return json.dumps(doc, indent=2)


def _openapi_prop_to_ts(prop: dict[str, Any]) -> str:
    if "$ref" in prop and isinstance(prop["$ref"], str):
        return prop["$ref"].rsplit("/", 1)[-1]
    if "enum" in prop and isinstance(prop["enum"], list):
        return " | ".join(json.dumps(v) for v in prop["enum"])
    if "anyOf" in prop and isinstance(prop["anyOf"], list):
        parts = list(dict.fromkeys(_openapi_prop_to_ts(p) for p in prop["anyOf"]))
        return " | ".join(parts) or "unknown"
    t = prop.get("type")
    if isinstance(t, list):
        parts = [_OPENAPI_TO_TS.get(item, "unknown") for item in t]
        return " | ".join(dict.fromkeys(parts))
    if t == "array":
        inner = _openapi_prop_to_ts(prop.get("items") or {})
        return f"Array<{inner}>" if " | " in inner else f"{inner}[]"
    if t == "object":
        addl = prop.get("additionalProperties")
        if isinstance(addl, dict):
            return f"Record<string, {_openapi_prop_to_ts(addl)}>"
        return "Record<string, unknown>"
    base = _OPENAPI_TO_TS.get(str(t), "unknown")
    if prop.get("nullable") is True and "null" not in base:
        return f"{base} | null"
    return base


def extract_from_openapi_json(spec: dict[str, Any]) -> ContractSyncResult:
    """Convert an OpenAPI 3.x dict into `ContractSyncResult` with strict TypeScript types."""
    schemas: list[ExtractedSchema] = []
    raw_schemas = (spec.get("components") or {}).get("schemas") or {}
    for name, body in raw_schemas.items():
        if not isinstance(body, dict):
            continue
        req = set(body.get("required") or [])
        fields: list[ExtractedField] = []
        for fname, fprop in (body.get("properties") or {}).items():
            if not isinstance(fprop, dict):
                continue
            fields.append(
                ExtractedField(
                    name=fname,
                    ts_type=_openapi_prop_to_ts(fprop),
                    optional=(fname not in req),
                )
            )
        schemas.append(ExtractedSchema(name=name, fields=fields))

    endpoints: list[ExtractedEndpoint] = []
    for path, methods in (spec.get("paths") or {}).items():
        if not isinstance(methods, dict):
            continue
        for method, meta in methods.items():
            if method.lower() not in _HTTP_METHODS or not isinstance(meta, dict):
                continue
            op_id = str(meta.get("operationId") or f"{method.lower()}_{path}")
            req_model: str | None = None
            rb = (
                ((meta.get("requestBody") or {}).get("content") or {})
                .get("application/json", {})
                .get("schema", {})
            )
            if isinstance(rb, dict) and "$ref" in rb:
                req_model = str(rb["$ref"]).rsplit("/", 1)[-1]
            res_model: str | None = None
            for code in ("200", "201"):
                rs = (
                    (((meta.get("responses") or {}).get(code) or {}).get("content") or {})
                    .get("application/json", {})
                    .get("schema", {})
                )
                if isinstance(rs, dict) and "$ref" in rs:
                    res_model = str(rs["$ref"]).rsplit("/", 1)[-1]
                    break
            endpoints.append(
                ExtractedEndpoint(
                    method=method.upper(),
                    path=path,
                    operation_name=op_id,
                    request_model=req_model,
                    response_model=res_model,
                )
            )

    ts = _render_typescript(schemas, endpoints, source="openapi_json")
    return ContractSyncResult(
        source="openapi_json",
        schemas=schemas,
        endpoints=endpoints,
        openapi_json=json.dumps(spec, indent=2),
        typescript_code=ts,
    )


def extract_from_python_ast(workspace: WorkspaceTool) -> ContractSyncResult:
    """Safely parse FastAPI routes & Pydantic models via Python AST (zero code execution)."""
    py_files = [
        rel
        for rel in workspace.list_files()
        if rel.endswith(".py")
        and not rel.startswith(("tests/", "docs/", ".venv/", "frontend/"))
        and "/tests/" not in rel
    ]

    trees: list[tuple[str, ast.Module]] = []
    for rel in sorted(py_files):
        try:
            src = workspace.read_text(rel)
            trees.append((rel, ast.parse(src, filename=rel)))
        except (OSError, UnicodeDecodeError, SyntaxError):
            continue

    known_models: set[str] = set()
    schemas_by_name: dict[str, ExtractedSchema] = {}
    endpoints: list[ExtractedEndpoint] = []

    # Pass 1: discover all Pydantic BaseModel subclasses (two passes handle inheritance)
    for _ in range(2):
        for _, tree in trees:
            for node in tree.body:
                if isinstance(node, ast.ClassDef) and _is_pydantic_base(node, known_models):
                    known_models.add(node.name)

    for _, tree in trees:
        for node in tree.body:
            if not isinstance(node, ast.ClassDef) or node.name not in known_models:
                continue
            fields: list[ExtractedField] = []
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    fname = stmt.target.id
                    if fname.startswith("_") or fname == "model_config":
                        continue
                    ts_type, is_opt = _ast_type_to_ts(stmt.annotation)
                    has_default = stmt.value is not None
                    fields.append(
                        ExtractedField(
                            name=fname,
                            ts_type=ts_type,
                            optional=(is_opt or has_default),
                        )
                    )
            schemas_by_name[node.name] = ExtractedSchema(name=node.name, fields=fields)

    # Pass 2: discover FastAPI / APIRouter route decorators
    for _, tree in trees:
        prefixes = _extract_router_prefixes(tree)
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for dec in node.decorator_list:
                if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
                    continue
                method = dec.func.attr.lower()
                if method not in _HTTP_METHODS:
                    continue
                owner = dec.func.value.id if isinstance(dec.func.value, ast.Name) else ""
                route_path = _extract_str_constant(dec.args[0]) if dec.args else ""
                if route_path is None:
                    continue
                prefix = prefixes.get(owner, "")
                full_path = f"{prefix}{route_path}" or "/"

                response_model: str | None = None
                for kw in dec.keywords:
                    if kw.arg == "response_model":
                        rm_ts, _ = _ast_type_to_ts(kw.value)
                        if rm_ts != "unknown":
                            response_model = rm_ts

                request_model: str | None = None
                for arg in node.args.args:
                    if arg.annotation is not None:
                        arg_ts, _ = _ast_type_to_ts(arg.annotation)
                        if arg_ts in known_models:
                            request_model = arg_ts
                            break

                endpoints.append(
                    ExtractedEndpoint(
                        method=method.upper(),
                        path=full_path,
                        operation_name=node.name,
                        request_model=request_model,
                        response_model=response_model,
                    )
                )

    schemas = list(schemas_by_name.values())
    ts = _render_typescript(schemas, endpoints, source="python_ast")
    openapi_json = _render_openapi_summary(schemas, endpoints)
    return ContractSyncResult(
        source="python_ast",
        schemas=schemas,
        endpoints=endpoints,
        openapi_json=openapi_json,
        typescript_code=ts,
    )


def sync_backend_contracts(workspace: WorkspaceTool) -> ContractSyncResult | None:
    """Extract backend contracts if OpenAPI JSON or FastAPI/Pydantic files exist, else None."""
    for candidate in ("docs/openapi.json", "openapi.json", "backend/openapi.json"):
        if (workspace.root / candidate).is_file():
            try:
                spec = json.loads(workspace.read_text(candidate))
                if isinstance(spec, dict) and ("paths" in spec or "components" in spec):
                    res = extract_from_openapi_json(spec)
                    if res.schemas or res.endpoints:
                        return res
            except (OSError, json.JSONDecodeError):
                pass

    ast_res = extract_from_python_ast(workspace)
    if ast_res.schemas or ast_res.endpoints:
        return ast_res
    return None


def verify_typescript_contract(workspace_root: Path) -> tuple[bool, str]:
    """Verify generated TypeScript contract syntax and run `tsc --noEmit` if installed."""
    ts_path = workspace_root / "frontend" / "src" / "api" / "generated-types.ts"
    if not ts_path.is_file():
        return True, "No generated-types.ts present (skipped)."

    content = ts_path.read_text(encoding="utf-8", errors="replace")
    if content.count("{") != content.count("}"):
        return False, "Unbalanced braces detected in frontend/src/api/generated-types.ts."
    if "export interface " not in content and "export const API_ENDPOINTS" not in content:
        return False, "frontend/src/api/generated-types.ts contains no exported types or endpoints."

    fe_dir = workspace_root / "frontend"
    tsconfig = fe_dir / "tsconfig.json"
    local_tsc = fe_dir / "node_modules" / ".bin" / "tsc"
    if tsconfig.is_file() and local_tsc.is_file():
        try:
            proc = subprocess.run(
                [str(local_tsc), "--noEmit"],
                cwd=str(fe_dir),
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            if proc.returncode != 0:
                detail = (proc.stdout + "\n" + proc.stderr).strip()[:1500]
                return False, f"tsc --noEmit failed:\n{detail}"
            return True, "TypeScript contract verified via tsc --noEmit."
        except (OSError, subprocess.SubprocessError) as exc:
            return False, f"tsc execution failed: {exc}"

    return True, "TypeScript contract syntax verified."
