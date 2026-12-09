"""TODO(Day4-T7): 意图识别与缺参追问路由器（Mock + Live 双模式，从零实现）。

契约要求：
- `route_deterministic(text, session_id)`: 返回 `{"intent": str, "missing_slot_prompt": str, "tool_actions": list[dict]}`；
  支持查订单/查物流/商品保养/售后政策/退货退款/查档案/转人工；缺订单号或运单号时必须反问而非猜测；越界问题拒绝回答。
- `route_with_live_llm(config, *, user_input, customer_id, session_id, allowed_tools)`: 仅绑定 FSM 允许的 Tool Schema。
"""

from __future__ import annotations

from typing import Any

from core.config import RuntimeConfig


def route_deterministic(text: str, session_id: str) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T7): 请实现确定性意图路由与关键槽位追问")


def route_with_live_llm(
    config: RuntimeConfig,
    *,
    user_input: str,
    customer_id: str,
    session_id: str,
    allowed_tools: list[str],
) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T7): 请实现绑定 FSM 裁剪工具集的 Live LLM 路由")
