"""Backward-compatible re-export; canonical implementation lives in rules/fsm_gateway.py.

注意：本文件只是兼容壳（re-export），改这里不会影响运行结果。
KI-001 请改 starter/src/rules/fsm_gateway.py。
"""

from rules.fsm_gateway import FSMGateway, FSMIllegalTransitionError

__all__ = ["FSMGateway", "FSMIllegalTransitionError"]
