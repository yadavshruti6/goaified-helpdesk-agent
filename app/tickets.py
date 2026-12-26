"""Ticket store on SQLite with a Postgres-compatible schema.

The DDL below uses only standard types (INTEGER/TEXT/TIMESTAMP-style
ISO strings) so the same schema ports to Postgres unchanged except
AUTOINCREMENT -> GENERATED ALWAYS AS IDENTITY. See schema.sql.
Descriptions are PII-redacted before storage.
"""
import sqlite3
import threading
from datetime import datetime, timezone

from .guardrails import redact_pii

VALID_STATUSES = {"open", "in_progress", "resolved", "escalated", "closed"}
VALID_CATEGORIES = {"HR", "IT", "Payroll", "Hardware", "Account", "Access", "Other"}
VALID_PRIORITIES = {"low", "medium", "high", "urgent"}

DDL = """
CREATE TABLE IF NOT EXISTS tickets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category    TEXT NOT NULL DEFAULT 'Other',
    priority    TEXT NOT NULL DEFAULT 'medium',
    status      TEXT NOT NULL DEFAULT 'open',
    requester   TEXT NOT NULL DEFAULT 'anonymous',
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
"""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TicketStore:
    def __init__(self, db_path=":memory:"):
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(DDL)
            self._conn.commit()

    def create(self, title, description="", category="Other",
               priority="medium", requester="anonymous"):
        if not (title or "").strip():
            raise ValueError("title is required")
        category = category if category in VALID_CATEGORIES else "Other"
        priority = priority if priority in VALID_PRIORITIES else "medium"
        clean_title, _ = redact_pii(title.strip())
        clean_desc, _ = redact_pii(description or "")
        clean_requester, _ = redact_pii(requester or "anonymous")
        now = _now()
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO tickets (title, description, category, priority,"
                " status, requester, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, 'open', ?, ?, ?)",
                (clean_title, clean_desc, category, priority, clean_requester, now, now),
            )
            self._conn.commit()
            ticket_id = cur.lastrowid
        return self.get(ticket_id)

    def get(self, ticket_id):
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(row) if row else None

    def list(self, status=None, requester=None, limit=50):
        query, params = "SELECT * FROM tickets WHERE 1=1", []
        if status:
            query += " AND status = ?"; params.append(status)
        if requester:
            query += " AND requester = ?"; params.append(requester)
        query += " ORDER BY id DESC LIMIT ?"; params.append(int(limit))
        with self._lock:
            rows = self._conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def update_status(self, ticket_id, status):
        if status not in VALID_STATUSES:
            raise ValueError(f"invalid status: {status}")
        with self._lock:
            cur = self._conn.execute(
                "UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?",
                (status, _now(), ticket_id))
            self._conn.commit()
            if cur.rowcount == 0:
                return None
        return self.get(ticket_id)
