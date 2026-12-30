"""Tests for /quizzes endpoints and Tree-sitter AST rule checking."""

from __future__ import annotations

# import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import config, database
from app.main import app
from app.services import quiz_rule_checker


@pytest.fixture()
def client(tmp_path: Path, monkeypatch) -> TestClient:
    db_file = tmp_path / "quiz_test.db"
    monkeypatch.setattr(config, "DB_PATH", str(db_file))
    monkeypatch.setattr(database, "DB_PATH", str(db_file))
    database.initialize_database()
    return TestClient(app)


def _register(client: TestClient, name: str) -> tuple[dict[str, str], int]:
    email = f"{name.lower()}@example.com"
    resp = client.post(
        "/auth/register",
        json={
            "name": name,
            "email": email,
            # "phone": f"03{uuid.uuid4().hex[:10]}",
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['token']}"}, int(data["user"]["id"])


def test_rule_checker_recursion_and_no_loops() -> None:
    rec = """
    int fact(int n) {
        if (n <= 1) return 1;
        return n * fact(n - 1);
    }
    """
    passed, failed, _ = quiz_rule_checker.check_rules(rec, ["recursion", "no_loops"])
    assert passed == ["recursion", "no_loops"]
    assert failed == []

    loop_code = """
    int fact(int n) {
        int res = 1;
        for (int i = 2; i <= n; i++) res *= i;
        return res;
    }
    """
    passed2, failed2, _ = quiz_rule_checker.check_rules(loop_code, ["recursion", "no_loops"])
    assert passed2 == []
    assert set(failed2) == {"recursion", "no_loops"}


def test_rule_checker_linked_list_and_bst() -> None:
    ll = """
    struct Node {
        int data;
        Node* next;
    };
    int main() { return 0; }
    """
    passed, failed, _ = quiz_rule_checker.check_rules(ll, ["linked_list", "bst"])
    assert passed == ["linked_list"]
    assert failed == ["bst"]

    bst = """
    struct TreeNode {
        int val;
        TreeNode* left;
        TreeNode* right;
    };
    TreeNode* search(TreeNode* root, int target) {
        if (!root || root->val == target) return root;
        if (target < root->val) return search(root->left, target);
        return search(root->right, target);
    }
    """
    passed2, failed2, _ = quiz_rule_checker.check_rules(bst, ["bst", "recursion"])
    assert passed2 == ["bst", "recursion"]
    assert failed2 == []


def test_rule_checker_custom_rules_and_aliases() -> None:
    code = """
    // should not match vector in comment
    class Box {
        int val;
    };
    int main() {
        int arr[3] = {1, 2, 3};
        Box b;
        return arr[0];
    }
    """
    passed, failed, details = quiz_rule_checker.check_rules(
        code,
        ["arrays", "include:class", "exclude:vector", "include:priority_queue", "exclude:Box"],
    )
    assert passed == ["arrays", "include:class", "exclude:vector"]
    assert failed == ["include:priority_queue", "exclude:box"]
    assert "Found required 'class'" in details["include:class"]
    assert "Forbidden term 'box'" in details["exclude:box"]


def test_quiz_end_to_end_and_report_counts(client: TestClient) -> None:
    teacher_h, _ = _register(client, "Teacher")
    alice_h, alice_id = _register(client, "Alice")
    bob_h, bob_id = _register(client, "Bob")
    carol_h, carol_id = _register(client, "Carol")
    stranger_h, _ = _register(client, "Stranger")

    created = client.post(
        "/quizzes",
        headers=teacher_h,
        json={
            "title": "Recursive Factorial",
            "description": "Write factorial using recursion and no loops.",
            "required_rules": ["recursion", "no_loops"],
            "student_ids": [alice_id, bob_id, carol_id],
            "allow_resubmit": True,
        },
    )
    assert created.status_code == 200, created.text
    quiz_id = created.json()["id"]
    assert created.json()["assigned_count"] == 3

    # Stranger cannot submit or view report
    assert (
        client.post(
            f"/quizzes/{quiz_id}/submit",
            headers=stranger_h,
            json={"code": "int main(){return 0;}"},
        ).status_code
        == 404
    )
    assert client.get(f"/quizzes/{quiz_id}/report", headers=alice_h).status_code == 404

    # Alice submits uncompilable code
    sub_alice = client.post(
        f"/quizzes/{quiz_id}/submit",
        headers=alice_h,
        json={"file_name": "alice.cpp", "code": "int main() { int x = ; return 0; }"},
    )
    assert sub_alice.status_code == 200, sub_alice.text
    assert sub_alice.json()["compiles"] is False
    assert sub_alice.json()["is_passing"] is False

    # Bob submits valid recursive solution
    bob_code = """
    int fact(int n) {
        if (n <= 1) return 1;
        return n * fact(n - 1);
    }
    int main() { return fact(5); }
    """
    sub_bob = client.post(
        f"/quizzes/{quiz_id}/submit",
        headers=bob_h,
        json={"file_name": "bob.cpp", "code": bob_code},
    )
    assert sub_bob.status_code == 200, sub_bob.text
    assert sub_bob.json()["compiles"] is True
    assert sub_bob.json()["rules_failed"] == []
    assert sub_bob.json()["is_passing"] is True
    assert sub_bob.json()["attempt_count"] == 1

    # Bob resubmits (allowed) -> attempt_count increments
    sub_bob2 = client.post(
        f"/quizzes/{quiz_id}/submit",
        headers=bob_h,
        json={"file_name": "bob_v2.cpp", "code": bob_code},
    )
    assert sub_bob2.status_code == 200
    assert sub_bob2.json()["attempt_count"] == 2

    # Teacher report shows Alice error, Bob passing, Carol pending
    report = client.get(f"/quizzes/{quiz_id}/report", headers=teacher_h)
    assert report.status_code == 200, report.text
    body = report.json()
    assert body["assigned_count"] == 3
    assert body["submitted_count"] == 2
    assert body["pending_count"] == 1
    assert body["pending_students"][0]["name"] == "Carol"
    assert body["compiled_count"] == 1
    assert body["compile_error_count"] == 1
    assert body["passing_count"] == 1

    # Teacher can view Bob's full submission history (newest first)
    hist = client.get(f"/quizzes/{quiz_id}/report/{bob_id}/history", headers=teacher_h)
    assert hist.status_code == 200, hist.text
    attempts = hist.json()["attempts"]
    assert len(attempts) == 2
    assert attempts[0]["attempt_number"] == 2
    assert attempts[0]["file_name"] == "bob_v2.cpp"
    assert attempts[1]["attempt_number"] == 1
    assert attempts[1]["file_name"] == "bob.cpp"
    # Non-teacher cannot view student submission history
    assert (
        client.get(f"/quizzes/{quiz_id}/report/{bob_id}/history", headers=alice_h).status_code
        == 404
    )


def test_quiz_no_resubmit_and_duplicate_detection(client: TestClient) -> None:
    teacher_h, _ = _register(client, "Prof")
    s1_h, s1_id = _register(client, "StuOne")
    s2_h, s2_id = _register(client, "StuTwo")

    quiz_id = client.post(
        "/quizzes",
        headers=teacher_h,
        json={
            "title": "Sum Function",
            "description": "Write add(a, b).",
            "required_rules": [],
            "student_ids": [s1_id, s2_id],
            "allow_resubmit": False,
        },
    ).json()["id"]

    code1 = "int add(int a, int b) {\n    return a + b;\n}\nint main() { return add(1, 2); }"
    # Same AST logic with renamed variables -> Type-2 clone
    code2 = "int add(int x, int y) {\n    return x + y;\n}\nint main() { return add(1, 2); }"

    assert (
        client.post(f"/quizzes/{quiz_id}/submit", headers=s1_h, json={"code": code1}).status_code
        == 200
    )
    assert (
        client.post(f"/quizzes/{quiz_id}/submit", headers=s1_h, json={"code": code1}).status_code
        == 409
    )
    assert (
        client.post(f"/quizzes/{quiz_id}/submit", headers=s2_h, json={"code": code2}).status_code
        == 200
    )

    report = client.get(f"/quizzes/{quiz_id}/report", headers=teacher_h).json()
    assert report["duplicate_count"] == 2
    for row in report["submissions"]:
        assert len(row["duplicate_matches"]) == 1
