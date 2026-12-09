"""Day 0 Framework Smoke Tests: verify Layer 1 shell, DB seeds, specs, and clean skeleton imports."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

from core.audit_logger import AuditLogger
from core.config import DATA_DIR, KNOWLEDGE_DIR, SPECS_DIR, RuntimeConfig
from core.db import DatabaseManager
from core.decision_gate import DecisionGateManager

STARTER_DIR = Path(__file__).resolve().parents[1]
if str(STARTER_DIR) not in sys.path:
    sys.path.insert(0, str(STARTER_DIR))


def test_layer1_infrastructure_and_seed_data() -> None:
    cfg = RuntimeConfig(llm_mode="mock", db_path=":memory:")
    db = DatabaseManager(":memory:", cfg.csv_dir)

    assert db.query_one("SELECT COUNT(*) AS cnt FROM customers")["cnt"] == 100
    assert db.query_one("SELECT COUNT(*) AS cnt FROM orders")["cnt"] == 300
    assert db.query_one("SELECT COUNT(*) AS cnt FROM logistics")["cnt"] >= 250
    assert db.query_one("SELECT COUNT(*) AS cnt FROM after_sales")["cnt"] == 50

    audit = AuditLogger(db)
    gate = DecisionGateManager(cfg.specs_dir / "m5-actor-model.yaml", db, audit)
    assert audit is not None and gate is not None

    assert (DATA_DIR / "business" / "scenario_catalog.csv").is_file()
    assert (KNOWLEDGE_DIR / "return_policy_2026_q1.md").is_file()
    assert (SPECS_DIR / "m1-object-model.yaml").is_file()


def test_required_packaging_and_docs_spec_files() -> None:
    for fn in [".env.example", "requirements.txt", "README.md", "app.py", "cli.py", "check_env.py"]:
        assert (STARTER_DIR / fn).is_file(), f"Missing {fn}"
    for spec_doc in [
        "01_全量需求规格说明书_PRD.md",
        "02_Agent总体架构与三层契约.md",
        "03_全量开发计划与测试矩阵_T1_to_T8.md",
        "04_CodeBuddy协作规范与安全审计清单.md",
    ]:
        assert (STARTER_DIR / "docs_spec" / spec_doc).is_file(), f"Missing docs_spec/{spec_doc}"


def test_all_skeleton_modules_import_cleanly() -> None:
    modules = [
        "agent.prompts",
        "rag.retriever",
        "rules.rule_engine",
        "rules.fsm_gateway",
        "security.access_control",
        "tools.base",
        "tools.controlled_tools",
        "tools.order_tool",
        "tools.logistics_tool",
        "tools.return_tool",
        "tools.handoff_tool",
        "tools.knowledge_tool",
        "agent.router",
        "agent.graph",
    ]
    for mod in modules:
        assert importlib.import_module(mod) is not None
