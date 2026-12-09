# ai-cs-fde

FDE 实战营项目。每日作业归档在 `student-project/`，工程实现放在 `starter/`。

本工程用于 FDE 实战营 2.0 的「云帆优选」受控 AI 客服系统。从 Day 0 建立工作区，后续课程资源按天加入。

## 目录导航

| 路径 | 内容 |
| --- | --- |
| [AGENTS.md](AGENTS.md) | 工程协作规则、只读范围与验收要求。 |
| [Day 0 Skill](.agents/skills/fde-day0-setup/SKILL.md) | 起步配置、Git 初始化顺序与 Day 0 验收。 |
| `docs/` | 课程文档和技术规范。 |
| `data/`、`schemas/` | 只读数据、知识库与交付物校验契约。 |
| `starter/src/`、`starter/tests/` | 工程实现与课程验收测试。 |
| `tools/` | 体检与验收脚本。 |
| `student-project/` | 作业目录 `01_business_discovery` 至 `07_delivery`、规格目录 `specs/` 和 [AI 协作日志](student-project/07_delivery/ai_agent_task_log.md)。 |

## Day 0 快速自检

需要 Python 3.12 或更新版本及 Git。已有 `.venv` 时可直接使用其中的 Python。下面的命令适用于已初始化 Git 的工作区。

Windows PowerShell：

```powershell
if (-not (Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe tools/check_day0_setup.py --project-dir .
```

macOS 或 Linux：

```bash
test -x .venv/bin/python || python3 -m venv .venv
test -f .env || cp .env.example .env
.venv/bin/python tools/check_day0_setup.py --project-dir .
```

Day 0 使用 `LLM_MODE=mock`，`OPENAI_API_KEY` 留空。体检脚本只使用 Python 标准库，课程依赖及最低版本见 `requirements.txt` 和 `pyproject.toml`。
