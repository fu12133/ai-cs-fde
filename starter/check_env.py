"""V2 Pre-camp Environment & Infrastructure Shell Check (without prebuilt Agent logic)."""

from __future__ import annotations

import argparse
import importlib
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
SRC_DIR = PROJECT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> int:
    parser = argparse.ArgumentParser(description="FDE Bootcamp 2.0 Environment Check")
    parser.add_argument(
        "--pre-camp-pass",
        action="store_true",
        help="Run full 4-item Pre-Camp Readiness Pass (Env + Core DB/Audit Shell + Smoke Pytest + Git)",
    )
    args = parser.parse_args()

    print("=== FDE Bootcamp 2.0 Environment Check (Pure Shell Edition) ===")
    checks: list[tuple[str, bool, str]] = []

    py_ok = sys.version_info >= (3, 11)
    checks.append(("Python >= 3.11", py_ok, f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"))

    for pkg in ["yaml", "jsonschema", "pydantic", "langgraph", "openai", "streamlit", "pytest"]:
        try:
            importlib.import_module(pkg)
            checks.append((f"Package '{pkg}'", True, "installed"))
        except Exception as exc:
            checks.append((f"Package '{pkg}'", False, str(exc)))

    from core.audit_logger import AuditLogger
    from core.config import DATA_DIR, KNOWLEDGE_DIR, SPECS_DIR, RuntimeConfig
    from core.db import DatabaseManager
    from core.decision_gate import DecisionGateManager

    data_ok = (DATA_DIR / "database" / "orders.csv").exists() and (SPECS_DIR / "m1-object-model.yaml").exists() and KNOWLEDGE_DIR.exists()
    checks.append(("Self-contained data/ & specs/", data_ok, str(DATA_DIR)))

    shell_ok = False
    shell_detail = ""
    try:
        cfg = RuntimeConfig(llm_mode="mock", db_path=":memory:")
        db = DatabaseManager(":memory:", cfg.csv_dir)
        orders_cnt = db.query_one("SELECT COUNT(*) AS cnt FROM orders")["cnt"]
        audit = AuditLogger(db)
        gate = DecisionGateManager(cfg.specs_dir / "m5-actor-model.yaml", db, audit)
        shell_ok = orders_cnt == 300 and bool(gate)
        shell_detail = f"DB orders={orders_cnt}, AuditLogger & DecisionGate ready"
    except Exception as exc:
        shell_detail = str(exc)
    checks.append(("Core Infrastructure Shell", shell_ok, shell_detail))

    if args.pre_camp_pass:
        git_proc = subprocess.run(["git", "--version"], capture_output=True, text=True)
        git_ok = git_proc.returncode == 0
        checks.append(("Git CLI Available", git_ok, (git_proc.stdout or git_proc.stderr).strip()))

        smoke_proc = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/test_framework_smoke.py", "-q"],
            cwd=PROJECT_DIR,
            capture_output=True,
            text=True,
        )
        smoke_ok = smoke_proc.returncode == 0
        out = (smoke_proc.stdout or smoke_proc.stderr).strip()
        smoke_detail = out.splitlines()[-1] if out else ""
        checks.append(("2.0 Framework Smoke Pytest", smoke_ok, smoke_detail))

    all_ok = all(ok for _, ok, _ in checks)
    for name, ok, detail in checks:
        mark = "✅ PASS" if ok else "❌ FAIL"
        print(f"{mark} | {name:<32} | {detail}")

    if args.pre_camp_pass:
        print("\n=== FDE 2.0 Pre-Camp 4-Point Readiness Summary ===")
        print(f"[{'✅' if py_ok and data_ok else '❌'}] 1. 环境与数据源就绪 (Python + 依赖 + data/specs)")
        print(f"[{'✅' if shell_ok else '❌'}] 2. 第1层基础设施壳就绪 (DB + Audit + DecisionGate)")
        print(f"[{'✅' if checks[-1][1] else '❌'}] 3. 框架冒烟测试通过 (test_framework_smoke.py)")
        print(f"[{'✅' if checks[-2][1] else '❌'}] 4. Git CLI 就绪")

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
