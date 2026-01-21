"""
Decision Context Hook for Amplifier.

Injects recent strategic decisions into session context at session start,
providing continuity across sessions for strategic discussions.

Configuration options:
    enabled: bool - Enable/disable the hook (default: True)
    max_decisions: int - Maximum decisions to inject (default: 5)
    domains: list[str] - Filter to specific domains (default: all)
    status_filter: str - Filter by status (default: "active")
"""

__amplifier_module_type__ = "hook"

import json
import logging
from pathlib import Path
from typing import Any

from amplifier_core import HookResult, ModuleCoordinator

logger = logging.getLogger(__name__)

# Storage location (same as decision memory module)
DECISIONS_BASE_DIR = Path.home() / ".amplifier" / "memories" / "decisions"


def _get_project_slug() -> str:
    """Get project slug from cwd."""
    return Path.cwd().name.lower().replace(" ", "-")


def _read_recent_decisions(
    project_slug: str,
    max_decisions: int = 5,
    domains: list[str] | None = None,
    status_filter: str = "active",
) -> list[dict]:
    """Read recent decisions from the JSONL file."""
    decisions_file = DECISIONS_BASE_DIR / project_slug / "decisions.jsonl"

    if not decisions_file.exists():
        return []

    decisions = []
    try:
        with decisions_file.open("r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        d = json.loads(line)
                        # Filter by status
                        if d.get("status") != status_filter:
                            continue
                        # Filter by domain if specified
                        if domains and d.get("domain") not in domains:
                            continue
                        decisions.append(d)
                    except json.JSONDecodeError:
                        continue
    except Exception as e:
        logger.warning(f"Failed to read decisions: {e}")
        return []

    # Sort by timestamp descending and limit
    decisions.sort(key=lambda d: d.get("timestamp", ""), reverse=True)
    return decisions[:max_decisions]


def _format_decisions_for_context(decisions: list[dict]) -> str:
    """Format decisions as a readable context block."""
    if not decisions:
        return ""

    lines = ["## Recent Strategic Decisions\n"]
    lines.append("These decisions were made in previous sessions and may provide useful context:\n")

    for i, d in enumerate(decisions, 1):
        domain = d.get("domain", "general").upper()
        question = d.get("question", "Unknown question")
        recommendation = d.get("recommendation", "No recommendation recorded")
        reasoning = d.get("reasoning", "")
        timestamp = d.get("timestamp", "")[:10]  # Just the date

        lines.append(f"### {i}. [{domain}] {question}")
        lines.append(f"**Decision**: {recommendation}")
        if reasoning:
            lines.append(f"**Reasoning**: {reasoning}")
        if tradeoffs := d.get("tradeoffs"):
            lines.append(f"**Tradeoffs**: {', '.join(tradeoffs)}")
        lines.append(f"*Decided: {timestamp}*\n")

    lines.append("---\n")
    lines.append("Use `decision_memory` tool to query more decisions or update their status.")

    return "\n".join(lines)


async def mount(coordinator: ModuleCoordinator, config: dict[str, Any] | None = None):
    """
    Mount the decision context hook.

    This hook injects recent strategic decisions at session start,
    providing continuity for strategic discussions.

    Args:
        coordinator: The module coordinator for registration
        config: Optional configuration:
            - enabled: True/False to enable/disable (default: True)
            - max_decisions: Max decisions to inject (default: 5)
            - domains: List of domains to include (default: all)
            - status_filter: Filter by status (default: "active")
            - priority: Hook priority (default: 45, before insight-blocks)
    """
    config = config or {}

    if not config.get("enabled", True):
        logger.info("hooks-decision-context disabled via config")
        return

    max_decisions = config.get("max_decisions", 5)
    domains = config.get("domains")
    status_filter = config.get("status_filter", "active")
    priority = int(config.get("priority", 45))

    project_slug = _get_project_slug()

    logger.info(f"hooks-decision-context mounting for project '{project_slug}'")

    async def session_start_handler(event: str, data: dict[str, Any]) -> HookResult:
        """Inject recent decisions at session start."""
        decisions = _read_recent_decisions(
            project_slug=project_slug,
            max_decisions=max_decisions,
            domains=domains,
            status_filter=status_filter,
        )

        if not decisions:
            logger.debug("No recent decisions to inject")
            return HookResult(action="continue")

        context_text = _format_decisions_for_context(decisions)
        logger.info(f"Injecting {len(decisions)} recent decisions into context")

        return HookResult(
            action="inject_context",
            context_injection=context_text,
            context_injection_role="system",
            ephemeral=False,
        )

    # Register handler for session start
    coordinator.hooks.register(
        event="session:start",
        handler=session_start_handler,
        priority=priority,
        name="hooks-decision-context",
    )

    logger.info(f"Mounted hooks-decision-context (priority={priority})")
