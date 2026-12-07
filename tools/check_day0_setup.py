#!/usr/bin/env python3
"""Day 0 工程建仓与配置自动化体检脚本（零外部依赖，仅使用 Python 标准库）。

用法：
  python3 check_day0_setup.py --project-dir ./ai-cs-fde
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REQUIRED_DIRS = [
    "docs",
    "data",
    "schemas",
    "starter",
    "tools",
    ".agents/skills",
    "student-project",
    "student-project/01_business_discovery",
    "student-project/02_domain_model",
    "student-project/03_scenario_data",
    "student-project/04_architecture",
    "student-project/05_application",
    "student-project/06_evaluation",
    "student-project/07_delivery",
    "student-project/specs",
]

REQUIRED_FILES = [
    "AGENTS.md",
    "README.md",
    ".env.example",
    ".env",
    ".gitignore",
    "requirements.txt",
    "pyproject.toml",
    "student-project/07_delivery/ai_agent_task_log.md",
]


def _check_env_python_git() -> tuple[bool, str]:
    py_ok = sys.version_info >= (3, 12)
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    try:
        proc = subprocess.run(["git", "--version"], capture_output=True, text=True, check=False)
        git_ok = proc.returncode == 0
        git_ver = proc.stdout.strip() or proc.stderr.strip()
    except FileNotFoundError:
        git_ok = False
        git_ver = "git not found"

    ok = py_ok and git_ok
    detail = f"Python={py_ver} ({'OK >=3.12' if py_ok else 'NEED >=3.12'}), Git={git_ver}"
    return ok, detail


def _check_dir_layout(root: Path) -> tuple[bool, str]:
    missing = [d for d in REQUIRED_DIRS if not (root / d).is_dir()]
    if missing:
        return False, f"缺失 {len(missing)} 个目录: {', '.join(missing[:5])}{'...' if len(missing) > 5 else ''}"
    return True, f"全部 {len(REQUIRED_DIRS)} 个标准分层目录均已存在"


def _check_core_files(root: Path, allow_template_mode: bool = False) -> tuple[bool, str]:
    req_files = [f for f in REQUIRED_FILES if not (allow_template_mode and f == ".env")]
    missing = []
    empty = []
    for rel in req_files:
        fp = root / rel
        if not fp.is_file():
            missing.append(rel)
        elif fp.stat().st_size == 0:
            empty.append(rel)
    if missing or empty:
        parts = []
        if missing:
            parts.append(f"缺失: {', '.join(missing)}")
        if empty:
            parts.append(f"为空: {', '.join(empty)}")
        return False, "; ".join(parts)
    suffix = "（模板样板模式：已跳过未入库的 .env 检查）" if allow_template_mode else ""
    return True, f"全部 {len(req_files)} 份核心配置与任务日志文件齐备且非空{suffix}"


def _check_config_guards(root: Path, allow_template_mode: bool = False) -> tuple[bool, str]:
    issues: list[str] = []

    agents_fp = root / "AGENTS.md"
    if agents_fp.is_file():
        agents_txt = agents_fp.read_text(encoding="utf-8", errors="ignore").lower()
        if "tests" not in agents_txt or "data" not in agents_txt:
            issues.append("AGENTS.md 缺少对 tests/ 或 data/ 只读红线的明确说明")
        if "student-project" not in agents_txt:
            issues.append("AGENTS.md 缺少对 student-project/ 作业归档目录的说明")
    else:
        issues.append("未找到 AGENTS.md")

    gi_fp = root / ".gitignore"
    if gi_fp.is_file():
        gi_lines = {ln.strip().rstrip("/") for ln in gi_fp.read_text(encoding="utf-8", errors="ignore").splitlines()}
        if ".env" not in gi_lines:
            issues.append(".gitignore 未忽略 .env")
        if ".venv" not in gi_lines and "venv" not in gi_lines:
            issues.append(".gitignore 未忽略 .venv")
    else:
        issues.append("未找到 .gitignore")

    env_fp = root / ".env"
    env_label = ".env"
    if not env_fp.is_file() and allow_template_mode:
        env_fp = root / ".env.example"
        env_label = ".env.example"
    if env_fp.is_file():
        env_txt = env_fp.read_text(encoding="utf-8", errors="ignore")
        if not re.search(r"^\s*LLM_MODE\s*=\s*mock\s*$", env_txt, flags=re.MULTILINE):
            issues.append(f"{env_label} 中未配置 LLM_MODE=mock")
        if re.search(r"sk-[A-Za-z0-9]{20,}", env_txt):
            issues.append(f"{env_label} 疑似包含明文真实 API Key（请保持占位或留空）")
    else:
        issues.append(f"未找到 {env_label}")

    if issues:
        return False, " | ".join(issues)
    return True, f"AGENTS.md 红线、.gitignore 防泄密规则与 {env_label} (LLM_MODE=mock) 全部合规"


def _check_skill_and_log(root: Path) -> tuple[bool, str]:
    skills_dir = root / ".agents" / "skills"
    skills = list(skills_dir.rglob("SKILL.md")) if skills_dir.is_dir() else []
    log_fp = root / "student-project" / "07_delivery" / "ai_agent_task_log.md"
    if not skills:
        return False, ".agents/skills/ 下未检测到任何 SKILL.md 文件"
    if not log_fp.is_file():
        return False, "缺少 student-project/07_delivery/ai_agent_task_log.md"
    return True, f"已安装 {len(skills)} 个 Skill（{skills[0].parent.name}）且任务日志已就绪"


def _check_git_initialized(root: Path, allow_template_mode: bool = False) -> tuple[bool, str]:
    if not (root / ".git").is_dir():
        if allow_template_mode:
            return True, "模板样板模式跳过 .git 检查（学员真实建仓请勿加 --allow-template-mode）"
        return False, "未初始化 Git 仓库（缺少 .git 目录，请先确认 .gitignore 后执行 git init）"
    return True, ".git 仓库已初始化"


def run_checks(project_dir: Path, allow_template_mode: bool = False) -> int:
    root = project_dir.resolve()
    mode_tag = " [模板样板自检模式]" if allow_template_mode else ""
    print(f"=== FDE 2.0 Day 0 工程建仓与配置体检{mode_tag} ===")
    print(f"目标工程目录: {root}\n")

    if not root.is_dir():
        print(f"[FAIL] TARGET_EXISTS: 目录不存在 -> {root}")
        return 1

    checks = [
        ("ENV_PYTHON_GIT", _check_env_python_git()),
        ("DIR_LAYOUT", _check_dir_layout(root)),
        ("CORE_CONFIG_FILES", _check_core_files(root, allow_template_mode=allow_template_mode)),
        ("CONFIG_CONTENT_GUARD", _check_config_guards(root, allow_template_mode=allow_template_mode)),
        ("SKILL_AND_LOG", _check_skill_and_log(root)),
        ("GIT_INITIALIZED", _check_git_initialized(root, allow_template_mode=allow_template_mode)),
    ]

    passed = 0
    for name, (ok, msg) in checks:
        tag = "[PASS]" if ok else "[FAIL]"
        print(f"{tag} {name}: {msg}")
        if ok:
            passed += 1

    print(f"\n汇总结果: {passed} / {len(checks)} 项通过")
    if passed == len(checks):
        print("🎉 Day 0 工程搭建与配置全部通过！已具备进入 Day 1 的全部条件。")
        return 0
    print("⚠️ 存在未通过项，请对照上方提示与《参考样本_Day0标准工程》修复后重跑。")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify FDE Bootcamp 2.0 Day 0 project setup.")
    parser.add_argument("--project-dir", default=".", help="Path to student project root (default: current dir)")
    parser.add_argument(
        "--allow-template-mode",
        action="store_true",
        help="Allow checking committed reference templates that omit .env and .git (do not use for student repos)",
    )
    args = parser.parse_args()
    return run_checks(Path(args.project_dir), allow_template_mode=args.allow_template_mode)


if __name__ == "__main__":
    raise SystemExit(main())
