"""Runtime configuration and self-contained data path resolution (Starter)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = PROJECT_DIR.parent


def _load_dotenv(env_path: Path) -> None:
    """Load key=value pairs from .env without overriding existing process env vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


_load_dotenv(PROJECT_DIR / ".env")

_LOCAL_DATA = PROJECT_DIR / "data"
DATA_DIR = _LOCAL_DATA if _LOCAL_DATA.exists() else REPO_ROOT / "data"

SPECS_DIR = DATA_DIR / "specs"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
DB_CSV_DIR = DATA_DIR / "database"
DEFAULT_DB_PATH = PROJECT_DIR / ".data" / "ai_cs_starter_v2.db"

DEFAULT_NOW_ISO = "2026-11-25T10:00:00+08:00"
HIGH_VALUE_THRESHOLD_CENTS = 100000  # ¥1,000.00


@dataclass
class RuntimeConfig:
    """Configuration for the AI Customer Service runtime."""

    llm_mode: str = field(default_factory=lambda: os.getenv("LLM_MODE", "mock"))
    operation_mode: str = field(default_factory=lambda: os.getenv("OPERATION_MODE", "auto"))  # "auto" | "copilot" | "human_only"
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_base_url: str = field(
        default_factory=lambda: os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    )
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    db_path: Path = DEFAULT_DB_PATH
    data_dir: Path = DATA_DIR
    specs_dir: Path = SPECS_DIR
    knowledge_dir: Path = KNOWLEDGE_DIR
    csv_dir: Path = DB_CSV_DIR
    enable_rag_version_filter: bool = True
    fixed_now: datetime = datetime.fromisoformat(DEFAULT_NOW_ISO)
