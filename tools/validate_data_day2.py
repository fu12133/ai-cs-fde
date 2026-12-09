#!/usr/bin/env python3
"""Day 2 渐进式数据完整性与非破坏治理体检脚本（不依赖 Day 5 评测集）。

用法：
  .venv/bin/python tools/validate_data_day2.py --project-dir .
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate_day2(root: Path) -> dict:
    data_dir = root / "data"
    errors: list[str] = []

    req_files = [
        data_dir / "database" / "customers.csv",
        data_dir / "database" / "products.csv",
        data_dir / "database" / "orders.csv",
        data_dir / "database" / "logistics.csv",
        data_dir / "database" / "after_sales.csv",
        data_dir / "business" / "customer_tickets.csv",
        data_dir / "business" / "scenario_catalog.csv",
        data_dir / "knowledge" / "return_policy_2025_legacy.md",
        data_dir / "knowledge" / "return_policy_2026_q1.md",
    ]
    missing = [str(p.relative_to(root)) for p in req_files if not p.is_file()]
    if missing:
        return {"ok": False, "errors": [f"缺失数据文件: {', '.join(missing)}"], "stats": {}}

    customers = _read_csv(data_dir / "database" / "customers.csv")
    products = _read_csv(data_dir / "database" / "products.csv")
    orders = _read_csv(data_dir / "database" / "orders.csv")
    logistics = _read_csv(data_dir / "database" / "logistics.csv")
    after_sales = _read_csv(data_dir / "database" / "after_sales.csv")
    tickets = _read_csv(data_dir / "business" / "customer_tickets.csv")
    scenario_catalog = _read_csv(data_dir / "business" / "scenario_catalog.csv")

    cust_ids = {r["customer_id"] for r in customers}
    prod_ids = {r["product_id"] for r in products}
    order_ids = {r["order_id"] for r in orders}

    for o in orders:
        if o["customer_id"] not in cust_ids:
            errors.append(f"Order {o['order_id']} 引用不存在的 customer {o['customer_id']}")
        if o["product_id"] not in prod_ids:
            errors.append(f"Order {o['order_id']} 引用不存在的 product {o['product_id']}")

    for lg in logistics:
        if lg["order_id"] not in order_ids:
            errors.append(f"Logistics {lg['tracking_number']} 引用不存在的 order {lg['order_id']}")

    for aso in after_sales:
        if aso["order_id"] not in order_ids:
            errors.append(f"AfterSales {aso['after_sales_id']} 引用不存在的 order {aso['order_id']}")
        if aso["customer_id"] not in cust_ids:
            errors.append(f"AfterSales {aso['after_sales_id']} 引用不存在的 customer {aso['customer_id']}")

    dirty_phones = [c for c in customers if c.get("is_dirty") == "true"]
    missing_cats = [p for p in products if not p.get("category_id")]
    timeout_waybills = [lg for lg in logistics if lg.get("simulate_timeout") == "true"]
    cancelled_orders = [o for o in orders if o.get("order_status") == "CANCELLED"]
    order_created_map = {o["order_id"]: o["created_at"] for o in orders}
    inverted_timestamps = [
        lg for lg in logistics if lg["updated_at"] < order_created_map.get(lg["order_id"], "")
    ]

    if len(customers) < 100:
        errors.append(f"customers 行数应 >= 100，当前 {len(customers)}")
    if len(orders) < 300:
        errors.append(f"orders 行数应 >= 300，当前 {len(orders)}")
    if len(logistics) < 250:
        errors.append(f"logistics 行数应 >= 250，当前 {len(logistics)}")
    if len(after_sales) < 50:
        errors.append(f"after_sales 行数应 >= 50，当前 {len(after_sales)}")
    if len(dirty_phones) < 2:
        errors.append("疑似手工篡改 customers.csv：未检测到预埋的重复号脏数据标记 (is_dirty=true)")
    if len(missing_cats) < 3:
        errors.append("疑似手工篡改 products.csv：未检测到预埋的缺失 category_id 记录")
    if not cancelled_orders:
        errors.append("orders.csv 缺少 CANCELLED 状态记录")
    if len(inverted_timestamps) < 2:
        errors.append("疑似手工篡改 logistics.csv：未检测到预埋的时间倒挂记录")
    if not any(lg["tracking_number"] == "SF10928374" for lg in timeout_waybills):
        errors.append("未检测到运单 SF10928374 的 simulate_timeout=true 标记")

    legacy_md = (data_dir / "knowledge" / "return_policy_2025_legacy.md").read_text(encoding="utf-8")
    active_md = (data_dir / "knowledge" / "return_policy_2026_q1.md").read_text(encoding="utf-8")
    if "effective_version: 2025_Q4" not in legacy_md or "status: deprecated" not in legacy_md:
        errors.append("return_policy_2025_legacy.md 缺少 deprecated / 2025_Q4 Frontmatter 标记")
    if "effective_version: 2026_Q1" not in active_md or "status: active" not in active_md:
        errors.append("return_policy_2026_q1.md 缺少 active / 2026_Q1 Frontmatter 标记")

    ret_or_log = sum(1 for t in tickets if t["category"] in {"return_exchange", "logistics_tracking"})
    ratio = ret_or_log / len(tickets) if tickets else 0.0
    if ratio < 0.60:
        errors.append(f"工单 return+logistics 占比应 >= 60%，当前 {ratio:.2%}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "stats": {
            "customers": len(customers),
            "dirty_customers": len(dirty_phones),
            "products": len(products),
            "missing_category_products": len(missing_cats),
            "orders": len(orders),
            "cancelled_orders": len(cancelled_orders),
            "logistics": len(logistics),
            "timestamp_inverted_logistics": len(inverted_timestamps),
            "timeout_waybills": len(timeout_waybills),
            "after_sales": len(after_sales),
            "tickets": len(tickets),
            "scenario_catalog": len(scenario_catalog),
            "return_plus_logistics_ratio": round(ratio, 4),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Day 2 data integrity & dirty-data markers.")
    parser.add_argument("--project-dir", default=".", help="Path to student project root (default: .)")
    args = parser.parse_args()
    result = validate_day2(Path(args.project_dir).resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
