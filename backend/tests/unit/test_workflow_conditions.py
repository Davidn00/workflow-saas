"""Unit tests for the declarative workflow condition evaluator."""

from app.modules.workflows.conditions import evaluate_condition
from app.modules.workflows.schemas import ConditionDefinition


def test_condition_greater_than_or_equal():
    """Numeric comparison must evaluate correctly."""

    condition = ConditionDefinition(
        field="amount",
        operator="gte",
        value=1000,
    )

    assert (
        evaluate_condition(
            condition,
            {"amount": 1500},
        )
        is True
    )

    assert (
        evaluate_condition(
            condition,
            {"amount": 500},
        )
        is False
    )


def test_condition_equal():
    """Equality must preserve JSON value types."""

    condition = ConditionDefinition(
        field="department",
        operator="eq",
        value="finance",
    )

    assert (
        evaluate_condition(
            condition,
            {"department": "finance"},
        )
        is True
    )

    assert (
        evaluate_condition(
            condition,
            {"department": "sales"},
        )
        is False
    )


def test_condition_in():
    """The in operator must match an allowed value."""

    condition = ConditionDefinition(
        field="priority",
        operator="in",
        value=["HIGH", "URGENT"],
    )

    assert (
        evaluate_condition(
            condition,
            {"priority": "HIGH"},
        )
        is True
    )

    assert (
        evaluate_condition(
            condition,
            {"priority": "LOW"},
        )
        is False
    )


def test_condition_not_in():
    """The not_in operator must reject listed values."""

    condition = ConditionDefinition(
        field="department",
        operator="not_in",
        value=["sales", "marketing"],
    )

    assert (
        evaluate_condition(
            condition,
            {"department": "finance"},
        )
        is True
    )


def test_condition_exists():
    """The exists operator must check field presence."""

    condition = ConditionDefinition(
        field="customer_id",
        operator="exists",
    )

    assert (
        evaluate_condition(
            condition,
            {"customer_id": "123"},
        )
        is True
    )

    assert (
        evaluate_condition(
            condition,
            {},
        )
        is False
    )


def test_missing_field_does_not_match():
    """A missing field must not accidentally satisfy a condition."""

    condition = ConditionDefinition(
        field="amount",
        operator="gte",
        value=100,
    )

    assert (
        evaluate_condition(
            condition,
            {},
        )
        is False
    )


def test_boolean_is_not_accepted_as_numeric():
    """Boolean values must not be treated as numbers."""

    condition = ConditionDefinition(
        field="amount",
        operator="gte",
        value=100,
    )

    assert (
        evaluate_condition(
            condition,
            {"amount": True},
        )
        is False
    )


def test_unconditional_step():
    """Steps without conditions are always applicable."""

    assert (
        evaluate_condition(
            None,
            {},
        )
        is True
    )
