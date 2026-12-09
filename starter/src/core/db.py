"""SQLite database initialization and parameterized query helpers."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Any


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    tier TEXT NOT NULL,
    created_at TEXT NOT NULL,
    is_dirty TEXT NOT NULL,
    dirty_note TEXT
);

CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT NOT NULL,
    price_cents INTEGER NOT NULL,
    is_customized TEXT NOT NULL,
    is_perishable TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    tracking_number TEXT,
    total_amount_cents INTEGER NOT NULL,
    order_status TEXT NOT NULL,
    signed_at TEXT,
    created_at TEXT NOT NULL,
    is_used TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS logistics (
    tracking_number TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    carrier TEXT NOT NULL,
    logistics_status TEXT NOT NULL,
    current_node TEXT NOT NULL,
    estimated_delivery TEXT,
    updated_at TEXT NOT NULL,
    simulate_timeout TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS after_sales (
    after_sales_id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    tracking_number TEXT,
    refund_amount_cents INTEGER NOT NULL,
    current_status TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS service_tickets (
    ticket_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    order_id TEXT,
    reason_code TEXT NOT NULL,
    skill_group TEXT NOT NULL,
    summary TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS approval_requests (
    approval_id TEXT PRIMARY KEY,
    gate_id TEXT NOT NULL,
    after_sales_id TEXT NOT NULL,
    order_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    refund_amount_cents INTEGER NOT NULL,
    approver_role_code TEXT NOT NULL,
    status TEXT NOT NULL,
    approved_by_employee_id TEXT,
    decision_note TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trace_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    event_type TEXT NOT NULL,
    tool_name TEXT,
    customer_id TEXT,
    target_id TEXT,
    outcome TEXT NOT NULL,
    details_json TEXT NOT NULL,
    log_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


class DatabaseManager:
    """Manages SQLite lifecycle and CSV seeding."""

    def __init__(self, db_path: Path | str, csv_dir: Path) -> None:
        self.db_path = str(db_path)
        self.csv_dir = csv_dir
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.init_schema_and_seed()

    def init_schema_and_seed(self, force_reseed: bool = False) -> None:
        cur = self._conn.cursor()
        cur.executescript(SCHEMA_SQL)
        count = cur.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if count == 0 or force_reseed:
            self._reseed_from_csv(cur)
        self._conn.commit()

    def reset(self) -> None:
        cur = self._conn.cursor()
        for tbl in [
            "customers",
            "products",
            "orders",
            "logistics",
            "after_sales",
            "service_tickets",
            "approval_requests",
            "audit_logs",
        ]:
            cur.execute(f"DELETE FROM {tbl}")
        self._reseed_from_csv(cur)
        self._conn.commit()

    def _reseed_from_csv(self, cur: sqlite3.Cursor) -> None:
        table_files = [
            ("customers", "customers.csv"),
            ("products", "products.csv"),
            ("orders", "orders.csv"),
            ("logistics", "logistics.csv"),
            ("after_sales", "after_sales.csv"),
        ]
        for table, fname in table_files:
            cur.execute(f"DELETE FROM {table}")
            with (self.csv_dir / fname).open("r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            if not rows:
                continue
            cols = list(rows[0].keys())
            placeholders = ",".join("?" for _ in cols)
            sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({placeholders})"
            cur.executemany(sql, [[r[c] for c in cols] for r in rows])

    def query_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        row = self._conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def query_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        rows = self._conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
        self._conn.execute(sql, params)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()
