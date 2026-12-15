"""Safe evaluator for declarative workflow conditions.

Conditions operate only on explicitly supported JSON values.
No Python expression, SQL, eval, or dynamic code execution is allowed.
"""

from typing import Any

from app.core.exceptions import ApplicationError
from app.modules.workflows.schemas import ConditionDefinition


def evaluate_condition(
    condition: ConditionDefinition | dict[str, Any] | None,
    payload: dict[str, Any],
) -> bool:
    """Evaluate a workflow condition against a request payload."""

    # A step without a condition is always applicable.
    if condition is None:
        return True

    if isinstance(condition, dict):
        try:
            condition = ConditionDefinition.model_validate(condition)

        except Exception:
            raise ApplicationError(
                "workflow_invalid_definition",
                422,
            ) from None

    field = condition.field
    operator = condition.operator
    expected = condition.value

    exists = field in payload

    # The exists operator only checks whether the top-level field exists.
    if operator == "exists":
        return exists

    if not exists:
        return False

    actual = payload[field]

    # Membership operators compare scalar JSON values.
    if operator == "eq":
        return type(actual) is type(expected) and actual == expected

    if operator == "ne":
        return type(actual) is type(expected) and actual != expected

    if operator == "in":
        assert isinstance(expected, list)

        return any(type(actual) is type(item) and actual == item for item in expected)

    if operator == "not_in":
        assert isinstance(expected, list)

        return not any(type(actual) is type(item) and actual == item for item in expected)

    # Numeric comparisons explicitly reject booleans.
    # Python considers bool a subclass of int.
    if (
        isinstance(actual, bool)
        or not isinstance(actual, (int, float))
        or isinstance(expected, bool)
        or not isinstance(expected, (int, float))
    ):
        return False

    if operator == "gt":
        return actual > expected

    if operator == "gte":
        return actual >= expected

    if operator == "lt":
        return actual < expected

    if operator == "lte":
        return actual <= expected

    raise ApplicationError(
        "workflow_invalid_definition",
        422,
    )
