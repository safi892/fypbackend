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
            # "phone": f"03{uuid.uuid4().hex[:10]}",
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
    assert body["sent_to_users"] == 2  # Bob, Carol (distinct)
    assert body["sent_total"] == 3
    assert body["received_from_users"] == 1  # Carol
    assert body["received_total"] == 1
    assert body["unread_received"] == 1
    # Per-user lists for the Settings screen: name + how many shares with them.
    assert body["sent_to"] == [
        {"user_id": bob_id, "name": "Bob", "share_count": 2, "unread_count": 2, "read_count": 0},
        {
            "user_id": carol_id,
            "name": "Carol",
            "share_count": 1,
            "unread_count": 1,
            "read_count": 0,
        },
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

    # Stranger and anonymous callers cannot update or read history; blank code is 422.
    updated = {"code": "int main() { return 1; }", "note": "fixed return value"}
    assert client.post(f"/shares/{original_id}/return", json=updated).status_code == 401
    assert (
        client.post(
            f"/shares/{original_id}/return", headers=carol_headers, json=updated
        ).status_code
        == 404
    )
    assert client.get(f"/shares/{original_id}/history", headers=carol_headers).status_code == 404
    assert (
        client.post(
            f"/shares/{original_id}/return", headers=bob_headers, json={"code": "   "}
        ).status_code
        == 422
    )

    # Recipient updates the SAME share in place (same id, sender/recipient unchanged).
    returned = client.post(f"/shares/{original_id}/return", headers=bob_headers, json=updated)
    assert returned.status_code == 200, returned.text
    body = returned.json()
    assert body["id"] == original_id
    assert body["sender_id"] == alice_id and body["recipient_id"] == bob_id
    assert body["code"] == "int main() { return 1; }"
    assert body["note"] == "fixed return value"
    assert body["title"] == "main.cpp"
    assert body["returned_at"] is not None
    assert body["returned_by_name"] == "Bob"

    # Alice does NOT receive a duplicate row in her inbox.
    inbox = client.get("/shares/inbox", headers=alice_headers).json()
    assert inbox["total"] == 0

    # Alice's sent list shows the same share with the new code and Bob as updater.
    sent = client.get("/shares/sent", headers=alice_headers).json()
    assert sent["total"] == 1
    assert sent["items"][0]["id"] == original_id
    assert sent["items"][0]["code"] == "int main() { return 1; }"
    assert sent["items"][0]["returned_at"] is not None
    assert sent["items"][0]["returned_by_name"] == "Bob"

    # Sender (Alice) can also update the same share in place.
    reply = client.post(
        f"/shares/{original_id}/return",
        headers=alice_headers,
        json={"code": "int main() { return 2; }", "note": "tweaked again"},
    )
    assert reply.status_code == 200, reply.text
    reply_body = reply.json()
    assert reply_body["id"] == original_id
    assert reply_body["code"] == "int main() { return 2; }"
    assert reply_body["returned_by_name"] == "Alice"

    # Update history lists both updates newest-first with updater names and code.
    history = client.get(f"/shares/{original_id}/history", headers=bob_headers)
    assert history.status_code == 200, history.text
    updates = history.json()["updates"]
    assert len(updates) == 2
    assert updates[0]["updated_by_name"] == "Alice"
    assert updates[0]["code"] == "int main() { return 2; }"
    assert updates[0]["note"] == "tweaked again"
    assert updates[1]["updated_by_name"] == "Bob"
    assert updates[1]["code"] == "int main() { return 1; }"

    # Deleting the share on Bob's side blocks him from further updates or history.
    assert client.delete(f"/shares/{original_id}", headers=bob_headers).status_code == 200
    assert (
        client.post(f"/shares/{original_id}/return", headers=bob_headers, json=updated).status_code
        == 404
    )
    assert client.get(f"/shares/{original_id}/history", headers=bob_headers).status_code == 404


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
