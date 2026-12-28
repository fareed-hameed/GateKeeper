import pytest

ENCRYPTED = {"X-Real-IP": "203.0.113.1", "X-Forwarded-For": "203.0.113.1"}
UNENCRYPTED = {"X-Real-IP": "203.0.113.1"}


@pytest.mark.parametrize("path", ["/", "/admin", "/enroll/abc", "/health", "/static/style.css"])
def test_pages_open_only_on_the_encrypted_address(client, path):
    assert client.get(path, headers=ENCRYPTED).status_code == 200
    assert client.get(path, headers=UNENCRYPTED).status_code == 403


@pytest.mark.parametrize("path", ["/api/trigger", "/api/bypass", "/api/admin/peek", "/api/admin/enroll"])
def test_nothing_is_accepted_on_the_unencrypted_address(client, path):
    reply = client.post(path, json={}, headers=UNENCRYPTED)
    assert reply.status_code == 403
    assert reply.get_data(as_text=True) == "This address is closed. Use the https address."


def test_direct_local_use_still_works(client):
    assert client.get("/health").status_code == 200
