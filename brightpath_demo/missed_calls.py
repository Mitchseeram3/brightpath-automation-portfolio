"""A SQLite-backed message reservation demo; no telephony or SMS."""
from dataclasses import dataclass
import sqlite3


@dataclass(frozen=True)
class Call:
    session_id: str
    caller_key: str  # fictional ID, not a number
    ended_at: int   # seconds on a synthetic clock
    missed: bool
    connected_or_called_back: bool
    consent: bool
    identity_unambiguous: bool


def eligible(call: Call, now: int) -> bool:
    age = now - call.ended_at
    return bool(
        call.session_id and call.caller_key and call.missed
        and not call.connected_or_called_back and call.consent
        and call.identity_unambiguous and 120 <= age <= 900
    )


def setup(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                session_id TEXT PRIMARY KEY,
                caller_key TEXT NOT NULL,
                reserved_at INTEGER NOT NULL
            )
        """)


def reserve(conn: sqlite3.Connection, call: Call, now: int) -> bool:
    """Atomically claim once per session and enforce a caller cooldown."""
    if not eligible(call, now):
        return False
    with conn:
        # Serialize competing writers before checking the cooldown.
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM reservations WHERE session_id = ?", (call.session_id,)).fetchone():
            return False
        if conn.execute(
            "SELECT 1 FROM reservations WHERE caller_key = ? AND reserved_at > ?",
            (call.caller_key, now - 86400),
        ).fetchone():
            return False
        conn.execute("INSERT INTO reservations VALUES (?, ?, ?)", (call.session_id, call.caller_key, now))
        return True
