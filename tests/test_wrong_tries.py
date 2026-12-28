import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from app import db
from app.auth import get_daily_code


def code(client):
    cfg = client.application.config["GK"]
    return get_daily_code(cfg["code_secret"], cfg["code_length"])


def proxied(ip):
    """Headers on the https address. The caller can forge the first X-Forwarded-For entry."""
    return {"X-Real-IP": ip, "X-Forwarded-For": f"198.51.100.9, {ip}"}


def attempt(client, value, ip="203.0.113.1"):
    return client.post(
        "/api/trigger", json={"code": value, "fingerprint": str(uuid.uuid4())}, headers=proxied(ip)
    ).status_code


def peek(client, pin, ip="203.0.113.1"):
    return client.post("/api/admin/peek", json={"pin": pin}, headers=proxied(ip)).status_code


def test_sixth_try_is_refused_even_with_new_ids_and_the_right_code(client):
    assert [attempt(client, "no") for _ in range(6)] == [403] * 5 + [429]
    assert attempt(client, code(client)) == 429
    assert attempt(client, code(client), ip="203.0.113.2") == 200


def test_total_limit_holds_across_many_addresses(client):
    replies = [attempt(client, "no", ip=f"203.0.113.{n}") for n in range(25)]
    assert replies == [403] * 20 + [429] * 5


def test_one_ipv6_network_counts_as_one_address(client):
    assert [attempt(client, "no", ip=f"2001:db8:1:2::{n}") for n in range(6)][-1] == 429


def test_parallel_guesses_do_not_slip_through(client):
    app = client.application
    with ThreadPoolExecutor(12) as pool:
        replies = list(pool.map(lambda _: attempt(app.test_client(), "no"), range(24)))
    assert replies.count(403) == 5 and replies.count(429) == 19


def test_right_code_is_never_counted(client):
    assert [attempt(client, code(client)) for _ in range(8)] == [200] * 8


def test_enrolled_phone_opens_during_a_guessing_attack(client):
    device = str(uuid.uuid4())
    db.enroll_admin_device(device, "Owner", "super_admin")
    for n in range(25):
        attempt(client, "no", ip=f"203.0.113.{n}")
    assert client.post("/api/bypass", json={"fingerprint": device}).status_code == 200


def test_limit_ends_after_the_window(client, monkeypatch):
    for n in range(25):
        attempt(client, "no", ip=f"203.0.113.{n}")
    later = db.now_local() + timedelta(minutes=61)
    monkeypatch.setattr(db, "now_local", lambda: later)
    assert attempt(client, "no") == 403


def test_pin_and_code_tries_are_counted_apart(client):
    assert [peek(client, "no") for _ in range(6)] == [403] * 5 + [429]
    assert peek(client, "test-pin") == 429
    assert peek(client, "test-pin", ip="203.0.113.9") == 200
    assert attempt(client, "no") == 403
