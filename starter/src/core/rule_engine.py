"""Backward-compatible re-export; canonical implementation lives in rules/rule_engine.py.

注意：本文件只是兼容壳（re-export），改这里不会影响运行结果。
KI-002 请改 starter/src/rules/rule_engine.py。
"""

from rules.rule_engine import RuleEngine, RuleEvalOutcome

__all__ = ["RuleEngine", "RuleEvalOutcome"]
