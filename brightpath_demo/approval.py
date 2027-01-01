"""Versioned, exact-text approval records with no outbound delivery."""
import hashlib
import sqlite3


def setup(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                item_id TEXT PRIMARY KEY, version INTEGER NOT NULL,
                draft TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('pending', 'approved', 'dismissed'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit (
                action_id TEXT PRIMARY KEY, item_id TEXT NOT NULL, version INTEGER NOT NULL,
                approved_text TEXT NOT NULL, text_hash TEXT NOT NULL
            )
        """)


def submit(conn: sqlite3.Connection, item_id: str, version: int, draft: str) -> bool:
    """Insert new item or advance a pending item; ignore stale/closed updates."""
    if not item_id or version < 1 or not draft.strip():
        raise ValueError("Invalid submission")
    with conn:
        cursor = conn.execute("""
            INSERT INTO reviews VALUES (?, ?, ?, 'pending')
            ON CONFLICT(item_id) DO UPDATE SET version=excluded.version, draft=excluded.draft
            WHERE reviews.state='pending' AND excluded.version > reviews.version
        """, (item_id, version, draft))
        return cursor.rowcount == 1


def approve(conn: sqlite3.Connection, item_id: str, version: int, action_id: str, text: str) -> str:
    """Record one exact-text approval; reject stale, conflicting or closed actions."""
    if not item_id or not action_id or not text.strip() or version < 1:
        raise ValueError("Invalid approval")
    digest = hashlib.sha256(text.encode()).hexdigest()
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        old = conn.execute(
            "SELECT item_id, version, text_hash FROM audit WHERE action_id = ?", (action_id,)
        ).fetchone()
        if old:
            return "replayed" if old == (item_id, version, digest) else "action_conflict"
        cursor = conn.execute("""
            UPDATE reviews SET state='approved' WHERE item_id=? AND version=? AND state='pending'
        """, (item_id, version))
        if cursor.rowcount != 1:
            return "stale_or_closed"
        conn.execute("INSERT INTO audit VALUES (?, ?, ?, ?, ?)", (action_id, item_id, version, text, digest))
        return "approved"


def dismiss(conn: sqlite3.Connection, item_id: str, version: int) -> bool:
    with conn:
        return conn.execute("""
            UPDATE reviews SET state='dismissed' WHERE item_id=? AND version=? AND state='pending'
        """, (item_id, version)).rowcount == 1
