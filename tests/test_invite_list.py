import uuid
from datetime import timedelta

import pytest

from app import db


def add(label, expires_in_days, *, used=0, active=1):
    expires = (db.now_local() + timedelta(days=expires_in_days)).isoformat()
    conn = db.get_db()
    conn.execute(
        "INSERT INTO invite_tokens (token, label, created_by, expires_at, max_uses, used_count, active)"
        " VALUES (?, ?, 'owner', ?, 1, ?, ?)",
        (label, label, expires, used, active),
    )
    conn.commit()
    conn.close()


@pytest.mark.parametrize(
    "label, days, extra, status, group",
    [
        ("open", 2, {}, "active", "active"),
        ("late", -1, {}, "expired", "ended"),
        ("done", 2, {"used": 1}, "used", "ended"),
        ("stopped", 2, {"active": 0}, "revoked", "ended"),
        ("used, then past its date", -5, {"used": 1}, "used", "ended"),
        ("month ago", -31, {}, "expired", "older"),
        ("used long ago", -31, {"used": 1}, "used", "older"),
    ],
)
def test_each_link_lands_in_one_group(app, label, days, extra, status, group):
    add(label, days, **extra)
    [invite] = db.list_invite_tokens()
    assert (invite["status"], invite["group"]) == (status, group)


def test_only_super_admin_can_list(client):
    guest, owner = str(uuid.uuid4()), str(uuid.uuid4())
    db.enroll_admin_device(guest, "Guest", role="admin")
    db.enroll_admin_device(owner, "Owner", role="super_admin")
    assert client.post("/api/admin/invites", json={"fingerprint": guest}).status_code == 403
    assert client.post("/api/admin/invites", json={"fingerprint": owner}).status_code == 200
