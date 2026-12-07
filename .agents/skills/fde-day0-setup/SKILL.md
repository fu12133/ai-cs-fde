---
name: fde-day0-setup
description: 指导 CodeBuddy 与学员在 Day 0 按标准分层新建项目目录、完成 AGENTS.md/.env/.gitignore/venv/Git 配置，并执行 check_day0_setup.py 自动化验收。
---

# FDE Day 0 建仓与配置规范技能（Dev-Setup Skill）

当学员或工程师要求从零初始化 `ai-cs-fde` 项目工程、配置 `AGENTS.md` / 环境文件或核验 Day 0 就绪状态时，触发本技能。

## 1. 严禁越界红线
- **严禁提前编造业务代码**：Day 0 禁止生成 `retriever.py`、`rule_engine.py`、`router.py`、`graph.py` 等业务或测试源码。
- **严禁编造或提交敏感信息**：`.env` 必须保持 `LLM_MODE=mock` 且 `OPENAI_API_KEY=` 留空；先写入 `.gitignore`，项目初始化 Git 前验证忽略规则，绝对禁止把 `.env` 或 `.venv/` 纳入 Git 版本控制。
- **严禁跳过 Plan 直接落盘**：创建目录或覆盖配置文件前，必须先列出逐文件变更计划和红线，再按用户授权落盘。
- **严禁篡改验收脚本或虚报结果**：必须原样输出 `check_day0_setup.py` 终端输出，禁止修改校验条件凑过关。

## 2. 标准 6 步执行流程
1. **Plan 目录结构**：确认目标目录包含 `docs/`、`data/`、`schemas/`、`starter/`、`tools/`、`.agents/skills/` 与 `student-project/{01..07,specs}`。
2. **落盘根配置**：生成并核对 `AGENTS.md`（含目录说明、只读红线、先 Plan 后编码、验收习惯）、`README.md`、`.env.example`、`.env`、`.gitignore`、`requirements.txt`、`pyproject.toml`。
3. **落盘占位 README 与作业目录**：确保 `student-project/07_delivery/ai_agent_task_log.md` 存在且包含 Day 0 协作日志模板。
4. **验证 Python 与虚拟环境**：核对 Python >= 3.12 并检查 `.venv`。如果尚未创建虚拟环境，先写好 `.gitignore`，再用 `python -m venv .venv`（Windows）或 `python3 -m venv .venv`（macOS/Linux）创建。
5. **先核验忽略规则，再初始化 Git**：目标工程尚未建仓时，使用工作区外的临时 Git 元数据和目标工作树执行 `git --git-dir=<临时 Git 目录> --work-tree=<目标工程目录> status --short --ignored --untracked-files=normal -- .env .venv .env.example`。临时元数据可用 Git 的裸仓库方式在目标工程外创建。确认输出包含 `!! .env` 和 `!! .venv/`，并用同一上下文的 `git check-ignore -v -- .env .venv/` 确认匹配的是项目 `.gitignore`。核验成功后才在目标工程执行 `git init`，并复查忽略状态和索引。
6. **执行 Day 0 自动化体检**：从工程根目录使用虚拟环境的 Python 运行 `tools/check_day0_setup.py --project-dir .`。如果工程缺少脚本，从课程参考工程原样复制。

## 3. 最终验收标准与自检命令
```bash
python3 tools/check_day0_setup.py --project-dir .
```
- **过关要求**：6 大检查项（`ENV_PYTHON_GIT`、`DIR_LAYOUT`、`CORE_CONFIG_FILES`、`CONFIG_CONTENT_GUARD`、`SKILL_AND_LOG`、`GIT_INITIALIZED`）全部输出 `[PASS]`，且退出码为 `0`。
