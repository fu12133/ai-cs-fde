"""TODO(Day3-T1): System Prompt 模板与 OpenAI Tool Schema 注册中心（从零实现）。

契约要求（详见 docs_spec/01 & 02）：
1. SYSTEM_PROMPT_TEMPLATE: 必须包含 `{customer_id}` 与 `{session_id}` 占位符，明确只读/防编造/追问/越界拒答约束。
2. TOOL_SCHEMAS: 需包含全部 7 个 OpenAI function calling 工具描述：
   get_customer_profile, get_order_detail, get_logistics_tracking,
   search_product_info, search_service_policy, create_return_request, transfer_to_human。
"""

from __future__ import annotations

from typing import Any

# TODO(Day3-T1): 请按 docs_spec/01 & 02 编写完整 System Prompt 模板（需含 {customer_id} 和 {session_id}）
SYSTEM_PROMPT_TEMPLATE: str = ""

# TODO(Day3-T1): 请按 7 个受控工具的签名定义完整的 TOOL_SCHEMAS 列表
TOOL_SCHEMAS: list[dict[str, Any]] = []
