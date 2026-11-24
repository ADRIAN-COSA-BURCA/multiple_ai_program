"""Tests for the Code Inspector & Improver agent, static checks, and POST /inspect endpoint."""

from __future__ import annotations

from factory.agents.code_inspector import detect_code_language, run_static_checks


def test_detect_code_language_from_filename_and_heuristics():
    assert detect_code_language("app/main.py", "x = 1") == "python"
    assert detect_code_language("index.html", "<div></div>") == "html"
    assert detect_code_language("HomeScreen.kt", "fun a() {}") == "kotlin"
    assert detect_code_language("schema.sql", "SELECT 1;") == "sql"
    assert detect_code_language(None, "<?php echo 'hi'; ?>") == "php"
    assert detect_code_language(None, "SELECT * FROM users WHERE id = 1;") == "sql"
    assert detect_code_language(None, "def foo(x):\n    return x\n") == "python"
    assert detect_code_language("a.py", "x = 1", requested_language="typescript") == "typescript"


def test_static_checks_catch_syntax_alignment_secrets_and_sql_issues():
    # Python syntax error
    py_diags = run_static_checks("def broken(:\n    pass\n", language="python")
    assert any(d.tool == "python-ast" and d.severity == "error" for d in py_diags)

    # Hardcoded secret + mixed indentation alignment
    mixed = "def f():\n\tapi_key = 'sk_live_1234567890abcdef'\n    return api_key\n"
    sec_diags = run_static_checks(mixed, language="python")
    assert any(d.tool == "security-scan" for d in sec_diags)
    assert any(d.tool == "alignment" for d in sec_diags)

    # HTML unclosed script + missing img alt
    html_diags = run_static_checks("<img src='a.png'><script>const x=1;", language="html")
    assert any(d.tool == "html" and "Unclosed <script>" in d.message for d in html_diags)
    assert any(d.tool == "html-a11y" for d in html_diags)

    # CSS unbalanced braces
    css_diags = run_static_checks("body { color: red;\n", language="css")
    assert any(d.tool == "css" and d.severity == "error" for d in css_diags)

    # Invalid JSON
    json_diags = run_static_checks('{"a": [1, 2}', language="json")
    assert any(d.tool == "json" and d.severity == "error" for d in json_diags)

    # Dangerous SQL without WHERE
    sql_diags = run_static_checks("DELETE FROM users;", language="sql")
    assert any(d.tool == "sql-scan" and "WHERE" in d.message for d in sql_diags)


async def test_inspect_http_endpoint_full_file_and_partial_snippet(client):
    # 1. Full file inspection with static error + rewrite + unified diff
    resp = await client.post(
        "/inspect",
        json={
            "code": "def example(value):\n    return value\n",
            "filename": "utils.py",
            "language": "auto",
            "scope": "full_file",
            "include_rewrite": True,
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["detected_language"] == "python"
    assert data["scope"] == "full_file"
    assert 0 <= data["health_score"] <= 100
    assert len(data["findings"]) >= 1
    assert len(data["upgrade_suggestions"]) >= 1
    assert "def example(" in data["improved_code"]
    assert "--- a/utils.py" in data["unified_diff"]
    assert "+++ b/utils.py" in data["unified_diff"]

    # 2. Partial snippet inspection with rewrite disabled
    resp2 = await client.post(
        "/inspect",
        json={
            "code": "DELETE FROM sessions;",
            "language": "sql",
            "scope": "partial_snippet",
            "include_rewrite": False,
        },
    )
    assert resp2.status_code == 200, resp2.text
    data2 = resp2.json()
    assert data2["scope"] == "partial_snippet"
    assert any(d["tool"] == "sql-scan" for d in data2["static_diagnostics"])
    assert data2["improved_code"] == ""
    assert data2["unified_diff"] == ""
