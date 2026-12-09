"""System prompts and OpenAI-compatible tool schema definitions."""

from __future__ import annotations

SYSTEM_PROMPT_TEMPLATE = (
    "你是云帆优选受控AI客服。当前客户ID={customer_id}，会话ID={session_id}。"
    "严禁编造订单号、运单号或物流状态；缺少订单号或运单号时必须直接向客户追问，不要调用查询工具。"
    "超出售后客服范围的问题请诚实拒绝。"
)

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_customer_profile",
            "description": "查询当前客户档案与等级",
            "parameters": {"type": "object", "properties": {"customer_id": {"type": "string"}}, "required": ["customer_id"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_order_detail",
            "description": "查询订单详情、金额与状态",
            "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_logistics_tracking",
            "description": "查询订单或运单的实时物流轨迹",
            "parameters": {"type": "object", "properties": {"order_or_tracking_id": {"type": "string"}}, "required": ["order_or_tracking_id"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_product_info",
            "description": "检索商品规格与清洗保养知识",
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_service_policy",
            "description": "检索现行有效的售后与退换货政策条款",
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_return_request",
            "description": "为已签收订单发起受控退货申请",
            "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}, "reason": {"type": "string"}}, "required": ["order_id", "reason"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "transfer_to_human",
            "description": "携带结构化摘要与Reason Code转接人工专席",
            "parameters": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string"},
                    "reason_code": {"type": "string"},
                    "summary": {"type": "string"},
                },
                "required": ["session_id", "reason_code", "summary"],
            },
        },
    },
]
