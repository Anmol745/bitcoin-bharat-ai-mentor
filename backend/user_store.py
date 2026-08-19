"""
user_store.py — Thread-safe JSON user storage
Stores to backend/users.json
"""

import json
import os
import uuid
import threading
from datetime import datetime, timezone

_USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")
_lock = threading.Lock()


def _read() -> list[dict]:
    if not os.path.exists(_USERS_FILE):
        return []
    with open(_USERS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except (json.JSONDecodeError, ValueError):
            return []


def _write(users: list[dict]) -> None:
    with open(_USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)


def _safe(user: dict) -> dict:
    """Strips password_hash before returning to frontend."""
    return {k: v for k, v in user.items() if k != "password_hash"}


# ── Public API ────────────────────────────────────────────────────────────

def get_all_users() -> list[dict]:
    with _lock:
        return [_safe(u) for u in _read()]


def get_user_by_email(email: str) -> dict | None:
    """Returns FULL record including password_hash — for auth only."""
    with _lock:
        return next(
            (u for u in _read() if u["email"].lower() == email.strip().lower()),
            None,
        )


def get_user_by_id(user_id: str) -> dict | None:
    with _lock:
        user = next((u for u in _read() if u["user_id"] == user_id), None)
        return _safe(user) if user else None


def create_user(
    full_name: str, email: str, password_hash: str, role: str = "student"
) -> dict | None:
    """Returns safe user dict or None if email already exists."""
    with _lock:
        users = _read()
        if any(u["email"].lower() == email.strip().lower() for u in users):
            return None

        user = {
            "user_id":       f"u-{uuid.uuid4().hex[:10]}",
            "full_name":     full_name.strip(),
            "email":         email.strip().lower(),
            "password_hash": password_hash,
            "role":          role,
            "created_at":    datetime.now(timezone.utc).isoformat(),
        }
        users.append(user)
        _write(users)
        return _safe(user)


def update_user_role(user_id: str, new_role: str) -> dict | None:
    if new_role not in {"admin", "student", "guest"}:
        return None
    with _lock:
        users = _read()
        for u in users:
            if u["user_id"] == user_id:
                u["role"] = new_role
                _write(users)
                return _safe(u)
        return None


def delete_user(user_id: str) -> bool:
    with _lock:
        users = _read()
        filtered = [u for u in users if u["user_id"] != user_id]
        if len(filtered) == len(users):
            return False
        _write(filtered)
        return True


def get_user_stats() -> dict:
    with _lock:
        users = _read()
        return {
            "total":   len(users),
            "admin":   sum(1 for u in users if u["role"] == "admin"),
            "student": sum(1 for u in users if u["role"] == "student"),
            "guest":   sum(1 for u in users if u["role"] == "guest"),
        }


def ensure_default_admin() -> None:
    """Creates default admin on first startup. Prints credentials to console."""
    from auth import hash_password  # lazy — avoids circular import at module level

    with _lock:
        if _read():
            return  # users already exist

    hashed = hash_password("admin123")  # bcrypt outside lock (slow)

    with _lock:
        if _read():
            return  # another thread beat us

        _write([{
            "user_id":       "u-admin-000",
            "full_name":     "Bitcoin Bharat Admin",
            "email":         "admin@bitcoinbharat.com",
            "password_hash": hashed,
            "role":          "admin",
            "created_at":    datetime.now(timezone.utc).isoformat(),
        }])

    print("\n" + "=" * 52)
    print("  Default admin created on first startup:")
    print("  Email:    admin@bitcoinbharat.com")
    print("  Password: admin123")
    print("  Change this password in production!")
    print("=" * 52 + "\n")