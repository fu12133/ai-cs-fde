"""Tamper-evident Audit Logger generating Trace IDs and SHA-256 log hashes."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from core.db import DatabaseManager


def new_trace_id() -> str:
    return f"tr-{uuid.uuid4().hex[:12]}"


class AuditLogger:
    """Writes structured, hashed audit events to SQLite."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def log_event(
        self,
        *,
        trace_id: str,
        session_id: str,
        actor_role: str,
        event_type: str,
        outcome: str,
        tool_name: str | None = None,
        customer_id: str | None = None,
        target_id: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> str:
        ts = datetime.now(timezone.utc).isoformat()
        payload = {
            "trace_id": trace_id,
            "session_id": session_id,
            "actor_role": actor_role,
            "event_type": event_type,
            "tool_name": tool_name,
            "customer_id": customer_id,
            "target_id": target_id,
            "outcome": outcome,
            "details": details or {},
            "created_at": ts,
        }
        canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        log_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
        self.db.execute(
            """
            INSERT INTO audit_logs (
                trace_id, session_id, actor_role, event_type, tool_name,
                customer_id, target_id, outcome, details_json, log_hash, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trace_id,
                session_id,
                actor_role,
                event_type,
                tool_name,
                customer_id,
                target_id,
                outcome,
                json.dumps(details or {}, ensure_ascii=False),
                log_hash,
                ts,
            ),
        )
        return log_hash

    def get_logs_by_trace(self, trace_id: str) -> list[dict[str, Any]]:
        return self.db.query_all(
            "SELECT * FROM audit_logs WHERE trace_id = ? ORDER BY id ASC",
            (trace_id,),
        )
