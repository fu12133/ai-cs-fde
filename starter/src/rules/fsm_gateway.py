"""State-driven tool gating and transition validation for after-sales cases."""

from __future__ import annotations

from pathlib import Path

import yaml


class FSMIllegalTransitionError(Exception):
    """Raised when an operation attempts an invalid state transition."""

    def __init__(
        self, current_status: str, trigger: str, message: str | None = None
    ) -> None:
        self.current_status = current_status
        self.trigger = trigger
        super().__init__(
            message
            or f"FSM非法状态跳转拦截：当前状态 '{current_status}' 不允许触发 '{trigger}'"
        )


ALL_8_TOOLS = [
    "create_customer_ticket",
    "create_return_request",
    "get_customer_profile",
    "get_logistics_tracking",
    "get_order_detail",
    "search_product_info",
    "search_service_policy",
    "transfer_to_human",
]


class FSMGateway:
    """Check state eligibility before callers apply role and business guards."""

    def __init__(self, m1_yaml_path: Path) -> None:
        self.m1_data = yaml.safe_load(m1_yaml_path.read_text(encoding="utf-8")) or {}
        after_sales = next(
            (
                aggregate
                for aggregate in self.m1_data.get("aggregate_roots", [])
                if aggregate.get("name") == "AfterSalesOrder"
            ),
            None,
        )
        if after_sales is None:
            raise ValueError("Missing AfterSalesOrder state machine in M1")

        state_machine = after_sales["state_machine"]
        self.initial_status: str = state_machine["initial_status"]
        self._transition_tools: dict[str, set[str]] = {
            status: set() for status in state_machine["states"]
        }
        self._transitions: dict[tuple[str, str], str] = {}
        if self.initial_status not in self._transition_tools:
            raise ValueError(f"Unknown initial state: {self.initial_status}")

        for transition in state_machine["transitions"]:
            source, target = transition["from"], transition["to"]
            key = (source, transition["trigger"])
            if source not in self._transition_tools or target not in self._transition_tools:
                raise ValueError(f"Transition references an unknown state: {source} -> {target}")
            if key in self._transitions:
                raise ValueError(f"Ambiguous FSM transition: {key}")

            self._transitions[key] = target
            self._transition_tools[source].update(transition.get("allowed_tools", []))

    def get_allowed_tools(self, current_status: str | None) -> list[str]:
        if current_status is None:
            return ALL_8_TOOLS.copy()
        if current_status not in self._transition_tools:
            return []

        # The creation tool opens a new case before it has an after-sales state.
        tools = set(ALL_8_TOOLS)
        tools.discard("create_return_request")
        tools.update(self._transition_tools[current_status])
        return sorted(tools)

    def is_tool_allowed(self, current_status: str | None, tool_name: str) -> bool:
        return tool_name in self.get_allowed_tools(current_status)

    def validate_transition(self, current_status: str, trigger: str) -> str:
        target = self._transitions.get((current_status, trigger))
        if target is None:
            raise FSMIllegalTransitionError(current_status, trigger)
        return target
