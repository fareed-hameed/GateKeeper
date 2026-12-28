"""The owner tunes how long the page waits after the gate confirms, before it says open."""
import uuid

import pytest

from app import db
from app.auth import get_daily_code

from .conftest import SECRET


@pytest.fixture
def owner(client):
    device = str(uuid.uuid4())
    db.enroll_admin_device(device, "Owner", role="super_admin")
    return device


def save(client, device, value):
    return client.post("/api/admin/settings", json={"fingerprint": device, "open_delay_ms": value})


def press(client):
    visitor = {"fingerprint": str(uuid.uuid4()), "code": get_daily_code(SECRET)}
    return client.post("/api/trigger", json=visitor).get_json()


def test_delay_is_two_seconds_until_changed(client, owner):
    assert press(client)["open_delay_ms"] == 2000
    config = client.post("/api/admin/config", json={"fingerprint": owner}).get_json()["config"]
    assert config["open_delay_ms"] == 2000


@pytest.mark.parametrize("value", [0, 3500, 10000])
def test_owner_change_reaches_visitors_and_enrolled_phones(client, owner, value):
    assert save(client, owner, value).get_json() == {"ok": True}
    assert press(client)["open_delay_ms"] == value
    assert client.post("/api/bypass", json={"fingerprint": owner}).get_json()["open_delay_ms"] == value


@pytest.mark.parametrize("value", [-1, 10001, "2000", 1.5, True, None, [1]])
def test_bad_value_is_refused_and_changes_nothing(client, owner, value):
    assert save(client, owner, value).status_code == 400
    assert press(client)["open_delay_ms"] == 2000


def test_only_the_owner_can_change_it(client):
    guest = str(uuid.uuid4())
    db.enroll_admin_device(guest, "Guest", role="admin")
    assert save(client, guest, 100).status_code == 403
    assert save(client, str(uuid.uuid4()), 100).status_code == 403
    assert press(client)["open_delay_ms"] == 2000
