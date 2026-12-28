import uuid

import pytest

from app import db

PAGE_TEXT = "<!doctype html>\n<html lang=en>\n<title>404 Not Found</title>"
BAD_IDS = [PAGE_TEXT, "a9f82f844f8b961bc5c4565f5a12db8b", "x", "", None, 7, ["a"], "0" * 5000]
ID_ENDPOINTS = [
    "/api/trigger", "/api/bypass", "/api/admin/check", "/api/admin/enroll",
    "/api/admin/devices", "/api/admin/code", "/api/admin/logs", "/api/admin/config",
    "/api/admin/invites", "/api/admin/invites/create", "/api/admin/invites/revoke",
    "/api/admin/devices/remove", "/api/enroll/submit",
]


@pytest.mark.parametrize("url", ID_ENDPOINTS)
@pytest.mark.parametrize("bad", BAD_IDS)
def test_id_that_is_not_random_is_refused(client, url, bad):
    for stored in (PAGE_TEXT, "x"):
        db.enroll_admin_device(stored, "bad row", "super_admin")
    reply = client.post(url, json={"fingerprint": bad, "pin": "test-pin", "code": "1"})
    assert reply.status_code in (400, 403)
    assert not reply.get_json()["ok"]


def test_own_random_id_still_enrols_and_opens(client):
    device = str(uuid.uuid4())
    assert client.post("/api/admin/enroll", json={"fingerprint": device, "pin": "test-pin"}).status_code == 200
    assert client.post("/api/bypass", json={"fingerprint": device}).get_json()["ok"]
    assert client.post("/api/bypass", json={"fingerprint": str(uuid.uuid4())}).status_code == 403
