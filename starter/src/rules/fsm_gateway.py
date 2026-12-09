"""TODO(Day3-T3 & Day4-T5): 通用有限状态机（FSM）工具门控内核（从零实现）。

契约要求（详见 docs_spec/02 & 03 & data/specs/m1-object-model.yaml）：
- 从 `m1-object-model.yaml` 加载状态定义与合法跃迁表；
- `get_allowed_tools(current_status)`: 按当前售后状态裁剪允许调用的工具列表（例如 `ITEM_SHIPPED` 严禁暴露 `create_return_request`）；
- `is_tool_allowed(current_status, tool_name)`: 布尔判断是否允许调用；
- `validate_transition(current_status, trigger)`: 校验跃迁合法性，非法跳步必须抛出 `FSMIllegalTransitionError`。
"""

from __future__ import annotations

from pathlib import Path
import yaml


class FSMIllegalTransitionError(Exception):
    """Raised when an operation attempts an invalid state transition."""

    def __init__(self, current_status: str, trigger: str, message: str | None = None) -> None:
        self.current_status = current_status
        self.trigger = trigger
        super().__init__(message or f"FSM非法状态跳转拦截：当前状态 '{current_status}' 不允许触发 '{trigger}'")


ALL_8_TOOLS = [
    "create_customer_ticket",
    "create_return_request",
    "get_customer_profile",
    "get_logistics_tracking",
    "get_order_detail",
    "search_product_info",
    "search_service_policy",
    "transfer_to_human",
]


class FSMGateway:
    """Pure skeleton for state-driven tool gating and transition enforcement."""

    def __init__(self, m1_yaml_path: Path) -> None:
        self.m1_data = yaml.safe_load(m1_yaml_path.read_text(encoding="utf-8")) or {}
        self.initial_status = "APPLIED"

    def get_allowed_tools(self, current_status: str | None) -> list[str]:
        raise NotImplementedError("TODO(Day3-T3): 请实现基于状态机的工具列表裁剪逻辑")

    def is_tool_allowed(self, current_status: str | None, tool_name: str) -> bool:
        raise NotImplementedError("TODO(Day3-T3): 请实现工具准入检查 is_tool_allowed")

    def validate_transition(self, current_status: str, trigger: str) -> str:
        raise NotImplementedError("TODO(Day3-T3): 请实现状态跃迁合法性校验，非法时抛 FSMIllegalTransitionError")
