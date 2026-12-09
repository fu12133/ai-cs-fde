"""TODO(Day4-T6): 商品规格 FAQ 与售后政策 RAG 受控查询工具（从零实现）。

契约要求：
- `search_product_info`: 校验 FSM，调用 `rag.search(..., doc_id_prefixes=("FAQ-PROD", "POL-RET"))`；
- `search_service_policy`: 校验 FSM，调用 `rag.search(..., doc_id_prefixes=("POL-", "SOP-"))`；
- 必须透传 `ctx.enable_rag_version_filter` 并记 `RAG_QUERY` 审计日志。
"""

from __future__ import annotations

from typing import Any

from core.audit_logger import AuditLogger
from rag.retriever import PolicyKnowledgeRetriever
from rules.fsm_gateway import FSMGateway
from tools.base import SessionContext


def search_product_info(
    rag: PolicyKnowledgeRetriever,
    fsm: FSMGateway,
    audit: AuditLogger,
    query: str,
    ctx: SessionContext,
) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现受控商品知识库查询工具")


def search_service_policy(
    rag: PolicyKnowledgeRetriever,
    fsm: FSMGateway,
    audit: AuditLogger,
    query: str,
    ctx: SessionContext,
) -> dict[str, Any]:
    raise NotImplementedError("TODO(Day4-T6): 请实现受控售后服务政策查询工具")
