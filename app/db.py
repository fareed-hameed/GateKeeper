import sqlite3
import os
import secrets
from datetime import datetime, timedelta, timezone


DB_PATH = os.environ.get("GATEKEEPER_DB", "gatekeeper.db")

# Wrong code or PIN tries allowed before further tries are refused unread.
NETWORK_TRIES, NETWORK_MINUTES = 5, 15
TOTAL_TRIES, TOTAL_MINUTES = 20, 60

# Configurable timezone offset — set via set_tz_offset() at app startup
_TZ_OFFSET_HOURS = 3  # default GMT+3


def set_tz_offset(hours: int) -> None:
    global _TZ_OFFSET_HOURS
    _TZ_OFFSET_HOURS = hours


def now_local() -> datetime:
    """Current time in the configured timezone."""
    tz = timezone(timedelta(hours=_TZ_OFFSET_HOURS))
    return datetime.now(tz).replace(tzinfo=None)


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS admin_devices (
            id INTEGER PRIMARY KEY,
            fingerprint TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin',
            signature TEXT,
            last_signature TEXT,
            enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS access_log (
            id INTEGER PRIMARY KEY,
            fingerprint TEXT NOT NULL,
            attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            code_valid BOOLEAN NOT NULL,
            action_triggered BOOLEAN DEFAULT 0,
            blocked_reason TEXT,
            signature TEXT
        );

        CREATE TABLE IF NOT EXISTS invite_tokens (
            id INTEGER PRIMARY KEY,
            token TEXT UNIQUE NOT NULL,
            label TEXT NOT NULL,
            created_by TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            max_uses INTEGER DEFAULT 1,
            used_count INTEGER DEFAULT 0,
            active BOOLEAN DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS wrong_tries (
            id INTEGER PRIMARY KEY,
            kind TEXT NOT NULL,
            network TEXT NOT NULL,
            attempted_at TIMESTAMP NOT NULL
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_access_log_fp_date
            ON access_log(fingerprint, attempted_at);
    """)
    # Migrate: add role column if missing (existing installs)
    try:
        conn.execute("SELECT role FROM admin_devices LIMIT 1")
    except sqlite3.OperationalError:
        conn.execute("ALTER TABLE admin_devices ADD COLUMN role TEXT NOT NULL DEFAULT 'admin'")
        conn.commit()
    # Migrate: add signature columns (existing installs).
    # Idempotent — a second worker racing on the same DB may see the column
    # already added by the first, so we also swallow "duplicate column".
    for table, column in (
        ("admin_devices", "signature"),
        ("admin_devices", "last_signature"),
        ("access_log", "signature"),
    ):
        try:
            conn.execute(f"SELECT {column} FROM {table} LIMIT 1")
        except sqlite3.OperationalError:
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")
                conn.commit()
            except sqlite3.OperationalError as exc:
                if "duplicate column" not in str(exc).lower():
                    raise
    conn.close()


# --- Admin Devices ---

def is_admin_device(fingerprint: str) -> bool:
    conn = get_db()
    row = conn.execute(
        "SELECT 1 FROM admin_devices WHERE fingerprint = ?", (fingerprint,)
    ).fetchone()
    conn.close()
    return row is not None


def get_device_role(fingerprint: str) -> str | None:
    conn = get_db()
    row = conn.execute(
        "SELECT role FROM admin_devices WHERE fingerprint = ?", (fingerprint,)
    ).fetchone()
    conn.close()
    return row["role"] if row else None


def enroll_admin_device(
    fingerprint: str,
    name: str,
    role: str = "super_admin",
    signature: str | None = None,
) -> None:
    conn = get_db()
    conn.execute(
        """INSERT INTO admin_devices (fingerprint, name, role, signature, last_signature)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(fingerprint) DO UPDATE SET
               name=excluded.name,
               role=excluded.role,
               last_signature=excluded.last_signature""",
        (fingerprint, name, role, signature, signature),
    )
    conn.commit()
    conn.close()


def update_device_signature(fingerprint: str, signature: str | None) -> None:
    """Record the most recent thumbmark signature seen for this device (audit only)."""
    if not signature:
        return
    conn = get_db()
    conn.execute(
        "UPDATE admin_devices SET last_signature = ? WHERE fingerprint = ?",
        (signature, fingerprint),
    )
    conn.commit()
    conn.close()


def remove_admin_device(device_id: int) -> None:
    conn = get_db()
    conn.execute("DELETE FROM admin_devices WHERE id = ?", (device_id,))
    conn.commit()
    conn.close()


def list_admin_devices(caller: str) -> list[dict]:
    """All enrolled devices. The full ID is a credential, so it never leaves here."""
    conn = get_db()
    rows = conn.execute(
        """SELECT id, substr(fingerprint, 1, 8) AS short_id, fingerprint = ? AS is_me,
                  name, role, enrolled_at
           FROM admin_devices ORDER BY enrolled_at""",
        (caller,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def admin_device_count() -> int:
    conn = get_db()
    row = conn.execute("SELECT COUNT(*) FROM admin_devices").fetchone()
    conn.close()
    return row[0]


# --- Invite Tokens ---

OLDER_INVITE_DAYS = 30  # ended links past this age move to the "older" list

def create_invite_token(
    label: str, created_by: str, max_uses: int = 1, expires_hours: int = 72
) -> str:
    token = secrets.token_urlsafe(16)
    expires_at = (now_local() + timedelta(hours=expires_hours)).isoformat()
    conn = get_db()
    conn.execute(
        """INSERT INTO invite_tokens (token, label, created_by, expires_at, max_uses)
           VALUES (?, ?, ?, ?, ?)""",
        (token, label, created_by, expires_at, max_uses),
    )
    conn.commit()
    conn.close()
    return token


def claim_invite_token(token: str) -> bool:
    """Atomically validate and claim an invite token. Returns True if claimed."""
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM invite_tokens WHERE token = ? AND active = 1", (token,)
        ).fetchone()
        if not row:
            conn.rollback()
            return False
        row = dict(row)
        now = now_local()
        if row["expires_at"] and now > datetime.fromisoformat(row["expires_at"]):
            conn.rollback()
            return False
        if row["used_count"] >= row["max_uses"]:
            conn.rollback()
            return False
        conn.execute(
            "UPDATE invite_tokens SET used_count = used_count + 1 WHERE token = ?",
            (token,),
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        return False
    finally:
        conn.close()


def validate_invite_token(token: str) -> dict | None:
    """Read-only check — use claim_invite_token for actual redemption."""
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM invite_tokens WHERE token = ? AND active = 1", (token,)
    ).fetchone()
    if not row:
        conn.close()
        return None
    row = dict(row)
    now = now_local()
    if row["expires_at"] and now > datetime.fromisoformat(row["expires_at"]):
        conn.close()
        return None
    if row["used_count"] >= row["max_uses"]:
        conn.close()
        return None
    conn.close()
    return row


def _invite_state(invite: dict, now: datetime) -> dict:
    """Status of a link, and the list it belongs to: active, ended or older."""
    expires_at = datetime.fromisoformat(invite["expires_at"]) if invite["expires_at"] else None
    if invite["used_count"] >= invite["max_uses"]:
        status = "used"
    elif not invite["active"]:
        status = "revoked"
    elif expires_at and now > expires_at:
        status = "expired"
    else:
        return {"status": "active", "group": "active"}
    is_older = expires_at and expires_at < now - timedelta(days=OLDER_INVITE_DAYS)
    return {"status": status, "group": "older" if is_older else "ended"}


def list_invite_tokens() -> list[dict]:
    conn = get_db()
    rows = conn.execute(
        "SELECT token, label, created_at, expires_at, max_uses, used_count, active "
        "FROM invite_tokens ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    now = now_local()
    return [{**dict(r), **_invite_state(dict(r), now)} for r in rows]


def revoke_invite_token(token: str) -> None:
    conn = get_db()
    conn.execute("UPDATE invite_tokens SET active = 0 WHERE token = ?", (token,))
    conn.commit()
    conn.close()


# --- Settings the owner changes from the admin page ---

DEFAULT_OPEN_DELAY_MS = 2000
MAX_OPEN_DELAY_MS = 10000


def get_open_delay_ms() -> int:
    """Time between the gate's confirmation and the page saying it is open."""
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key = 'open_delay_ms'").fetchone()
    conn.close()
    return int(row["value"]) if row else DEFAULT_OPEN_DELAY_MS


def set_open_delay_ms(value: int) -> None:
    conn = get_db()
    conn.execute(
        """INSERT INTO settings (key, value) VALUES ('open_delay_ms', ?)
           ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
        (str(value),),
    )
    conn.commit()
    conn.close()


# --- Wrong Tries ---

def claim_attempt(kind: str, network: str) -> int | None:
    """Count one try before it is judged. Returns its id, or None when over a limit.

    Counting first, in one write transaction, stops parallel guesses in either
    worker from slipping past the limit.
    """
    now = now_local()
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "DELETE FROM wrong_tries WHERE attempted_at < ?",
            ((now - timedelta(minutes=TOTAL_MINUTES)).isoformat(),),
        )
        total = conn.execute(
            "SELECT COUNT(*) FROM wrong_tries WHERE kind = ?", (kind,)
        ).fetchone()[0]
        recent = conn.execute(
            "SELECT COUNT(*) FROM wrong_tries WHERE kind = ? AND network = ? AND attempted_at >= ?",
            (kind, network, (now - timedelta(minutes=NETWORK_MINUTES)).isoformat()),
        ).fetchone()[0]
        attempt = None
        if total < TOTAL_TRIES and recent < NETWORK_TRIES:
            attempt = conn.execute(
                "INSERT INTO wrong_tries (kind, network, attempted_at) VALUES (?, ?, ?)",
                (kind, network, now.isoformat()),
            ).lastrowid
        conn.commit()
        return attempt
    finally:
        conn.close()


def release_attempt(attempt: int) -> None:
    """The try was right, so it does not count."""
    conn = get_db()
    conn.execute("DELETE FROM wrong_tries WHERE id = ?", (attempt,))
    conn.commit()
    conn.close()


# --- Access Log & Rate Limiting ---

def log_access(
    fingerprint: str,
    code_valid: bool,
    action_triggered: bool = False,
    blocked_reason: str | None = None,
    signature: str | None = None,
) -> None:
    conn = get_db()
    conn.execute(
        """INSERT INTO access_log
           (fingerprint, attempted_at, code_valid, action_triggered, blocked_reason, signature)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            fingerprint,
            now_local().isoformat(),
            code_valid,
            action_triggered,
            blocked_reason,
            signature,
        ),
    )
    conn.commit()
    conn.close()


def get_device_stats(
    fingerprint: str, reset_hour: int = 0
) -> dict:
    """Return today's stats for a device since the last reset hour (local time)."""
    now = now_local()
    reset_today = now.replace(hour=reset_hour, minute=0, second=0, microsecond=0)
    if now < reset_today:
        reset_today -= timedelta(days=1)

    conn = get_db()

    row = conn.execute(
        """SELECT COUNT(*) FROM access_log
           WHERE fingerprint = ?
             AND action_triggered = 1
             AND attempted_at >= ?""",
        (fingerprint, reset_today.isoformat()),
    ).fetchone()
    successful_count = row[0]

    row = conn.execute(
        """SELECT MIN(attempted_at), MAX(attempted_at) FROM access_log
           WHERE fingerprint = ?
             AND action_triggered = 1
             AND attempted_at >= ?""",
        (fingerprint, reset_today.isoformat()),
    ).fetchone()
    first_success = row[0]
    last_success = row[1]

    conn.close()
    return {
        "successful_count": successful_count,
        "first_success_at": first_success,
        "last_success_at": last_success,
    }


def get_recent_logs(hours: int = 24, limit: int = 100) -> list[dict]:
    since = (now_local() - timedelta(hours=hours)).isoformat()
    conn = get_db()
    rows = conn.execute(
        """SELECT substr(fingerprint, 1, 8) AS short_id, attempted_at, code_valid,
                  action_triggered, blocked_reason
           FROM access_log
           WHERE attempted_at >= ?
           ORDER BY attempted_at DESC
           LIMIT ?""",
        (since, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def purge_old_logs(retention_days: int = 30) -> int:
    cutoff = (now_local() - timedelta(days=retention_days)).isoformat()
    conn = get_db()
    cursor = conn.execute(
        "DELETE FROM access_log WHERE attempted_at < ?", (cutoff,)
    )
    count = cursor.rowcount
    conn.commit()
    conn.close()
    return count
