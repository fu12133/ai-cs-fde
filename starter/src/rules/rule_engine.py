"""Evaluate the frozen after-sales rules without mutating business state."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml


@dataclass
class RuleEvalOutcome:
    rule_id: str
    rule_name: str
    passed: bool
    failure_action: str | None
    reason_code: str | None
    source_document: str
    explanation: str


class RuleEngine:
    """Evaluate R001–R005 and report their YAML-defined outcomes."""

    def __init__(self, m3_yaml_path: Path) -> None:
        data = yaml.safe_load(m3_yaml_path.read_text(encoding="utf-8")) or {}
        self.rules: dict[str, dict[str, Any]] = {
            rule["rule_id"]: rule for rule in data.get("rules", [])
        }

    def evaluate_after_sales_eligibility(
        self,
        *,
        sign_for_timestamp: datetime,
        apply_timestamp: datetime,
        category_id: str,
        is_customized: bool,
        is_perishable: bool,
        is_used: bool,
        refund_amount_cents: int,
        auto_approve_requested: bool = True,
    ) -> list[RuleEvalOutcome]:
        if not isinstance(sign_for_timestamp, datetime) or not isinstance(
            apply_timestamp, datetime
        ):
            raise ValueError("签收和申请时间均须为有效的 datetime")

        sign_has_offset = sign_for_timestamp.utcoffset() is not None
        apply_has_offset = apply_timestamp.utcoffset() is not None
        if sign_has_offset != apply_has_offset:
            raise ValueError("签收和申请时间须使用一致的时间基准")
        if sign_has_offset:
            sign_for_timestamp = sign_for_timestamp.astimezone(timezone.utc)
            apply_timestamp = apply_timestamp.astimezone(timezone.utc)
        if apply_timestamp < sign_for_timestamp:
            raise ValueError("申请时间早于签收时间")

        if not isinstance(category_id, str) or not category_id.strip():
            raise ValueError("商品类目缺失，须先复核")
        if not all(
            isinstance(flag, bool)
            for flag in (is_customized, is_perishable, is_used, auto_approve_requested)
        ):
            raise ValueError("商品属性和自动审批请求标志须为布尔值")
        if (
            not isinstance(refund_amount_cents, int)
            or isinstance(refund_amount_cents, bool)
            or refund_amount_cents < 0
        ):
            raise ValueError("拟退款金额须为非负整数分")

        within_window = (apply_timestamp - sign_for_timestamp) <= timedelta(days=7)
        excluded_product = (
            is_customized
            or is_perishable
            or category_id.strip() in {"CAT_FRESH", "CAT_UNDERWEAR"}
        )
        requires_approval = refund_amount_cents >= 100000

        # Expose both time checks so eligibility and automatic creation have
        # separate outcomes, even when no automatic approval was requested.
        checks = (
            ("R001", within_window, "申请在签收后 7 天内", "申请已超过签收后 7 天"),
            ("R002", not excluded_product, "商品符合类目和属性要求", "商品类目或属性排除自动退货"),
            ("R003", not is_used, "商品未使用", "商品已使用，须人工审核"),
            ("R004", within_window, "申请符合自动建单时限", "申请超期，禁止自动建单"),
            ("R005", not requires_approval, "拟退款金额低于审批门槛", "拟退款金额达到审批门槛，须通过 DG-001"),
        )

        outcomes: list[RuleEvalOutcome] = []
        for rule_id, passed, success_message, failure_message in checks:
            rule = self.rules[rule_id]
            outcomes.append(
                RuleEvalOutcome(
                    rule_id=rule_id,
                    rule_name=rule["rule_name"],
                    passed=passed,
                    failure_action=None if passed else rule["failure_action"],
                    reason_code=None if passed else rule["reason_code"],
                    source_document=rule["source_document"],
                    explanation=success_message if passed else failure_message,
                )
            )

        return outcomes
