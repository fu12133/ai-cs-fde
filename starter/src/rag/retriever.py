"""TODO(Day3-T2): 通用版本化 RAG 检索引擎（从零实现，与具体业务解耦）。

契约要求（详见 docs_spec/02 & 03）：
1. `__init__` 保存 `knowledge_dir`、初始化 `self.chunks: list[KnowledgeChunk] = []`，并调用 `self._load_chunks()`（注意：未实现时保持安全初始化或由 `search` 触发异常均可；为通过 Day 0 冒烟导入，切勿在模块顶层报错；`__init__` 中若调用 `_load_chunks()` 捕获 `NotImplementedError` 并在 `search` 抛出，可同时保证 smoke 初始化不崩与 T2 单测精确失败）。
2. `_parse_frontmatter(raw_text)`: 解析 YAML Frontmatter 与 Markdown 正文。
3. `_load_chunks()`: 遍历 `knowledge_dir/*.md`，按 `## ` 二级标题切分 Chunk，写入 `doc_id`, `title`, `effective_version`, `status`, `section`, `content`, `source_file`。
4. `search(query, *, enable_version_filter=True, doc_id_prefixes=None, top_k=3)`:
   - 支持 `doc_id_prefixes` 物理隔离；
   - 当 `enable_version_filter=True` 时，强制过滤仅保留 `effective_version == "2026_Q1"` 且 `status == "active"`；
   - 按相关性排序返回 `top_k` 个 `KnowledgeChunk`。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class KnowledgeChunk:
    doc_id: str
    title: str
    effective_version: str
    status: str
    section: str
    content: str
    source_file: str


def _parse_frontmatter(raw_text: str) -> tuple[dict, str]:
    raise NotImplementedError("TODO(Day3-T2): 请实现 YAML Frontmatter 解析逻辑")


def _bigrams(text: str) -> set[str]:
    raise NotImplementedError("TODO(Day3-T2): 请实现中文/英文双字切片函数 _bigrams")


class PolicyKnowledgeRetriever:
    """Pure skeleton for version-aware Markdown RAG retrieval."""

    def __init__(self, knowledge_dir: Path) -> None:
        self.knowledge_dir = knowledge_dir
        self.chunks: list[KnowledgeChunk] = []
        try:
            self._load_chunks()
        except NotImplementedError:
            pass

    def _load_chunks(self) -> None:
        raise NotImplementedError("TODO(Day3-T2): 请实现 Markdown 切片与 Metadata 解析加载")

    def search(
        self,
        query: str,
        *,
        enable_version_filter: bool = True,
        doc_id_prefixes: tuple[str, ...] | None = None,
        top_k: int = 3,
    ) -> list[KnowledgeChunk]:
        raise NotImplementedError("TODO(Day3-T2): 请实现带版本强过滤与前缀隔离的 search()")
