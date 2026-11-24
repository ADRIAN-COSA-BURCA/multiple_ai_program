from factory.agents.auth_modes import ALLOWED_AUTH_MODES, parse_auth_directive


def test_parse_auth_directive():
    arch_md = (
        "# Architecture\n\n"
        "## Authentication\n"
        "**Auth mode:** `builtin`\n"
        "**Auth provider:** `Local DB`\n"
    )
    mode, provider = parse_auth_directive(arch_md)
    assert mode == "builtin"
    assert provider == "Local DB"


def test_parse_auth_directive_default_none():
    mode, provider = parse_auth_directive("# Architecture\n\nNo auth mentioned.")
    assert mode == "none"
    assert provider is None


def test_allowed_auth_modes():
    assert "none" in ALLOWED_AUTH_MODES["static_website"]
    assert "builtin" not in ALLOWED_AUTH_MODES["static_website"]
    assert "admin_only" in ALLOWED_AUTH_MODES["full_stack_web_app"]
    assert "api_key" in ALLOWED_AUTH_MODES["api_service"]
