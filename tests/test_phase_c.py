"""Phase C tests: HTML/CSS/asset + config runner checks and mobile/cloud blueprints."""

from __future__ import annotations

from factory.agents.base import AgentContext
from factory.agents.blueprint import select_blueprint
from factory.agents.frontend import FrontendAgent
from factory.llm import FakeLLMClient
from factory.runner_service import execute_snapshot_tests


def test_runner_validates_static_html_css_and_broken_assets():
    # 1. Valid static HTML + CSS passes
    ok = execute_snapshot_tests(
        {
            "frontend/index.html": (
                "<!doctype html><html><head><title>Site</title>"
                "<link rel='stylesheet' href='styles.css'></head>"
                "<body><h1>Hello</h1><script src='https://cdn.example.com/lib.js'></script></body>"
                "</html>"
            ),
            "frontend/styles.css": "body { color: #fff; background: #000; }\n",
        }
    )
    assert ok.verdict == "passed"
    assert "html/css check" in ok.command

    # 2. Broken local CSS reference fails
    broken_ref = execute_snapshot_tests(
        {
            "frontend/index.html": (
                "<!doctype html><html><head>"
                "<link rel='stylesheet' href='missing.css'></head><body></body></html>"
            ),
        }
    )
    assert broken_ref.verdict == "failed"
    assert "broken local <link> reference 'missing.css'" in broken_ref.stderr

    # 3. Unbalanced CSS braces fail
    bad_css = execute_snapshot_tests(
        {
            "frontend/styles.css": "body { color: red;\n",
        }
    )
    assert bad_css.verdict == "failed"
    assert "CSS syntax error" in bad_css.stderr


def test_runner_catches_invalid_json_and_yaml_configs():
    bad_json = execute_snapshot_tests(
        {
            "vercel.json": '{"rewrites": [}',
        }
    )
    assert bad_json.verdict == "failed"
    assert "invalid JSON" in bad_json.stderr

    bad_yaml = execute_snapshot_tests(
        {
            "docker-compose.yml": "services:\n  web:\n    ports: [3000\n",
        }
    )
    assert bad_yaml.verdict == "failed"
    assert "invalid YAML" in bad_yaml.stderr


def test_mobile_and_cloud_edge_blueprints():
    rn = select_blueprint(stack="React Native Expo TypeScript mobile app")
    assert "React Native + Expo + TypeScript" in rn
    assert "expo-secure-store" in rn

    fl = select_blueprint(stack="Flutter Dart mobile app")
    assert "Flutter + Dart" in fl
    assert "pubspec.yaml" in fl

    cloud = select_blueprint(stack="static portfolio site", hosting="Cloudflare Pages and Supabase")
    assert "Cloud Edge & Serverless" in cloud
    assert "wrangler.toml" in cloud


def test_frontend_agent_recognizes_flutter_and_react_native_as_mobile():
    agent = FrontendAgent(FakeLLMClient())
    for stack in ("Flutter Dart app", "React Native Expo app", "Android Kotlin Compose app"):
        ctx = AgentContext(
            run_id="r1",
            task_id="t1",
            project_name="mob",
            prompt=f"Build a {stack}",
            task_title="Frontend",
            prior_artifacts={"architecture": f"# Architecture\n- {stack}\n"},
        )
        prompt = agent.build_user_prompt(ctx)
        assert "This is a MOBILE APP project." in prompt
