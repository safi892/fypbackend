"""Tests for stripping comments before sending C++ code to the LLM."""

from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.utils.text import strip_comments_preserve_lines

client = TestClient(app)


def test_strip_comments_preserve_lines_handles_blocks_inline_and_literals():
    source = '''/**
 * Function: add
 * Summary: Adds two ints.
 */
int add(int a, int b) {
    // Old note
    const char* url = "https://example.com/*keep*/";
    const char* raw = R"(// also keep inside raw string)";
    return a + b;  // dup  // dup
}'''
    cleaned = strip_comments_preserve_lines(source)

    assert "Function: add" not in cleaned
    assert "Old note" not in cleaned
    assert "// dup" not in cleaned
    assert '"https://example.com/*keep*/"' in cleaned
    assert 'R"(// also keep inside raw string)"' in cleaned
    assert "int add(int a, int b) {" in cleaned
    assert "return a + b;" in cleaned


def test_analyze_sends_comment_stripped_code_to_model():
    captured: dict[str, str] = {}

    def fake_run_model(code: str, analysis=None):
        captured["code"] = code
        return SimpleNamespace(
            commented_code="int add(int a, int b) {\n    return a + b;  // sum\n}",
            explanation="Adds two ints.",
            verified=True,
            line_comments=[],
            anchor_stats=None,
        )

    dirty_cpp = """/**
 * Old docstring
 */
int add(int a, int b) {
    return a + b;  // old comment  // old comment
}"""

    with patch("app.routers.analyze.model_service.run_model", side_effect=fake_run_model), \
         patch("app.core.database.get_cached_response", return_value=None), \
         patch("app.core.database.set_cached_response"):
        res = client.post("/analyze", json={"code": dirty_cpp})

    assert res.status_code == 200
    assert "Old docstring" not in captured["code"]
    assert "old comment" not in captured["code"]
    assert "int add(int a, int b)" in captured["code"]
    # Original input is preserved verbatim in the response.
    assert "Old docstring" in res.json()["input_code"]
