"""A visitor must never learn how long, or how often, a code can be reused."""
import uuid
from datetime import timedelta

import pytest

from app import db
from app.auth import get_daily_code

from .conftest import SECRET

DEVICE = str(uuid.uuid4())
REFUSED = {"ok": False, "error": "Code not accepted"}


def press(client, code=None):
    code = get_daily_code(SECRET) if code is None else code
    return client.post("/api/trigger", json={"fingerprint": DEVICE, "code": code})


def opened(monkeypatch, *minutes_ago):
    """Record earlier successful opens on this device, all inside today's code day."""
    now = db.now_local().replace(hour=12)
    for minutes in minutes_ago:
        monkeypatch.setattr(db, "now_local", lambda m=minutes: now - timedelta(minutes=m))
        db.log_access(DEVICE, code_valid=True, action_triggered=True)
    monkeypatch.setattr(db, "now_local", lambda: now)
    monkeypatch.setattr("app.auth._now_local", lambda: now)


def last_reason():
    conn = db.get_db()
    row = conn.execute("SELECT blocked_reason FROM access_log ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return row["blocked_reason"]


def test_success_reply_holds_no_reuse_hint(client):
    reply = press(client)
    assert reply.status_code == 200
    assert reply.get_json() == {
        "ok": True, "error": None, "cooldown_seconds": 15, "open_delay_ms": 2000,
    }


@pytest.mark.parametrize(
    "minutes, reason",
    [((60,), "window_expired"), ((9, 6, 3), "limit_exceeded")],
)
def test_used_up_code_looks_like_a_wrong_code(client, monkeypatch, minutes, reason):
    opened(monkeypatch, *minutes)
    used_up = press(client)
    assert last_reason() == reason  # the owner still sees the real reason
    wrong = press(client, "not-a-code")
    assert last_reason() == "invalid_code"
    assert used_up.get_json() == wrong.get_json() == REFUSED
    assert used_up.status_code == wrong.status_code == 403


def test_second_press_during_cooldown_only_says_wait(client):
    press(client)
    reply = press(client)
    assert reply.status_code == 429
    assert set(reply.get_json()) == {"ok", "error", "cooldown_seconds"}


def test_action_failure_is_not_reported_as_a_bad_code(client, monkeypatch):
    monkeypatch.setattr(
        "app.routes.trigger_action", lambda *a, **k: {"success": False, "error": "Action timed out"}
    )
    assert press(client).get_json()["error"] == "Action timed out"
