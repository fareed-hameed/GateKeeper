import pytest

from app import db, routes
from app.main import create_app

SECRET = "test-secret"
PIN = "test-pin"


@pytest.fixture
def app(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text(
        f"action_url: http://gate.invalid/open\ncode_secret: {SECRET}\nmaster_pin: {PIN}\n"
    )
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    # The real action opens a physical gate: never let a test reach it.
    monkeypatch.setattr(
        routes, "trigger_action", lambda *a, **k: {"success": True, "error": None}
    )
    return create_app(str(config))


@pytest.fixture
def client(app):
    return app.test_client()
