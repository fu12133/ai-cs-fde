"""Contract tests for the Day 3 T1 prompt and model tool definitions."""

import pytest
from jsonschema import Draft202012Validator

from agent.prompts import SYSTEM_PROMPT_TEMPLATE, TOOL_SCHEMAS


TOOL_ARGUMENTS = {
    "get_customer_profile": {"customer_id": "CUST-0001"},
    "get_order_detail": {"order_id": "ORD-20261123-001"},
    "get_logistics_tracking": {"order_or_tracking_id": "SF10928374"},
    "search_product_info": {"query": "这件外套可以水洗吗？"},
    "search_service_policy": {"query": "无理由退货的时限是多少？"},
    "create_return_request": {
        "order_id": "ORD-20261123-001",
        "reason": "尺码不合适",
    },
    "transfer_to_human": {
        "session_id": "SESS-001",
        "reason_code": "POLICY_REVIEW",
        "summary": "客户请求人工核对退货政策。",
    },
}


@pytest.mark.parametrize(
    ("customer_id", "session_id"),
    [("CUST-0001", "SESS-001"), ("CUST-0002", "SESS-002")],
)
def test_prompt_renders_conversation_context(customer_id: str, session_id: str) -> None:
    rendered = SYSTEM_PROMPT_TEMPLATE.format(
        customer_id=customer_id, session_id=session_id
    )

    assert customer_id in rendered
    assert session_id in rendered
    assert "{customer_id}" not in rendered
    assert "{session_id}" not in rendered


def test_registry_declares_exactly_seven_unique_function_tools() -> None:
    names = []
    for tool in TOOL_SCHEMAS:
        assert tool["type"] == "function"
        names.append(tool["function"]["name"])

    assert len(names) == len(TOOL_ARGUMENTS)
    assert set(names) == set(TOOL_ARGUMENTS)


@pytest.mark.parametrize(
    ("tool_name", "valid_arguments"), TOOL_ARGUMENTS.items(), ids=tuple(TOOL_ARGUMENTS)
)
def test_tool_schema_requires_declared_string_arguments(
    tool_name: str, valid_arguments: dict[str, str]
) -> None:
    parameters = next(
        (
            tool["function"]["parameters"]
            for tool in TOOL_SCHEMAS
            if tool["function"]["name"] == tool_name
        ),
        None,
    )
    assert parameters is not None, f"Missing parameters schema for {tool_name}"
    assert parameters["type"] == "object"
    assert set(parameters["properties"]) == set(valid_arguments)
    assert set(parameters["required"]) == set(valid_arguments)

    Draft202012Validator.check_schema(parameters)
    validator = Draft202012Validator(parameters)
    validator.validate(valid_arguments)

    for argument in valid_arguments:
        missing_argument = valid_arguments.copy()
        del missing_argument[argument]
        errors = list(validator.iter_errors(missing_argument))
        assert any(error.validator == "required" for error in errors), argument

        wrong_type = {**valid_arguments, argument: 42}
        errors = list(validator.iter_errors(wrong_type))
        assert any(
            error.validator == "type" and list(error.path) == [argument]
            for error in errors
        ), argument


def test_registry_excludes_internal_customer_ticket_tool() -> None:
    names = {tool["function"]["name"] for tool in TOOL_SCHEMAS}

    assert "create_customer_ticket" not in names
