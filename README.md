# Amplifier Module: Decision Context Hook

Automatically injects recent strategic decisions into session context at session start.

## Overview

This hook works with the Decision Memory module to provide continuity across sessions. When a new session starts, it reads recent decisions and injects them into the AI's context, so it's aware of previous strategic choices.

## Installation

Add to your bundle:

```yaml
hooks:
  - module: hooks-decision-context
    source: git+https://github.com/michaeljabbour/amplifier-module-hooks-decision-context@main
    config:
      max_decisions: 5
      status_filter: active
```

## Configuration

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `enabled` | bool | `true` | Enable/disable the hook |
| `max_decisions` | int | `5` | Max decisions to inject |
| `domains` | list | `null` | Filter to specific domains |
| `status_filter` | string | `"active"` | Only include decisions with this status |
| `priority` | int | `45` | Hook priority (lower = earlier) |

## How It Works

1. On `session:start`, reads from `~/.amplifier/memories/decisions/{project}/decisions.jsonl`
2. Filters and sorts decisions by timestamp
3. Formats as readable context block
4. Injects into system context

## Example Output

```markdown
## Recent Strategic Decisions

These decisions were made in previous sessions and may provide useful context:

### 1. [ARCHITECTURE] Should we use microservices?
**Decision**: Start with modular monolith
**Reasoning**: Team size doesn't justify microservices overhead
**Tradeoffs**: Simpler ops, Harder to scale independently
*Decided: 2025-01-21*

---
Use `decision_memory` tool to query more decisions or update their status.
```

## Related

- [amplifier-module-decisionmemory](https://github.com/michaeljabbour/amplifier-module-decisionmemory) - Decision storage
- [amplifier-bundle-sage](https://github.com/michaeljabbour/amplifier-bundle-sage) - SAGE strategic advisor
