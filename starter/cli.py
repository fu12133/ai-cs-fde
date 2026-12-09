"""Interactive CLI Entrypoint for FDE AI Customer Service Agent (Starter)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from agent.graph import ControlledCustomerServiceAgent
from core.config import RuntimeConfig


MENU_TEXT = """===================================
 云帆优选 AI 客服受控终端 (Starter 学员版)
===================================
当前会话客户: {customer_id} | 模式: {llm_mode}
快捷指令:
  [1] 查询订单 (输入订单号，如 ORD-20261123-001)
  [2] 查询物流 (输入单号，如 ORD-20261124-006 或 SF10928374)
  [3] 咨询退货政策 / 申请退货
  [0] 退出
提示: 当前处于 Starter 模式，请结合 starter/known_issues.md 逐步修复 Day 4 Task 1-5。
"""


def run_once(agent: ControlledCustomerServiceAgent, user_input: str, customer_id: str) -> dict:
    try:
        res = agent.handle_turn(
            user_input=user_input,
            customer_id=customer_id,
            session_id="CLI-SESS-001",
        )
        print(f"\nAgent > {res['final_response']}")
        print(f"[Trace ID: {res['trace_id']} | 允许工具数: {len(res['allowed_tools'])} | 审计日志条数: {len(res['audit_logs'])}]")
        return res
    except Exception as exc:
        print(f"\n[Starter 异常提示] 执行中断（请检查对应 TODO 任务）: {exc}")
        return {"error": str(exc)}


def interactive_loop(customer_id: str, llm_mode: str) -> None:
    agent = ControlledCustomerServiceAgent(config=RuntimeConfig(llm_mode=llm_mode))
    print(MENU_TEXT.format(customer_id=customer_id, llm_mode=llm_mode))
    while True:
        try:
            raw = input("\n请输入你的问题 (或选 1/2/3/0) > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break
        if not raw or raw == "0":
            print("已退出客服终端。")
            break
        if raw.startswith("/switch "):
            customer_id = raw.split(maxsplit=1)[1].strip()
            print(f"已切换当前登录客户为: {customer_id}")
            continue
        if raw == "1":
            oid = input("请输入订单号 (示例 ORD-20261123-001) > ").strip()
            raw = f"帮我查询订单 {oid}"
        elif raw == "2":
            tid = input("请输入订单号或运单号 (示例 ORD-20261124-006) > ").strip()
            raw = f"查询物流 {tid}"
        elif raw == "3":
            raw = "你们现在的无理由退货政策是几天？"
        run_once(agent, raw, customer_id)


def main() -> int:
    parser = argparse.ArgumentParser(description="FDE AI-CS Starter CLI")
    parser.add_argument("--customer-id", default="CUST-0001")
    parser.add_argument("--mode", default=None, choices=["mock", "live"])
    parser.add_argument("--once", default=None, help="Run single turn non-interactively")
    args = parser.parse_args()

    cfg = RuntimeConfig()
    mode = args.mode or cfg.llm_mode
    if args.once:
        agent = ControlledCustomerServiceAgent(config=RuntimeConfig(llm_mode=mode))
        run_once(agent, args.once, args.customer_id)
        return 0
    interactive_loop(args.customer_id, mode)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
