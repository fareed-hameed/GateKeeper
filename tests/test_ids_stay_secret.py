import uuid

import pytest

from app import db

ADMIN_READS = ["check", "devices", "code", "logs", "config", "invites"]


@pytest.fixture
def people(client):
    """Owner, invited guest and visitor, each with one log row."""
    ids = {name: str(uuid.uuid4()) for name in ("owner", "guest", "visitor")}
    db.enroll_admin_device(ids["owner"], "Owner phone", "super_admin")
    db.enroll_admin_device(ids["guest"], "Guest phone", "admin")
    for device in ids.values():
        db.log_access(device, code_valid=True, action_triggered=True)
    return ids


def call(client, path, device, **body):
    return client.post(f"/api/admin/{path}", json={"fingerprint": device, **body})


def listed(client, device):
    return {d["name"]: d for d in call(client, "devices", device).get_json()["devices"]}


@pytest.mark.parametrize("path", ADMIN_READS)
@pytest.mark.parametrize("caller", ["owner", "guest"])
def test_no_reply_contains_a_full_device_id(client, people, caller, path):
    reply = call(client, path, people[caller]).get_data(as_text=True)
    assert not [name for name, device in people.items() if device in reply]


def test_lists_still_show_a_short_id_and_which_phone_is_mine(client, people):
    devices = listed(client, people["guest"])
    assert devices["Owner phone"]["short_id"] == people["owner"][:8]
    assert [name for name, d in devices.items() if d["is_me"]] == ["Guest phone"]
    logs = call(client, "logs", people["guest"]).get_json()["logs"]
    assert {row["short_id"] for row in logs} == {device[:8] for device in people.values()}


def test_guest_cannot_act_as_owner_with_anything_from_the_replies(client, people):
    seen = [
        str(value)
        for path, key in (("devices", "devices"), ("logs", "logs"))
        for row in call(client, path, people["guest"]).get_json()[key]
        for value in row.values()
    ]
    assert {call(client, "invites/create", value).status_code for value in seen} == {403}


def test_owner_removes_a_guest_who_then_loses_access(client, people):
    target = listed(client, people["owner"])["Guest phone"]["id"]
    assert call(client, "devices/remove", people["owner"], target=target).get_json()["ok"]
    assert call(client, "code", people["guest"]).status_code == 403
    assert list(listed(client, people["owner"])) == ["Owner phone"]


def test_guest_removes_nobody_and_owner_cannot_remove_self(client, people):
    target = listed(client, people["owner"])["Owner phone"]["id"]
    assert call(client, "devices/remove", people["guest"], target=target).status_code == 403
    assert call(client, "devices/remove", people["owner"], target=target).status_code == 400
    assert len(listed(client, people["owner"])) == 2


@pytest.mark.parametrize("target", [None, "", 999, 10**30, -1, "1 OR 1=1", [1], {"id": 1}])
def test_unknown_target_removes_nothing(client, people, target):
    assert call(client, "devices/remove", people["owner"], target=target).status_code == 404
    assert len(listed(client, people["owner"])) == 2
