"""Assistant-specific behavior and capability restrictions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CopilotDefinition:
    """Immutable assistant capability definition."""

    name: str
    allowed_tools: tuple[str, ...]
    allow_write_proposals: bool
    allow_approval_decisions: bool = False


COPILOTS = {
    "CRM": CopilotDefinition(
        name="CRM Copilot",
        allowed_tools=(
            "search_customers",
            "summarize_deal",
        ),
        allow_write_proposals=False,
    ),
    "TASK": CopilotDefinition(
        name="Task Assistant",
        allowed_tools=("list_tasks",),
        allow_write_proposals=True,
    ),
    "APPROVALS": CopilotDefinition(
        name="Approvals Assistant",
        allowed_tools=(),
        allow_write_proposals=False,
        allow_approval_decisions=False,
    ),
}


def get_copilot(assistant_type: str) -> CopilotDefinition:
    """Return a known assistant profile."""

    try:
        return COPILOTS[assistant_type]
    except KeyError:
        raise ValueError("Unknown copilot type.") from None
