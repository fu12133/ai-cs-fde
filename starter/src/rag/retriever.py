"""Version-aware retrieval over Markdown knowledge documents."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata
from typing import Any

import yaml


CURRENT_VERSION = "2026_Q1"
SECTION_HEADING = re.compile(r"^##[ \t]+(.+)$", re.MULTILINE)
TEXT_RUN = re.compile(r"[^\W_]+")
TERM = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]|[a-z]+|\d+")


@dataclass
class KnowledgeChunk:
    doc_id: str
    title: str
    effective_version: str
    status: str
    section: str
    content: str
    source_file: str
    replaced_by: str | None = None


def _parse_frontmatter(raw_text: str) -> tuple[dict[str, Any], str]:
    lines = raw_text.splitlines(keepends=True)
    if not lines or lines[0].rstrip() != "---":
        return {}, raw_text

    for index, line in enumerate(lines[1:], start=1):
        if line.rstrip() == "---":
            body = "".join(lines[index + 1 :])
            try:
                metadata = yaml.safe_load("".join(lines[1:index]))
            except yaml.YAMLError:
                return {}, body
            return (metadata if isinstance(metadata, dict) else {}), body

    return {}, raw_text


def _normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def _bigrams(text: str) -> set[str]:
    return {
        run[index : index + 2]
        for run in TEXT_RUN.findall(_normalize(text))
        for index in range(len(run) - 1)
    }


class PolicyKnowledgeRetriever:
    """Load source metadata once and rank only eligible knowledge chunks."""

    def __init__(self, knowledge_dir: Path) -> None:
        self.knowledge_dir = Path(knowledge_dir)
        self.chunks: list[KnowledgeChunk] = []
        self._load_chunks()

    def _load_chunks(self) -> None:
        for path in sorted(self.knowledge_dir.glob("*.md")):
            frontmatter, body = _parse_frontmatter(path.read_text(encoding="utf-8-sig"))
            metadata = {
                key: value.strip()
                for key, value in frontmatter.items()
                if isinstance(value, str) and value.strip()
            }
            if not {"doc_id", "effective_version", "status"} <= metadata.keys():
                continue

            title = metadata.get("title", path.stem)
            parts = SECTION_HEADING.split(body)
            sections = [title, *parts[1::2]]
            for section, text in zip(sections, parts[::2]):
                content = text.strip()
                if not content:
                    continue

                self.chunks.append(
                    KnowledgeChunk(
                        doc_id=metadata["doc_id"],
                        title=title,
                        effective_version=metadata["effective_version"],
                        status=metadata["status"],
                        section=section.strip(),
                        content=content,
                        source_file=str(path),
                        replaced_by=metadata.get("replaced_by"),
                    )
                )

    def search(
        self,
        query: str,
        *,
        enable_version_filter: bool = True,
        doc_id_prefixes: tuple[str, ...] | None = None,
        top_k: int = 3,
    ) -> list[KnowledgeChunk]:
        if top_k <= 0:
            return []

        candidates = [
            chunk
            for chunk in self.chunks
            if doc_id_prefixes is None or chunk.doc_id.startswith(doc_id_prefixes)
        ]
        if enable_version_filter:
            candidates = [
                chunk
                for chunk in candidates
                if chunk.effective_version == CURRENT_VERSION and chunk.status == "active"
            ]
        if not candidates:
            return []

        query_bigrams = _bigrams(query)
        query_terms = Counter(TERM.findall(_normalize(query)))
        if not query_bigrams and not query_terms:
            return []

        scored: list[tuple[int, KnowledgeChunk]] = []
        for chunk in candidates:
            text = f"{chunk.section}\n{chunk.content}"
            bigram_matches = len(query_bigrams & _bigrams(text))
            matching_terms = query_terms & Counter(TERM.findall(_normalize(text)))
            score = 2 * bigram_matches + matching_terms.total()
            if score > 0:
                scored.append((score, chunk))

        # Stable sorting preserves file and section order for equal scores.
        scored.sort(key=lambda match: match[0], reverse=True)
        return [chunk for _, chunk in scored[:top_k]]
