import ipaddress
import re
import threading
from datetime import datetime

from flask import Blueprint, request, jsonify, render_template, current_app

from .auth import get_daily_code, get_upcoming_codes, check_rate_limit
from .action import trigger_action
from . import db

bp = Blueprint("gatekeeper", __name__)

# Only a random device ID is accepted: any other text could be known to strangers.
_DEVICE_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
SIGNATURE_MAX_LENGTH = 64

# Action lock — only one action call can be in-flight at a time
_action_lock = threading.Lock()


def _device_id(data: dict) -> str:
    """The caller's device ID, or an empty string when it is not a random UUID."""
    value = str(data.get("fingerprint") or "").strip().lower()
    return value if _DEVICE_ID.fullmatch(value) else ""


def _signature(data: dict) -> str | None:
    return str(data.get("signature") or "").strip()[:SIGNATURE_MAX_LENGTH] or None


def _client_network() -> str:
    """Caller address as set by nginx. One IPv6 /64 is one caller."""
    raw = request.headers.get("X-Real-IP") or request.remote_addr or ""
    try:
        address = ipaddress.ip_address(raw)
    except ValueError:
        return "unknown"
    if address.version == 6:
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


def _secret_accepted(kind: str, given: str, expected: str) -> bool | None:
    """Compare a code or PIN. None means too many wrong tries, so not compared."""
    attempt = db.claim_attempt(kind, _client_network())
    if attempt is None:
        return None
    if given != expected:
        return False
    db.release_attempt(attempt)
    return True


def _too_many_tries():
    return jsonify({"ok": False, "error": "Too many attempts. Try again later."}), 429


@bp.before_app_request
def refuse_unencrypted_address():
    """The proxy adds X-Forwarded-For only on the https address."""
    if "X-Real-IP" in request.headers and "X-Forwarded-For" not in request.headers:
        return "This address is closed. Use the https address.", 403


# ---------- Pages ----------

@bp.route("/")
def index():
    cfg = current_app.config["GK"]
    return render_template("gate.html", code_length=cfg["code_length"])


@bp.route("/admin")
def admin_page():
    return render_template("admin.html")


@bp.route("/enroll/<token>")
def enroll_page(token):
    return render_template("enroll.html", token=token)


# ---------- API: Trigger ----------

def _code_refused():
    """One reply for a wrong code and a used-up code: visitors must not learn
    how long or how often a code works. The real reason is in the access log."""
    return jsonify({"ok": False, "error": "Code not accepted"}), 403


@bp.route("/api/trigger", methods=["POST"])
def api_trigger():
    cfg = current_app.config["GK"]
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip()
    fingerprint = _device_id(data)
    signature = _signature(data)

    if not fingerprint:
        return jsonify({"ok": False, "error": "Device identification required"}), 400

    expected = get_daily_code(cfg["code_secret"], cfg["code_length"])
    accepted = _secret_accepted("code", code, expected)
    if accepted is None:
        return _too_many_tries()
    if not accepted:
        db.log_access(fingerprint, code_valid=False, blocked_reason="invalid_code", signature=signature)
        return _code_refused()

    cooldown = cfg.get("cooldown_seconds", 15)
    stats = db.get_device_stats(fingerprint, cfg["daily_reset_hour"])

    # Cooldown between triggers
    if stats["last_success_at"]:
        last_dt = stats["last_success_at"]
        if isinstance(last_dt, str):
            last_dt = datetime.fromisoformat(last_dt)
        elapsed = (db.now_local() - last_dt).total_seconds()
        wait = cooldown - int(elapsed)
        if wait > 0:
            db.log_access(fingerprint, code_valid=True, blocked_reason="cooldown", signature=signature)
            return jsonify({
                "ok": False,
                "error": f"Please wait {wait} seconds",
                "cooldown_seconds": wait,
            }), 429

    allowed, reason = check_rate_limit(
        stats, cfg["max_opens_per_device"], cfg["access_window_minutes"]
    )

    if not allowed:
        db.log_access(fingerprint, code_valid=True, blocked_reason=reason, signature=signature)
        return _code_refused()

    # Action lock — drop concurrent requests
    if not _action_lock.acquire(blocking=False):
        return jsonify({"ok": False, "error": "System busy. Try again shortly."}), 503

    try:
        result = trigger_action(
            cfg["action_url"], cfg["action_method"], cfg["action_timeout_seconds"]
        )
    finally:
        _action_lock.release()

    db.log_access(
        fingerprint, code_valid=True, action_triggered=result["success"], signature=signature,
    )

    return jsonify({
        "ok": result["success"],
        "error": result["error"],
        "cooldown_seconds": cooldown,
        "open_delay_ms": db.get_open_delay_ms(),
    })


# ---------- API: Bypass (trusted registered devices) ----------

@bp.route("/api/bypass", methods=["POST"])
def api_bypass():
    cfg = current_app.config["GK"]
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    signature = _signature(data)

    if not fingerprint:
        return jsonify({"ok": False, "error": "Device identification required"}), 400

    if not db.is_admin_device(fingerprint):
        return jsonify({"ok": False, "error": "Device not registered"}), 403

    # Record current signature for audit (soft check, never blocks).
    db.update_device_signature(fingerprint, signature)

    trusted_max = cfg.get("trusted_max_opens", 50)
    cooldown = cfg.get("trusted_cooldown_seconds", 30)

    stats = db.get_device_stats(fingerprint, cfg["daily_reset_hour"])
    count = stats["successful_count"]
    last_success = stats["last_success_at"]

    # Daily limit for trusted devices
    if count >= trusted_max:
        remaining = 0
        db.log_access(fingerprint, code_valid=True, blocked_reason="limit_exceeded", signature=signature)
        return jsonify({
            "ok": False,
            "error": "Daily limit reached",
            "remaining_attempts": remaining,
        }), 429

    # Cooldown between requests
    if last_success:
        if isinstance(last_success, str):
            last_success_dt = datetime.fromisoformat(last_success)
        else:
            last_success_dt = last_success
        from .db import now_local
        elapsed = (now_local() - last_success_dt).total_seconds()
        wait = cooldown - int(elapsed)
        if wait > 0:
            db.log_access(fingerprint, code_valid=True, blocked_reason="cooldown", signature=signature)
            return jsonify({
                "ok": False,
                "error": f"Please wait {wait} seconds",
                "cooldown_seconds": wait,
                "remaining_attempts": trusted_max - count,
            }), 429

    # Action lock — drop concurrent requests (DDoS protection)
    if not _action_lock.acquire(blocking=False):
        return jsonify({
            "ok": False,
            "error": "System busy. Try again shortly.",
        }), 503

    try:
        result = trigger_action(
            cfg["action_url"], cfg["action_method"], cfg["action_timeout_seconds"]
        )
    finally:
        _action_lock.release()

    db.log_access(
        fingerprint, code_valid=True, action_triggered=result["success"], signature=signature,
    )

    return jsonify({
        "ok": result["success"],
        "error": result["error"],
        "remaining_attempts": trusted_max - count - (1 if result["success"] else 0),
        "cooldown_seconds": cooldown,
        "open_delay_ms": db.get_open_delay_ms(),
    })


# ---------- API: Admin ----------

@bp.route("/api/admin/check", methods=["POST"])
def api_admin_check():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    if not fingerprint:
        return jsonify({"ok": False, "enrolled": False}), 400
    role = db.get_device_role(fingerprint)
    return jsonify({"ok": True, "enrolled": role is not None, "role": role})


@bp.route("/api/admin/enroll", methods=["POST"])
def api_admin_enroll():
    cfg = current_app.config["GK"]
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    signature = _signature(data)
    pin = (data.get("pin") or "").strip()
    name = (data.get("name") or "").strip() or "Admin Device"

    if not fingerprint:
        return jsonify({"ok": False, "error": "Device identification required"}), 400

    accepted = _secret_accepted("pin", pin, cfg["master_pin"])
    if accepted is None:
        return _too_many_tries()
    if not accepted:
        return jsonify({"ok": False, "error": "Invalid PIN"}), 403

    db.enroll_admin_device(fingerprint, name, role="super_admin", signature=signature)
    return jsonify({"ok": True})


@bp.route("/api/admin/peek", methods=["POST"])
def api_admin_peek():
    """View codes with master PIN only — no enrollment required."""
    cfg = current_app.config["GK"]
    data = request.get_json(silent=True) or {}
    pin = (data.get("pin") or "").strip()

    accepted = _secret_accepted("pin", pin, cfg["master_pin"])
    if accepted is None:
        return _too_many_tries()
    if not accepted:
        return jsonify({"ok": False, "error": "Invalid PIN"}), 403

    code = get_daily_code(cfg["code_secret"], cfg["code_length"])
    upcoming = get_upcoming_codes(cfg["code_secret"], cfg["code_length"], days=7)
    return jsonify({"ok": True, "code": code, "upcoming": upcoming})


@bp.route("/api/admin/devices", methods=["POST"])
def api_admin_devices():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    if not db.is_admin_device(fingerprint):
        return jsonify({"ok": False, "error": "Not authorized"}), 403
    role = db.get_device_role(fingerprint)
    return jsonify({"ok": True, "devices": db.list_admin_devices(fingerprint), "caller_role": role})


@bp.route("/api/admin/devices/remove", methods=["POST"])
def api_admin_remove_device():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)

    if db.get_device_role(fingerprint) != "super_admin":
        return jsonify({"ok": False, "error": "Only super admins can remove devices"}), 403

    devices = db.list_admin_devices(fingerprint)
    device = next((d for d in devices if d["id"] == data.get("target")), None)
    if device is None:
        return jsonify({"ok": False, "error": "Device not found"}), 404
    if device["is_me"]:
        return jsonify({"ok": False, "error": "Cannot remove yourself"}), 400

    db.remove_admin_device(device["id"])
    return jsonify({"ok": True})


@bp.route("/api/admin/code", methods=["POST"])
def api_admin_code():
    cfg = current_app.config["GK"]
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    if not db.is_admin_device(fingerprint):
        return jsonify({"ok": False, "error": "Not authorized"}), 403
    code = get_daily_code(cfg["code_secret"], cfg["code_length"])
    upcoming = get_upcoming_codes(cfg["code_secret"], cfg["code_length"], days=7)
    return jsonify({"ok": True, "code": code, "upcoming": upcoming})


@bp.route("/api/admin/logs", methods=["POST"])
def api_admin_logs():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    if not db.is_admin_device(fingerprint):
        return jsonify({"ok": False, "error": "Not authorized"}), 403
    return jsonify({"ok": True, "logs": db.get_recent_logs()})


@bp.route("/api/admin/config", methods=["POST"])
def api_admin_config():
    cfg = current_app.config["GK"]
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    if not db.is_admin_device(fingerprint):
        return jsonify({"ok": False, "error": "Not authorized"}), 403
    return jsonify({
        "ok": True,
        "config": {
            "max_opens_per_device": cfg["max_opens_per_device"],
            "access_window_minutes": cfg["access_window_minutes"],
            "daily_reset_hour": cfg["daily_reset_hour"],
            "code_length": cfg["code_length"],
            "action_label": cfg["action_label"],
            "action_method": cfg["action_method"],
            "open_delay_ms": db.get_open_delay_ms(),
        },
    })


@bp.route("/api/admin/settings", methods=["POST"])
def api_admin_settings():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    if db.get_device_role(fingerprint) != "super_admin":
        return jsonify({"ok": False, "error": "Only super admins can change settings"}), 403

    delay = data.get("open_delay_ms")
    if type(delay) is not int or not 0 <= delay <= db.MAX_OPEN_DELAY_MS:
        return jsonify({"ok": False, "error": f"Enter 0 to {db.MAX_OPEN_DELAY_MS}"}), 400

    db.set_open_delay_ms(delay)
    return jsonify({"ok": True})


# ---------- API: Invite Tokens ----------

@bp.route("/api/admin/invites", methods=["POST"])
def api_admin_invites():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    if db.get_device_role(fingerprint) != "super_admin":
        return jsonify({"ok": False, "error": "Only super admins can manage invites"}), 403
    return jsonify({"ok": True, "invites": db.list_invite_tokens()})


@bp.route("/api/admin/invites/create", methods=["POST"])
def api_admin_create_invite():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    label = (data.get("label") or "").strip() or "Invite"
    max_uses = min(max(int(data.get("max_uses", 1)), 1), 50)
    expires_hours = min(max(int(data.get("expires_hours", 72)), 1), 720)

    if db.get_device_role(fingerprint) != "super_admin":
        return jsonify({"ok": False, "error": "Only super admins can create invites"}), 403

    token = db.create_invite_token(label, fingerprint, max_uses, expires_hours)
    return jsonify({"ok": True, "token": token})


@bp.route("/api/admin/invites/revoke", methods=["POST"])
def api_admin_revoke_invite():
    data = request.get_json(silent=True) or {}
    fingerprint = _device_id(data)
    token = (data.get("token") or "").strip()

    if db.get_device_role(fingerprint) != "super_admin":
        return jsonify({"ok": False, "error": "Only super admins can revoke invites"}), 403

    db.revoke_invite_token(token)
    return jsonify({"ok": True})


# ---------- API: Self-Enroll via Invite ----------

@bp.route("/api/enroll/check", methods=["POST"])
def api_enroll_check():
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    fingerprint = _device_id(data)

    if db.is_admin_device(fingerprint):
        return jsonify({"ok": False, "error": "Device already enrolled"})

    invite = db.validate_invite_token(token)
    if not invite:
        return jsonify({"ok": False, "error": "Invalid or expired invite link"})

    return jsonify({"ok": True, "label": invite["label"]})


@bp.route("/api/enroll/submit", methods=["POST"])
def api_enroll_submit():
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    fingerprint = _device_id(data)
    signature = _signature(data)
    name = (data.get("name") or "").strip() or "Invited Device"

    if not fingerprint:
        return jsonify({"ok": False, "error": "Device identification required"}), 400

    if db.is_admin_device(fingerprint):
        return jsonify({"ok": False, "error": "Device already enrolled"}), 400

    # Atomic claim — prevents TOCTOU race with concurrent requests
    if not db.claim_invite_token(token):
        return jsonify({"ok": False, "error": "Invalid or expired invite link"}), 403

    db.enroll_admin_device(fingerprint, name, role="admin", signature=signature)
    return jsonify({"ok": True})


# ---------- Health ----------

@bp.route("/health")
def health():
    return jsonify({"status": "ok"})
