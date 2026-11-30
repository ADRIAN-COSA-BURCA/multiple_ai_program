"""Regression tests for P2 unification: unique AgentRoles, registry guard, demo.py, themes, JSX."""

from __future__ import annotations

import pytest

from factory.agents import (
    AgentRegistry,
    ArchitectAgent,
    AuthAgent,
    BackendAgent,
    CodeAnalystAgent,
    CodeInspectorAgent,
    DatabaseAnalystAgent,
    DatabaseArchitectAgent,
    DevOpsAgent,
    FrontendAgent,
    ProductManagerAgent,
    PromptAnalystAgent,
    QAVerifierAgent,
    SecurityReviewerAgent,
    TechLeadAgent,
    VisualReworkAgent,
)
from factory.agents.code_inspector import detect_code_language
from factory.agents.devops import DevOpsOutput
from factory.agents.visual_rework import VisualReworkOutput
from factory.llm.base import LLMMessage
from factory.llm.demo import demo_responder
from factory.llm.fake import FakeLLMClient
from factory.schemas.common import AgentRole
from factory.schemas.database_studio import DbAnalysisOutput, DbArchitectOutput
from factory.tools.themes import ThemeConfig, render_theme_preset_css


def test_p2_1_all_15_agents_have_unique_roles_and_registry_blocks_duplicates():
    llm = FakeLLMClient()
    backend = BackendAgent(llm)
    frontend = FrontendAgent(llm)
    agents = [
        PromptAnalystAgent(llm),
        ProductManagerAgent(llm),
        ArchitectAgent(llm),
        AuthAgent(llm),
        TechLeadAgent(llm),
        backend,
        frontend,
        QAVerifierAgent(llm, backend, frontend_agent=frontend),
        SecurityReviewerAgent(llm, backend_agent=backend, frontend_agent=frontend),
        CodeAnalystAgent(llm),
        CodeInspectorAgent(llm),
        DevOpsAgent(llm),
        DatabaseAnalystAgent(llm),
        DatabaseArchitectAgent(llm),
        VisualReworkAgent(llm),
    ]
    roles = [str(a.role) for a in agents]
    assert len(roles) == 15
    assert len(set(roles)) == 15
    assert set(roles) == {r.value for r in AgentRole}

    # AgentRegistry rejects silent duplicate overwrite unless replace=True
    reg = AgentRegistry([ProductManagerAgent(llm)])
    with pytest.raises(ValueError, match="already registered"):
        reg.register(ProductManagerAgent(llm))
    reg.register(ProductManagerAgent(llm), replace=True)


def test_p2_1_demo_responder_covers_all_4_previously_missing_schemas():
    msgs = [LLMMessage(role="user", content="demo")]
    for schema_cls in (DbAnalysisOutput, DbArchitectOutput, DevOpsOutput, VisualReworkOutput):
        raw = demo_responder(msgs, schema_cls)
        parsed = schema_cls.model_validate(raw)
        assert parsed is not None


def test_p2_2_minimal_mono_dark_mode_button_contrast_and_jsx_detection():
    css, _info = render_theme_preset_css(ThemeConfig(preset="minimal-mono"))
    assert "--primary-fg: #09090b;" in css
    assert "color: var(--primary-fg, #ffffff) !important;" in css

    tsx_code = (
        "import React from 'react';\n"
        "interface Props { title: string; }\n"
        "export default function Card({ title }: Props) {\n"
        "  return <div className=\"card\"><h1>{title}</h1></div>;\n"
        "}\n"
    )
    assert detect_code_language(None, tsx_code) == "tsx"

    jsx_code = (
        "import React from 'react';\n"
        "export default function Card({ title }) {\n"
        "  return <div className=\"card\"><h1>{title}</h1></div>;\n"
        "}\n"
    )
    assert detect_code_language(None, jsx_code) == "jsx"
