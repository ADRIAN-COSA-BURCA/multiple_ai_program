"""Visual Rework Agent: multimodal screenshot-guided UI, layout, and interactivity fixer."""

from __future__ import annotations

from pydantic import BaseModel, Field

from factory.agents.backend import (
    MAX_FILES,
    RESERVED_PREFIX,
    GeneratedFile,
    artifact_type_for,
    normalize_output_path,
)
from factory.agents.base import AgentContext, AgentResult, ArtifactSpec
from factory.agents.prompts import prior, request_header
from factory.llm.base import LLMClient, LLMImage, LLMMessage, LLMUsage


class VisualReworkOutput(BaseModel):
    diagnosis: str = Field(
        description="Concise root-cause diagnosis of each visual, layout, or interactive bug spotted in the screenshots and code."
    )
    summary: str = Field(
        description="One or two sentences summarizing the exact surgical fixes applied."
    )
    files: list[GeneratedFile] = Field(
        description="ONLY the files that need to be modified or added, each returned in full."
    )


_VISUAL_REWORK_SYSTEM = (
    "You are a Principal Frontend & Visual QA Engineer specializing in surgical screenshot-guided "
    "UI rework for static websites and web applications.\n\n"
    "You will receive:\n"
    "1. One or more screenshots showing layout, alignment, styling, or interactive bugs.\n"
    "2. The user's exact description of what is broken or needs improvement.\n"
    "3. The relevant HTML, CSS, and JS files from the workspace plus the Pre-Built Vault manifest.\n\n"
    "REWORK RULES (STRICT):\n"
    "- Inspect EVERY screenshot carefully and cross-reference it with the provided HTML/CSS/JS.\n"
    "- Diagnose the exact CSS/DOM/JS root causes in 'diagnosis' (e.g. container max-width squeezing a "
    "2-column grid, mismatched Vault class or data-* attribute, missing JS event listener, uneven card heights).\n"
    "- Return ONLY the files that need to be modified (or newly created), each in FULL (no placeholders, "
    "no '// ...rest of file'). Do NOT re-emit untouched files.\n"
    "- FILE:// COMPATIBILITY: For static HTML5/CSS3/Vanilla JS sites, NEVER use '<script type=\"module\">' "
    "or ES export/import in browser scripts; always use classic '<script src=\"...\" defer></script>' + IIFE.\n"
    "- VAULT COMPATIBILITY: Preserve exact Vault HTML hooks (.shf-header-inner, ul.shf-nav-list, "
    "data-bh-span=\"2x2\"/\"2x1\", data-cc-accept-all, data-sm-item, data-pat-root, data-lh-day) and "
    "prefer fixing layout widths/spacing in 'frontend/assets/css/site-overrides.css' or the HTML page.\n"
    "- VERIFY STYLESHEET LINKING (CRITICAL): If you put fixes in 'frontend/assets/css/site-overrides.css', "
    "CHECK EVERY HTML page to confirm '<link rel=\"stylesheet\" href=\"assets/css/site-overrides.css\">' "
    "is present in <head>! If it is missing, you MUST also return the updated HTML file(s) with that "
    "<link> tag added.\n"
    "- FIX ROOT HTML DEFECTS DIRECTLY: Watch for empty '<svg></svg>' tags (which explode buttons to "
    "300x150px and leave blank icon boxes) and misplaced '<div class=\"ts-switcher\">' bars outside "
    "'<div class=\"shf-theme-slot\" data-theme-switcher-slot>' — fix those directly in the HTML pages!\n"
    "- DARK/LIGHT THEME SELECTOR (CRITICAL): The site's theme switcher toggles '<html data-theme=\"dark\">' "
    "and '<html data-theme=\"light\">' (NOT just OS prefers-color-scheme!). ALWAYS write dark-mode CSS "
    "overrides using '[data-theme=\"dark\"] .selector { ... }' (and prefer Vault CSS variables like "
    "var(--bg), var(--surface), var(--text), var(--primary) instead of hardcoded light hex colors).\n"
    "- Ensure all multi-column grids use 'align-items: stretch' and equal-height sibling cards with "
    "'min-width: 0; overflow-wrap: break-word;' so text/inputs never clip or overflow.\n"
    "- Ensure every secondary page has a working navigation link and '← Back to Home' link to 'index.html'."
)


class VisualReworkAgent:
    """Multimodal rework specialist invoked during Add Feature / Modify when screenshots are attached."""

    role = "visual_rework"
    max_attempts = 2

    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def rework(
        self,
        ctx: AgentContext,
        *,
        existing_files: dict[str, str],
        instruction: str,
        screenshots: list[LLMImage],
        target_files: set[str] | None = None,
    ) -> tuple[AgentResult, str]:
        """Analyze screenshots + workspace files and return patched ArtifactSpecs + diagnosis."""
        target_lower = {t.replace("\\", "/").lower() for t in (target_files or set())}
        ordered = sorted(existing_files.items())
        if target_lower:
            ordered = sorted(
                ordered,
                key=lambda item: (0 if item[0].replace("\\", "/").lower() in target_lower else 1, item[0]),
            )

        file_blocks: list[str] = []
        budget = 96_000
        used = 0
        for rel, content in ordered:
            is_target = rel.replace("\\", "/").lower() in target_lower
            cap = 32_000 if is_target else 18_000
            clipped = content[:cap]
            if len(content) > cap:
                clipped += f"\n... (truncated at {cap} of {len(content)} chars)"
            block = f"### File: `{rel}`\n```\n{clipped}\n```\n"
            if not is_target and used + len(block) > budget and file_blocks:
                file_blocks.append(f"### File: `{rel}`\n(omitted for token budget)\n")
                continue
            file_blocks.append(block)
            used += len(block)

        screenshot_names = ", ".join(
            img.filename or f"screenshot_{idx + 1}.png"
            for idx, img in enumerate(screenshots)
        )
        user_prompt = (
            request_header(ctx)
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "vault_manifest", "Pre-Built Vault Assets & Adaptable Slots")
            + "\n"
            + prior(ctx, "media_manifest", "Generated Tier 3 Media Assets")
            + f"\n## User Rework Request\n{instruction.strip()}\n"
            + f"\n## Attached Screenshots ({len(screenshots)})\n"
            + f"Inspect the attached image(s): {screenshot_names}.\n"
            + "\n## Relevant Workspace Files\n"
            + "\n".join(file_blocks)
            + "\nDiagnose the visual/interactive issues from the screenshots and return ONLY the patched files in full."
        )

        base_messages = [
            LLMMessage(role="system", content=_VISUAL_REWORK_SYSTEM),
            LLMMessage(role="user", content=user_prompt, images=screenshots),
        ]
        last_error: Exception | None = None
        for attempt in range(self.max_attempts):
            messages = list(base_messages)
            if attempt > 0 and last_error is not None:
                messages.append(
                    LLMMessage(
                        role="user",
                        content=(
                            f"Previous visual rework attempt failed:\n{last_error}\n"
                            "Fix this exact issue and return valid patched files."
                        ),
                    )
                )
            try:
                resp = await self._llm.generate(
                    messages,
                    response_schema=VisualReworkOutput,
                    temperature=0.15,
                )
            except Exception as exc:
                last_error = exc
                continue
            parsed = resp.parsed
            if parsed is None:
                last_error = ValueError("VisualReworkAgent did not return structured output")
                continue
            if not parsed.files:
                last_error = ValueError("VisualReworkAgent returned no file patches")
                continue
            try:
                artifacts_by_key: dict[str, ArtifactSpec] = {}
                order: list[str] = []
                for f in parsed.files:
                    path = normalize_output_path(f.path)
                    key = path.lower()
                    if f"{key}/".startswith(RESERVED_PREFIX):
                        raise ValueError(
                            f"VisualReworkAgent may not write into {RESERVED_PREFIX}: {path}"
                        )
                    if key in artifacts_by_key:
                        raise ValueError(f"VisualReworkAgent returned duplicate path: {path}")
                    order.append(key)
                    artifacts_by_key[key] = ArtifactSpec(
                        name=path[:200],
                        path=path,
                        artifact_type=artifact_type_for(path),
                        content=f.content,
                    )
                if len(order) > MAX_FILES:
                    raise ValueError(
                        f"VisualReworkAgent returned too many files ({len(order)} > {MAX_FILES})"
                    )
                artifacts = [artifacts_by_key[k] for k in order]
                return (
                    AgentResult(
                        summary=parsed.summary,
                        artifacts=artifacts,
                        raw_output=parsed.model_dump(),
                        usage=resp.usage,
                    ),
                    parsed.diagnosis.strip(),
                )
            except ValueError as exc:
                last_error = exc
                continue
        raise last_error or ValueError("VisualReworkAgent produced no result")
