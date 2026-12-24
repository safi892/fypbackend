"""Tests for sharing code between accounts.

Covers the parts that are easy to get wrong: the recipient directory, self and
unknown recipients, per-side deletion, sender-only columns, recipient-only read,
and the abuse caps.
"""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from app.services import share_service


def _register(client: TestClient, name: str = "Tester") -> tuple[dict[str, str], int]:
    email = f"share_{uuid.uuid4().hex[:10]}@example.com"
    response = client.post(
        "/auth/register",
        json={
            "name": name,
            "email": email,
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    return {"Authorization": f"Bearer {body['token']}"}, int(body["user"]["id"])


def _payload(recipient_id: int, code: str = "int main() { return 0; }") -> dict:
    return {
        "recipient_id": recipient_id,
        "title": "main.cpp",
        "language": "cpp",
        "code": code,
        "note": "have a look",
        "explanation": "Purpose: prints a greeting.",
        "commented_code": "/** Entry point. */\nint main() { return 0; }",
    }


def test_recipient_directory_returns_names_only(client: TestClient) -> None:
    _, recipient_id = _register(client, "Recipient")
    sender_headers, sender_id = _register(client, "Sender")

    response = client.get("/shares/recipients", headers=sender_headers)
    assert response.status_code == 200, response.text
    recipients = response.json()["recipients"]

    entry = next(item for item in recipients if item["id"] == recipient_id)
    assert entry["name"] == "Recipient"
    # The directory must never leak addresses.
    assert "email" not in entry
    # The caller is not a valid recipient for themselves.
    assert all(item["id"] != sender_id for item in recipients)

    assert client.get("/shares/recipients").status_code == 401


def test_recipient_search_finds_accounts_past_the_first_page(client: TestClient) -> None:
    tag = uuid.uuid4().hex[:8]
    target_name = f"Zubair {tag}"
    _, target_id = _register(client, target_name)
    sender_headers, _ = _register(client, f"Sender {tag}")

    found = client.get(
        "/shares/recipients", headers=sender_headers, params={"q": f"Zubair {tag}"}
    ).json()["recipients"]
    assert [item["id"] for item in found] == [target_id]

    # No match means an empty list, not the whole directory.
    empty = client.get(
        "/shares/recipients", headers=sender_headers, params={"q": f"nobody-{tag}"}
    ).json()["recipients"]
    assert empty == []


def test_share_round_trip_and_per_side_delete(client: TestClient) -> None:
    recipient_headers, recipient_id = _register(client, "Recipient")
    sender_headers, _ = _register(client, "Sender")

    created = client.post("/shares", headers=sender_headers, json=_payload(recipient_id))
    assert created.status_code == 200, created.text
    body = created.json()
    share_id = body["id"]
    assert body["sender_name"] == "Sender"
    assert body["recipient_name"] == "Recipient"
    assert body["recipient_id"] == recipient_id
    assert "sender_email" not in body
    assert "recipient_email" not in body and "email" not in body

    inbox = client.get("/shares/inbox", headers=recipient_headers).json()
    assert inbox["total"] == 1
    assert inbox["items"][0]["read_at"] is None
    assert inbox["items"][0]["code"] == "int main() { return 0; }"
    # The sender's analysis travels with the share so the reader sees the same
    # explanation and annotated code instead of bare source.
    assert inbox["items"][0]["explanation"] == "Purpose: prints a greeting."
    assert "Entry point." in inbox["items"][0]["commented_code"]

    sent = client.get("/shares/sent", headers=sender_headers).json()
    assert sent["total"] == 1
    # Sent items name the recipient, so the app can show "who I sent to".
    assert sent["items"][0]["recipient_name"] == "Recipient"
    assert sent["items"][0]["sender_name"] == "Sender"

    # The sender cannot mark the recipient's share as read.
    assert client.post(f"/shares/{share_id}/read", headers=sender_headers).status_code == 404

    read = client.post(f"/shares/{share_id}/read", headers=recipient_headers)
    assert read.status_code == 200
    assert read.json()["read_at"] is not None

    # Recipient deletes: gone for them, still in the sender's Sent list.
    assert client.delete(f"/shares/{share_id}", headers=recipient_headers).status_code == 200
    assert client.get("/shares/inbox", headers=recipient_headers).json()["total"] == 0
    assert client.get("/shares/sent", headers=sender_headers).json()["total"] == 1

    # Sender deletes too: the row is gone for both.
    assert client.delete(f"/shares/{share_id}", headers=sender_headers).status_code == 200
    assert client.get("/shares/sent", headers=sender_headers).json()["total"] == 0

    # Nothing left to mark read.
    assert client.post(f"/shares/{share_id}/read", headers=recipient_headers).status_code == 404


def test_share_stats_counts_distinct_users_both_ways(client: TestClient) -> None:
    alice_headers, alice_id = _register(client, "Alice")
    bob_headers, bob_id = _register(client, "Bob")
    carol_headers, carol_id = _register(client, "Carol")

    # Alice -> Bob (twice), Alice -> Carol, Carol -> Alice.
    assert client.post("/shares", headers=alice_headers, json=_payload(bob_id)).status_code == 200
    assert client.post("/shares", headers=alice_headers, json=_payload(bob_id)).status_code == 200
    assert client.post("/shares", headers=alice_headers, json=_payload(carol_id)).status_code == 200
    assert client.post("/shares", headers=carol_headers, json=_payload(alice_id)).status_code == 200

    stats = client.get("/shares/stats", headers=alice_headers)
    assert stats.status_code == 200, stats.text
    body = stats.json()
    assert body["sent_to_users"] == 2       # Bob, Carol (distinct)
    assert body["sent_total"] == 3
    assert body["received_from_users"] == 1  # Carol
    assert body["received_total"] == 1
    assert body["unread_received"] == 1
    # Per-user lists for the Settings screen: name + how many shares with them.
    assert body["sent_to"] == [
        {"user_id": bob_id, "name": "Bob", "share_count": 2, "unread_count": 2, "read_count": 0},
        {"user_id": carol_id, "name": "Carol", "share_count": 1, "unread_count": 1, "read_count": 0},
    ]
    assert body["received_from"] == [
        {"user_id": carol_id, "name": "Carol", "share_count": 1, "unread_count": 1, "read_count": 0}
    ]

    # Bob sees the mirror image, and stats require auth.
    bob = client.get("/shares/stats", headers=bob_headers).json()
    assert bob["received_from_users"] == 1 and bob["sent_to_users"] == 0
    assert client.get("/shares/stats").status_code == 401


def test_share_rejects_self_unknown_and_anonymous(client: TestClient) -> None:
    headers, user_id = _register(client)

    assert client.post("/shares", headers=headers, json=_payload(user_id)).status_code == 400
    assert client.post("/shares", headers=headers, json=_payload(9_999_999)).status_code == 404

    assert client.get("/shares/inbox").status_code == 401


def test_share_rejects_oversized_code(client: TestClient) -> None:
    _, recipient_id = _register(client)
    sender_headers, _ = _register(client)

    response = client.post(
        "/shares",
        headers=sender_headers,
        json=_payload(recipient_id, code="x" * 200_001),
    )
    assert response.status_code == 422


def test_share_hourly_limit(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(share_service, "MAX_SHARES_PER_HOUR", 1)
    _, recipient_id = _register(client)
    sender_headers, _ = _register(client)

    payload = _payload(recipient_id)
    assert client.post("/shares", headers=sender_headers, json=payload).status_code == 200
    assert client.post("/shares", headers=sender_headers, json=payload).status_code == 429


def test_return_share_round_trip_and_multiple_rounds(client: TestClient) -> None:
    alice_headers, alice_id = _register(client, "Alice")
    bob_headers, bob_id = _register(client, "Bob")
    carol_headers, _ = _register(client, "Carol")

    created = client.post("/shares", headers=alice_headers, json=_payload(bob_id))
    assert created.status_code == 200, created.text
    original_id = created.json()["id"]

    # Only the recipient can return; the sender, a stranger and anonymous callers get 404/401.
    updated = {"code": "int main() { return 1; }", "note": "fixed return value"}
    assert client.post(f"/shares/{original_id}/return", json=updated).status_code == 401
    assert client.post(
        f"/shares/{original_id}/return", headers=alice_headers, json=updated
    ).status_code == 404
    assert client.post(
        f"/shares/{original_id}/return", headers=carol_headers, json=updated
    ).status_code == 404

    returned = client.post(f"/shares/{original_id}/return", headers=bob_headers, json=updated)
    assert returned.status_code == 200, returned.text
    body = returned.json()
    assert body["sender_id"] == bob_id and body["recipient_id"] == alice_id
    assert body["code"] == "int main() { return 1; }"
    assert body["note"] == "fixed return value"
    assert body["parent_share_id"] == original_id
    assert body["parent_title"] == "main.cpp"
    assert body["title"] == "main.cpp"
    assert body["read_at"] is None

    # Alice gets the returned code as an unread inbox item, so the UI shows a signal.
    inbox = client.get("/shares/inbox", headers=alice_headers).json()
    assert inbox["total"] == 1
    assert inbox["items"][0]["id"] == body["id"]
    assert inbox["items"][0]["read_at"] is None
    assert inbox["items"][0]["parent_share_id"] == original_id

    # Alice's sent list shows who returned updated code on the original share.
    sent = client.get("/shares/sent", headers=alice_headers).json()
    original = next(item for item in sent["items"] if item["id"] == original_id)
    assert original["returned_at"] is not None
    assert original["returned_by_name"] == "Bob"

    # Multiple rounds: Alice answers Bob's returned item, linked to it.
    reply = client.post(
        f"/shares/{body['id']}/return",
        headers=alice_headers,
        json={"code": "int main() { return 2; }"},
    )
    assert reply.status_code == 200, reply.text
    reply_body = reply.json()
    assert reply_body["recipient_id"] == bob_id
    assert reply_body["parent_share_id"] == body["id"]

    # Deleting the parent share on the recipient's side blocks further returns.
    assert client.delete(f"/shares/{original_id}", headers=bob_headers).status_code == 200
    assert client.post(
        f"/shares/{original_id}/return", headers=bob_headers, json=updated
    ).status_code == 404


def test_return_share_applies_same_limits(client: TestClient, monkeypatch) -> None:
    recipient_headers, recipient_id = _register(client, "Recipient")
    sender_headers, _ = _register(client, "Sender")

    share = client.post("/shares", headers=sender_headers, json=_payload(recipient_id))
    assert share.status_code == 200
    share_id = share.json()["id"]

    monkeypatch.setattr(share_service, "MAX_SHARES_PER_HOUR", 0)
    blocked = client.post(
        f"/shares/{share_id}/return",
        headers=recipient_headers,
        json={"code": "int main() { return 0; }"},
    )
    assert blocked.status_code == 429
