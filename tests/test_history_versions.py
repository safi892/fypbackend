"""Tests for history titles, version chaining (v1, v2, v3), and diff endpoints."""

from fastapi.testclient import TestClient

from app.core.database import initialize_database
from app.main import app
from app.services.history_service import record_history

client = TestClient(app)


def _register_and_get_token(email: str) -> tuple[str, int]:
    res = client.post(
        "/auth/register",
        json={
            "name": "Version Tester",
            "email": email,
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    if res.status_code == 409:
        res = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert res.status_code == 200
    body = res.json()
    return body["token"], body["user"]["id"]


def test_history_title_versions_and_diff():
    initialize_database()
    token, user_id = _register_and_get_token("version_test_user@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    v1_code = "int add(int a, int b) {\n    return a + b;\n}"
    v2_code = "int add(int a, int b) {\n    return a + b;\n}\nint sub(int a, int b) {\n    return a - b;\n}"

    v1_id = record_history(
        user_id=user_id,
        title="math_utils.cpp",
        input_code=v1_code,
        commented_code=v1_code,
        explanation="Adds two ints",
        source="mobile",
    )
    # Auto-chains by matching title even without parent_id
    v2_id = record_history(
        user_id=user_id,
        title="math_utils.cpp",
        input_code=v2_code,
        commented_code=v2_code,
        explanation="Adds and subtracts two ints",
        source="mobile",
    )

    ver_res = client.get(f"/analyze/history/{v1_id}/versions", headers=headers)
    assert ver_res.status_code == 200
    ver_body = ver_res.json()
    assert ver_body["title"] == "math_utils.cpp"
    assert len(ver_body["versions"]) >= 2
    versions_nums = [v["version"] for v in ver_body["versions"]]
    assert versions_nums[0] > versions_nums[-1]

    diff_res = client.get(
        f"/analyze/history/diff?old_id={v1_id}&new_id={v2_id}", headers=headers
    )
    assert diff_res.status_code == 200
    diff_body = diff_res.json()
    assert "sub" in diff_body["added_functions"]
    assert any(line["kind"] == "added" and "sub" in line["text"] for line in diff_body["lines"])
