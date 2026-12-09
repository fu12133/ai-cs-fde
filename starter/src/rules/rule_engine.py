"""TODO(Day3-T3 & Day4-T5): 通用零副作用规则引擎 & R001–R005 退货资格校验（从零实现）。

契约要求（详见 docs_spec/02 & 03 & data/specs/m3-rule-model.yaml）：
- `evaluate_after_sales_eligibility(...)` 必须返回覆盖 `["R001", "R002", "R003", "R004", "R005"]` 的 `list[RuleEvalOutcome]`；
- R001: 签收到申请时间差必须 <= 7 天（精确到秒，7天+1秒即判定失败）；
- R002: 定制/生鲜/高风险特殊类目不允许无理由自动退货；
- R003: 已使用/损毁件不可直接自动退货；
- R004: 超期严禁自动放行；
- R005: `refund_amount_cents >= 100000`（1000.00 元，整数分判定）必须拦截并触发人工审批门（DG-001）。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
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
    """Pure skeleton for deterministic YAML-driven rule evaluation."""

    def __init__(self, m3_yaml_path: Path) -> None:
        data = yaml.safe_load(m3_yaml_path.read_text(encoding="utf-8")) or {}
        self.rules: dict[str, dict[str, Any]] = {
            r["rule_id"]: r for r in data.get("rules", []) if isinstance(r, dict) and "rule_id" in r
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
        raise NotImplementedError("TODO(Day3-T3/Day4-T5): 请从零实现 R001–R005 确定性规则判定")
